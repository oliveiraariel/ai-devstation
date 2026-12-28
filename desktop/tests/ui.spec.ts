import { execFileSync } from "node:child_process";
import { test, expect, type Page } from "@playwright/test";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const origin = "http://devstation.test";
test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => {
    const original = window.confirm.bind(window);
    window.confirm = message => /^(Instalar a seleção abaixo|Install the selection below)/.test(message ?? "") ? true : original(message);
  });
});
async function open(page: Page, overview = false) {
  await page.route("**/*", (route) => {
    const url = new URL(route.request().url());
    if (url.origin !== origin) throw new Error("Unexpected external request");
    return route.fulfill({ path: resolve("dist", "." + url.pathname) });
  });
  await page.goto(origin + "/index.html");
  if (overview) return;
  await page.locator(".overview .primary").click();
  await expect(page.getByRole("radio")).toHaveCount(5);
  await page.evaluate(() => document.fonts.ready);
}
async function layout(page: Page) {
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBeTruthy();
  const hidden = await page
    .locator("button:visible, .profile:visible")
    .evaluateAll((elements) =>
      elements
        .filter((e) => {
          e.scrollIntoView({ block: "center" });
          const r = e.getBoundingClientRect();
          return !e.contains(
            document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2),
          );
        })
        .map((e) => e.getAttribute("aria-label") || e.textContent),
    );
  expect(hidden).toEqual([]);
}
for (const [width, height, deviceScaleFactor] of [
  [1024, 600, 1],
  [1920, 1080, 1],
  [960, 540, 2],
  [320, 520, 1],
]) {
  test(
    "layout " + width + "x" + height + " @" + deviceScaleFactor,
    async ({ browser }) => {
      const page = await browser.newPage({
        viewport: { width, height },
        deviceScaleFactor,
      });
      await open(page);
      for (const light of [false, true]) {
        if (light) await page.getByRole("button", { name: "Claro" }).click();
        for (const en of [false, true]) {
          if (en) await page.getByRole("button", { name: "English" }).click();
          await page.locator(".profile").nth(1).click();
          await expect(page.locator(".chips span")).toHaveCount(15);
          await layout(page);
          await page.locator("footer .primary").click();
          await expect(page.locator(".tool")).toHaveCount(15);
          await layout(page);
          await page.locator("footer .link:not(.adjust)").click();
          await layout(page);
          await page.locator("footer .link:not(.adjust)").click();
          if (en) await page.getByRole("button", { name: "Português" }).click();
        }
      }
      await page.close();
    },
  );
}
test("keyboard, dialogs, language and persistence", async ({ page }) => {
  await open(page, true);
  await page.locator(".skip").waitFor({state:"attached"});
  await page.bringToFront();
  await page.keyboard.press("Tab");
  await expect(page.locator(".skip")).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.locator("main")).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(page.getByRole("tab", { name: "Resumo" })).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(page.getByText("Ver leitura gravada")).toBeFocused();
  for (let i = 0; i < 5; i++) {
    await page.keyboard.press("Tab");
    await expect(page.locator(".metrics button").nth(i)).toBeFocused();
  }
  await page.keyboard.press("Tab");
  await expect(page.locator(".overview .primary")).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.locator("h1")).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(page.getByRole("radio").first()).toBeFocused();
  await page.keyboard.press("ArrowRight");
  await expect(page.locator(".chips span")).toHaveCount(15);
  await page.keyboard.press("Control+k");
  await expect(page.getByRole("dialog").getByRole("textbox")).toBeFocused();
  await page.keyboard.type("python");
  await page.keyboard.press("Tab");
  await page.keyboard.press("Enter");
  await expect(page.locator("h1")).toBeFocused();
  await expect(page.locator(".tool")).toHaveCount(1);
  await page.locator(".square.desktop").click();
  await page.getByRole("button", { name: "English" }).click();
  await page.getByRole("button", { name: "Light" }).click();
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("lang", "en");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await expect(page.locator(".square.desktop")).toHaveAttribute(
    "aria-expanded",
    "false",
  );
  await page.getByRole("button", { name: "Help" }).click();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("button", { name: "Help" })).toBeFocused();
});
test("mobile menu, empty state, review and change", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 660 });
  await open(page);
  await page.locator(".mobile").click();
  await page.getByRole("dialog").getByText("Ferramentas").click();
  await page.getByRole("textbox").fill("zzz");
  await expect(page.getByRole("status")).toBeVisible();
  await page.getByRole("button", { name: "Limpar busca" }).click();
  expect(await page.locator(".tool").count()).toBeGreaterThan(100);
  await page.getByLabel("VS Code", { exact: true }).check();
  await page.locator("footer .primary").click();
  await page.locator("footer .primary").click();
  await expect(page.getByText("Seleção revisada")).toBeVisible();
  await page.getByRole("button", { name: /Abrir simulação/ }).click();
  await expect(page.getByText("Simulação da instalação")).toBeVisible();
  await page.getByRole("button", { name: "Voltar aos perfis" }).click();
  await expect(page.getByRole("radio").first()).toBeChecked();
});
test("accessibility checks on both themes", async ({ page }) => {
  await page.addInitScript({
    content: readFileSync("node_modules/axe-core/axe.min.js", "utf8"),
  });
  await open(page);
  for (const light of [false, true]) {
    if (light) await page.getByRole("button", { name: "Claro" }).click();
    for (let step = 0; step < 3; step++) {
      const issues = await page.evaluate(async () => {
        const r = await (window as any).axe.run(document, {
          runOnly: {
            type: "tag",
            values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"],
          },
        });
        return r.violations.map((x: any) => [
          x.id,
          x.nodes.map((n: any) => n.target),
        ]);
      });
      expect(issues).toEqual([]);
      if (step === 0) await page.locator(".tools .link").click();
      if (step === 1) await page.locator("footer .primary").click();
      if (step === 2) await page.locator(".tools > .between .link").click();
    }
  }
});
test("preferences remain usable without browser storage", async ({ page }) => {
  await page.addInitScript(() => {
    Object.defineProperty(window, "localStorage", {
      get() {
        throw new Error("blocked");
      },
    });
  });
  await open(page);
  await expect(page.getByRole("alert")).toBeVisible();
  await page.getByRole("button", { name: "Claro" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
});
test("offline HTML opens from disk without network", async ({ page }) => {
  const remote: string[] = [];
  page.on("request", (request) => {
    if (/^https?:/.test(request.url())) remote.push(request.url());
  });
  await page.goto(new URL("../AI-DevStation.html", import.meta.url).href);
  await page.locator(".overview .primary").click();
  await page.locator(".profile").nth(1).click();
  await expect(page.locator(".chips span")).toHaveCount(15);
  expect(
    await page.evaluate(() =>
      [...document.images].every((i) => i.complete && i.naturalWidth > 0),
    ),
  ).toBeTruthy();
  expect(remote).toEqual([]);
});
test("manual selection, custom profiles and dependencies", async ({ page }) => {
  await open(page);
  await page.getByText("Adicionar perfil").click();
  await expect(page.locator(".choices label")).toHaveCount(145);
  await page.getByLabel("VS Code", { exact: true }).check();
  await page.getByLabel("Nome", { exact: true }).fill("Editor");
  await page.getByLabel("Descrição").fill("Só o editor");
  await page.getByRole("button", { name: "Salvar", exact: true }).click();
  await page.reload();
  await page.locator(".overview .primary").click();
  await page.locator(".profile").last().click();
  await expect(page.locator(".chips span")).toHaveCount(1);
  await page.locator(".edit-profile").last().click();
  await page.getByLabel("Nome", { exact: true }).fill("Edição");
  await page.getByRole("button", { name: "Salvar", exact: true }).click();
  await page.reload();
  await page.locator(".overview .primary").click();
  await expect(page.locator(".profile").last()).toContainText("Edição");
  await page.locator(".profile").nth(1).click();
  page.once("dialog", (d) => d.accept());
  await page.locator(".chips").getByLabel("Node.js").uncheck();
  await expect(
    page.locator(".chips").getByLabel("Adaptive Control Room"),
  ).toBeChecked();
  await page.getByText("Restaurar seleção").click();
  await expect(
    page.locator(".chips").getByLabel("Adaptive Control Room"),
  ).toBeChecked();
});
test("six persisted designs across common widths", async ({ page }) => {
  await open(page);
  await expect(page.locator("html")).toHaveClass("s6");
  for (const i of [0, 3, 4, 5, 2, 6]) {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.locator("aside .extra button").first().click();
    await page.locator("dialog select").selectOption(String(i));
    await page.keyboard.press("Escape");
    await page.reload();
    await expect(page.locator("html")).toHaveClass("s" + i);
    for (const view of [3, 0]) {
      if (view === 0) await page.locator(".overview .primary").click();
      for (const width of [390, 768, 1024, 1440, 2560, 3840]) {
        await page.setViewportSize({ width, height: 900 });
        await page.evaluate(() => window.scrollTo(0, 0));
        await expect(page.locator("h1")).toBeInViewport();
        await layout(page);
      }
    }
  }
});
test("create and edit in isolation, cancel, save and reopen built-in profile", async ({
  page,
}) => {
  await open(page);
  const dialog = page.getByRole("dialog");
  const cancel = dialog.getByText("Cancelar");
  const code = dialog.getByLabel("VS Code", { exact: true });
  await expect(page.locator(".edit-profile")).toHaveCount(5);
  await page.locator(".profile").nth(2).click();
  await page.locator(".chips").getByLabel("Bruno").uncheck();
  await page.getByText("Adicionar perfil").click();
  await expect(dialog.getByLabel("Nome", { exact: true })).toHaveValue("");
  await expect(dialog.locator("input:checked")).toHaveCount(0);
  await code.check();
  await cancel.click();
  await expect(page.getByRole("radio").nth(2)).toBeChecked();
  await expect(page.locator(".chips").getByLabel("Bruno")).not.toBeChecked();
  await page.locator(".edit-profile").first().click();
  await expect(dialog.getByLabel("Nome", { exact: true })).toHaveValue(
    "Essencial",
  );
  await code.check();
  await cancel.click();
  await expect(page.getByRole("radio").nth(2)).toBeChecked();
  await page.locator(".edit-profile").first().click();
  await expect(code).not.toBeChecked();
  await code.check();
  await dialog.getByLabel("curl", { exact: true }).uncheck();
  await dialog.getByText("Salvar", { exact: true }).click();
  await page.reload();
  await page.locator(".overview .primary").click();
  await expect(page.locator(".profile")).toHaveCount(5);
  await expect(page.locator(".chips").getByLabel("VS Code")).toBeChecked();
  await expect(page.locator(".chips").getByLabel("curl")).toHaveCount(0);
});
test("factory reset restores names and tools only after saving", async ({
  page,
}) => {
  await open(page);
  const dialog = page.getByRole("dialog");
  const edit = page.locator(".edit-profile").nth(2);
  const save = dialog.getByText("Salvar", { exact: true });
  const reset = dialog.getByText("Redefinir para o padrão de fábrica");
  await edit.click();
  await dialog.getByLabel("Nome", { exact: true }).fill("Minha API");
  await dialog.getByLabel("Bruno", { exact: true }).uncheck();
  await save.click();
  await expect(page.locator(".prep strong")).toContainText("Minha API");
  await edit.click();
  await reset.click();
  await expect(dialog.getByLabel("Bruno", { exact: true })).toBeChecked();
  await dialog.getByText("Cancelar").click();
  await expect(page.locator(".prep strong")).toContainText("Minha API");
  await edit.click();
  await reset.click();
  await save.click();
  await page.reload();
  await page.locator(".overview .primary").click();
  await page.locator(".profile").nth(2).click();
  await expect(page.locator(".prep strong")).toContainText("Back-end");
  await expect(page.locator(".chips").getByLabel("Bruno")).toBeChecked();
});
test("review adjusts only the current selection", async ({ page }) => {
  await open(page);
  for (const card of await page.locator(".profile").all()) {
    await card.click();
    await expect(page.locator(".prep strong")).toContainText(
      await card.locator("strong").innerText(),
    );
  }
  await page.locator(".profile").nth(3).click();
  await page.locator("footer .primary").click();
  await page.locator("footer .primary").click();
  const dialog = page.getByRole("dialog");
  const edit = page.getByText("Editar seleção", { exact: true });
  await edit.click();
  await dialog.getByLabel("Chromium", { exact: true }).uncheck();
  await dialog.getByText("Cancelar").click();
  await expect(page.locator(".start")).toBeVisible();
  await edit.click();
  await dialog.getByLabel("Chromium", { exact: true }).uncheck();
  await dialog.getByLabel("VS Code", { exact: true }).check();
  await dialog.getByText("Aplicar seleção").click();
  await expect(page.locator(".start")).toHaveCount(0);
  await expect(
    page.locator(".tool.excluded-tool").getByLabel("Chromium", { exact: true }),
  ).not.toBeChecked();
  await expect(
    page.locator(".tool").getByText("VS Code", { exact: true }),
  ).toBeVisible();
  await page.getByText("Alterar perfil", { exact: true }).click();
  await expect(page.locator(".chips").getByLabel("Chromium")).not.toBeChecked();
  await page.locator(".edit-profile").nth(3).click();
  await expect(dialog.getByLabel("Chromium", { exact: true })).toBeChecked();
  await expect(dialog.getByLabel("VS Code", { exact: true })).not.toBeChecked();
});
test("overview distinguishes offline and failed refresh from absence", async ({
  page,
}) => {
  await page.addInitScript(() => {
    Object.defineProperty(navigator, "onLine", { value: false });
    let calls = 0;
    (window as any).__TAURI__ = {
      core: {
        invoke: async (cmd: string) => {
          if (cmd !== "inventory" || calls++) throw Error("unavailable");
          return {
            time: 1780000000,
            os: "linuxmint",
            release: "22.3",
            arch: "x86_64",
            desktop: "Cinnamon",
            target: "Planned",
            services: [],
            tools: [
              {
                id: "git",
                presence: "Present",
                version: "1",
                source: "dpkg",
                candidate: "2",
                freshness: "Outdated",
              },
              {
                id: "python3",
                presence: "AbsentInScope",
                freshness: "Unknown",
              },
              { id: "node", presence: "Unknown", freshness: "Unknown" },
            ],
          };
        },
      },
    };
  });
  await open(page, true);
  await expect(page.locator(".machine")).toContainText("Cinnamon");
  await expect(page.getByText(/Sem rede/)).toBeVisible();
  await expect(page.locator(".scope")).toContainText(
    "1 detectada · 1 não encontrada · 4 não verificadas",
  );
  await expect(page.locator(".metrics b")).toHaveText([
    "0",
    "1",
    "1",
    "1",
    "0",
  ]);
  await page.getByText("Atualizar leitura").click();
  await expect(page.getByRole("alert")).toContainText("Mantida");
  await expect(page.locator(".machine")).toContainText("22.3");
});
test("sample is explicit and changes scope without losing selection", async ({
  page,
}) => {
  await open(page, true);
  await expect(page.locator(".overview")).toContainText("Amostra de teste");
  await expect(page.locator(".ov-row")).toHaveCount(5);
  await expect(page.locator(".metrics b")).toHaveText([
    "2",
    "1",
    "2",
    "1",
    "1",
  ]);
  await page.locator(".overview .primary").click();
  await page.locator(".profile").nth(1).click();
  await page.locator("aside").getByText("Visão geral").click();
  await expect(page.locator(".scope")).toContainText("OpenClaw");
  await expect(page.locator(".scope")).toContainText(
    "5 detectadas · 1 não encontrada · 9 não verificadas",
  );
});
test("overview never falls back to sample when native read fails", async ({
  page,
}) => {
  await page.addInitScript(() => {
    (window as any).__TAURI__ = {
      core: {
        invoke: async () => {
          throw Error("not available");
        },
      },
    };
  });
  await open(page, true);
  await expect(page.getByRole("alert")).toBeVisible();
  await expect(page.locator(".metrics")).toHaveCount(0);
  await expect(page.locator(".overview")).not.toContainText("Debian");
  await page.locator(".overview .primary").click();
  await expect(page.getByRole("radio")).toHaveCount(5);
});
test("overview accessibility, both themes", async ({ page }) => {
  await page.addInitScript({
    content: readFileSync("node_modules/axe-core/axe.min.js", "utf8"),
  });
  await open(page, true);
  for (const light of [false, true]) {
    if (light) await page.getByRole("button", { name: "Claro" }).click();
    for (const tab of await page.getByRole("tab").all()) {
      await tab.click();
      const errors = await page.evaluate(async () =>
        (
          await (window as any).axe.run(document, {
            runOnly: {
              type: "tag",
              values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"],
            },
          })
        ).violations.map((v: any) => v.id),
      );
      expect(errors).toEqual([]);
    }
  }
});
test("five filters, clear and recorded sample", async ({ page }) => {
  await open(page, true);
  const tiles = page.locator(".metrics button");
  await expect(tiles).toHaveCount(5);
  for (const [i, count] of [2, 1, 2, 1, 1].entries()) {
    await tiles.nth(i).click();
    await expect(page.locator(".ov-row")).toHaveCount(count);
    await expect(page.locator(".ov-row.state" + i)).toHaveCount(count);
    await expect(page.getByRole("tab", { name: "Inventário" })).toHaveAttribute("aria-selected", "true");
    await page.getByRole("tab", { name: "Resumo" }).click();
  }
  await tiles.nth(0).click();
  await page.locator(".ov-row").first().click();
  await expect(page.locator(".explain").first()).toContainText("APT");
  await page.getByText("Limpar filtro").click();
  await expect(page.locator(".ov-row")).toHaveCount(5);
  await page.getByText("Ver leitura gravada").click();
  await expect(page.locator(".metrics b")).toHaveText([
    "0",
    "0",
    "2",
    "0",
    "5",
  ]);
});
test("remote references respect APT and NVM channel and show multiple installations", async ({
  page,
}) => {
  await page.addInitScript(() => {
    (window as any).__TAURI__ = {
      core: {
        invoke: async (cmd: string) =>
          cmd === "releases"
            ? {
                node: { latest: "26.1.0", lines: { 24: "24.9.0" } },
                git: { latest: "2.60.0", lines: {} },
                npm: null,
              }
            : {
                os: "ubuntu",
                arch: "x86_64",
                time: 1780000000,
                services: [],
                tools: [
                  {
                    id: "node",
                    source: "NVM",
                    version: "v24.8.0",
                    presence: "Present",
                    versions: [
                      { active: true, version: "v24.8.0", source: "NVM" },
                      { active: false, version: "v22.0.0", source: "NVM" },
                    ],
                  },
                  {
                    id: "git",
                    source: "dpkg",
                    version: "2.51.0-1",
                    candidate: "2.51.0-1",
                    presence: "Present",
                    freshness: "Same",
                  },
                  {
                    id: "npm",
                    source: "package.json",
                    version: "11.0.0",
                    presence: "Present",
                  },
                ],
              },
      },
    };
  });
  await open(page, true);
  await page.getByRole("tab", { name: "Inventário" }).click();
  await expect(page.locator(".metrics b")).toHaveText([
    "1",
    "1",
    "0",
    "0",
    "1",
  ]);
  const node = page.locator('[data-tool="node"]');
  await expect(node.locator(".ov-row")).toContainText("24.9.0");
  await node.locator(".ov-row").click();
  await expect(node.locator(".explain")).toContainText("v22.0.0");
  await expect(node.locator(".explain")).toContainText("26.1.0");
});
test("standalone editor does not inherit the AI profile", async ({ page }) => {
  await open(page);
  await page.locator(".profile").nth(1).click();
  await page.locator("aside").getByText("Ferramentas").click();
  await expect(page.locator(".card")).toHaveCount(145);
  await expect(page.locator(".catalog-bar .primary")).toBeDisabled();
  await page.getByLabel("Filtrar ferramentas").fill("vs code");
  await expect(page.locator(".card")).toHaveCount(2);
  await page.getByLabel("VS Code", { exact: true }).check();
  await page.locator(".catalog-bar .primary").click();
  await expect(page.locator(".tool strong")).toHaveText(["VS Code"]);
  await page.locator("footer .link:not(.adjust)").click();
  await page.locator(".mode button").last().click();
  await expect(page.locator(".card input:checked")).toHaveCount(15);
  await expect(page.getByLabel("VS Code", { exact: true })).not.toBeChecked();
  await page.locator(".mode button").first().click();
  await expect(page.locator(".card input:checked")).toHaveCount(1);
  await expect(page.getByLabel("VS Code", { exact: true })).toBeChecked();
});
test("shared dependencies, category filters and review", async ({ page }) => {
  await open(page);
  await page.locator("aside").getByText("Ferramentas").click();
  const cat = page.getByLabel("Categoria", { exact: true });
  await cat.selectOption("observed");
  await expect(page.locator(".card")).toHaveCount(7);
  await expect(
    page.locator(".card").filter({ hasText: "GitHub CLI" }),
  ).toContainText("2.80.0");
  await cat.selectOption("Back-end · PHP");
  await page.getByLabel("Laravel", { exact: true }).check();
  await page.getByLabel("Symfony", { exact: true }).check();
  await cat.selectOption("chosen");
  await expect(page.locator(".card")).toHaveCount(4);
  await page.getByLabel("Symfony", { exact: true }).click();
  await expect(page.locator(".card")).toHaveCount(3);
  await expect(
    page
      .locator(".card")
      .filter({ hasText: "Composer" })
      .filter({ hasText: "Incluída por Laravel" }),
  ).toHaveCount(1);
  await cat.selectOption("Front-end · React");
  await page.getByLabel("Next.js", { exact: true }).check();
  await page.locator(".catalog-bar .primary").click();
  const names = await page.locator(".tool strong").allTextContents();
  expect(names.sort()).toEqual(
    ["Laravel", "PHP", "Composer", "Node.js", "npm", "React", "Next.js"].sort(),
  );
});
test("all catalog entries resolve only their own declared dependencies", async ({
  page,
}) => {
  await open(page);
  await page.locator("aside").getByText("Ferramentas").click();
  const choices = JSON.parse(readFileSync("src/profiles.json", "utf8")).choices;
  const failures = await page.evaluate(
    async (rows: { id: string; name: string; dependencies: string[] }[]) => {
      const all = new Map(rows.map((x) => [x.id, x]));
      const boxes = [
        ...document.querySelectorAll<HTMLInputElement>(".card input"),
      ];
      const clear = [...document.querySelectorAll("button")].find(
        (x) => x.textContent === "Limpar seleção",
      )!;
      const wait = () => new Promise((r) => setTimeout(r, 0));
      const errors: string[] = [];
      for (const t of rows) {
        const expected = new Set<string>();
        const stack = [t.id];
        while (stack.length) {
          const item = all.get(stack.pop()!)!;
          if (expected.has(item.name)) continue;
          expected.add(item.name);
          stack.push(...item.dependencies);
        }
        boxes.find((b) => b.ariaLabel === t.name)!.click();
        await wait();
        const checked = boxes.filter((x) => x.checked);
        if (
          checked.length !== expected.size ||
          checked.some((x) => !expected.has(x.ariaLabel!))
        )
          errors.push(t.name);
        clear.click();
        await wait();
      }
      return errors;
    },
    choices,
  );
  expect(failures).toEqual([]);
});

async function previewRun(page: Page, name: string) {
  await open(page);
  await page.locator("aside").getByText("Ferramentas").click();
  await page.getByLabel(name, { exact: true }).check();
  await page.locator(".catalog-bar .primary").click();
  await page.locator("footer .primary").click();
  if (!(await page.getByRole("dialog").isVisible()) && !(await page.locator(".result-notice").isVisible()))
    await page.locator("footer .primary").click();
  return page.locator(".road");
}
test("roadmap isolates editor, switches modes, pauses and resets", async ({
  page,
}) => {
  const road = await previewRun(page, "VS Code");
  await expect(road.locator("li span")).toHaveText([
    "Preparação do sistema",
    "VS Code",
    "Verificação final",
  ]);
  await road.getByRole("button", { name: "Automático", exact: true }).click();
  await road.getByText("Iniciar simulação").click();
  await expect(road.locator("progress:not([value])")).toBeVisible();
  await road.getByText("Pausar").click();
  await page.waitForTimeout(1800);
  await expect(road.locator("progress")).toHaveAttribute("value", "0");
  await road.getByRole("button", { name: "Manual", exact: true }).click();
  await road.locator(".primary").click();
  await expect(road.locator("h3")).toHaveText("VS Code");
  await road.getByRole("button", { name: "Automático", exact: true }).click();
  await road.getByText("Retomar").click();
  await expect(road.locator("h3")).toContainText("Simulação concluída", {
    timeout: 8000,
  });
  await road.getByText("Simular novamente").click();
  await expect(road.locator("progress")).toHaveAttribute("value", "0");
  await page.keyboard.press("Escape");
  await page.locator("footer .primary").click();
  await expect(road.getByText("Simular etapa")).toBeVisible();
});
test("roadmap orders prerequisites and requests project destination once", async ({
  page,
}) => {
  const road = await previewRun(page, "Laravel");
  await expect(road.locator("li span")).toHaveText([
    "Preparação do sistema",
    "PHP",
    "Composer",
    "Destino do projeto",
    "Laravel",
    "Verificação final",
  ]);
  for (let i = 0; i < 3; i++) await road.locator(".primary").click();
  await road.getByText("Simular escolha da pasta").click();
  await expect(road.locator("h3")).toHaveText("Laravel");
  for (const width of [320, 390, 768, 1440, 2560, 3840]) {
    await page.setViewportSize({ width, height: 800 });
    expect(
      await page
        .locator("dialog")
        .evaluate((d) => d.scrollWidth <= d.clientWidth),
    ).toBeTruthy();
  }
});
test("automatic preview waits for login without collecting secrets", async ({
  page,
}) => {
  const road = await previewRun(page, "GitHub CLI");
  await road.getByRole("button", { name: "Automático", exact: true }).click();
  await road.getByText("Iniciar simulação").click();
  const login = road.getByText("Simular login");
  await expect(login).toBeVisible({ timeout: 12000 });
  await page.waitForTimeout(1800);
  await expect(road.locator("input")).toHaveCount(0);
  await login.click();
  await expect(road.locator("h3")).toContainText("Simulação concluída");
});

test("network interruption stops auto and retry preserves position", async ({
  page,
}) => {
  const road = await previewRun(page, "VS Code");
  await road.getByRole("button", { name: "Automático", exact: true }).click();
  await road.getByText("Iniciar simulação").click();
  await road.getByText("Simular falha").click();
  await road.getByRole("button", { name: "Rede indisponível" }).click();
  await page.waitForTimeout(1800);
  await expect(road.locator("progress")).toHaveAttribute("value", "0");
  await road.getByText("Simular reconexão e testar").click();
  await expect(road.locator("progress")).toHaveAttribute("value", "0");
  await road.getByRole("button", { name: "Manual", exact: true }).click();
  await road.getByText("Simular etapa").click();
  await expect(road.locator("h3")).toHaveText("VS Code");
  await road.getByText("Simular falha").click();
  await road.getByText("Interrupção após confirmação", { exact: true }).click();
  await road.getByText("Verificar novamente").click();
  await expect(road.locator("h3")).toHaveText("Verificação final");
  await road.getByRole("button", { name: "Histórico" }).click();
  await expect(road.locator(".log-panel ul")).toContainText(
    "Verificação aprovada sem reinstalar",
  );
});
test("uncertain operation remains blocked after viewing history", async ({
  page,
}) => {
  const road = await previewRun(page, "Laravel");
  await road.getByText("Simular etapa").click();
  await road.getByText("Simular falha").click();
  await road.getByText("Resultado incerto", { exact: true }).click();
  await expect(
    road.getByRole("button", { name: "Automático", exact: true }),
  ).toBeDisabled();
  await expect(road.locator(".primary")).toHaveCount(0);
  await road.getByRole("button", { name: "Histórico" }).click();
  await expect(road.locator(".log-panel ul")).toContainText(
    "Retomada bloqueada",
  );
  await road.getByRole("button", { name: "Histórico" }).click();
  await expect(road.getByRole("alert")).toHaveText("Resultado incerto");
  await expect(road.locator("progress")).toHaveAttribute("value", "1");
});
test("history restore requires confirmation and keeps current events separate", async ({
  page,
}) => {
  const road = await previewRun(page, "VS Code");
  const log = road.locator(".log-panel");
  const history = road.getByRole("button", { name: "Histórico" });
  await history.click();
  await expect(log.getByText("Restaurar cópia")).toBeDisabled();
  await log.getByText("Criar cópia").click();
  await log.getByText("Restaurar cópia").click();
  await log.getByText("Cancelar").click();
  await expect(log.locator("details")).toHaveCount(0);
  await log.getByText("Testar cópia corrompida").click();
  await expect(log.getByRole("status")).toHaveText("Cópia inválida recusada");
  await log.getByText("Restaurar cópia").click();
  await log.getByText(/Confirmar restauração/).click();
  await log.locator("summary").click();
  await expect(log.locator("details li")).toHaveCount(1);
  await expect(log.locator(":scope > ul li")).toHaveCount(3);
  await expect(log.locator("input,textarea")).toHaveCount(0);
  for (const width of [320, 390, 768, 1440, 3840]) {
    await page.setViewportSize({ width, height: 800 });
    expect(
      await page
        .locator("dialog")
        .evaluate((d) => d.scrollWidth <= d.clientWidth),
    ).toBeTruthy();
  }
  await page.keyboard.press("Escape");
  await page.locator("footer .primary").click();
  await history.click();
  await expect(log.locator(":scope > ul li")).toHaveCount(4);
  await page.reload();
  await openAfterReload();
  async function openAfterReload() {
    await page.locator(".overview .primary").click();
    await page.locator("footer .primary").click();
    await page.locator("footer .primary").click();
    await page.locator("footer .primary").click();
    await history.click();
    await expect(log.locator(":scope > ul li")).toHaveCount(1);
  }
});

function cliRoadmap(args: string[]) {
  const cli = resolve(
    process.env.CARGO_TARGET_DIR || "../target",
    "debug",
    "ai-devstation",
  );
  return JSON.parse(
    execFileSync(cli, ["roadmap", ...args, "--json"], { encoding: "utf8" }),
  );
}

for (const locale of ["pt-BR", "en"]) {
  test(
    "desktop and CLI agree on all five planning presets · " + locale,
    async ({ page }) => {
      await open(page);
      if (locale === "en") await page.locator(".language").click();
      await expect(page.locator("html")).toHaveAttribute("lang", locale);
      for (const [i, id] of [
        "essential",
        "adaptive",
        "back",
        "front",
        "education",
      ].entries()) {
        await page.locator(".profile strong").nth(i).click();
        await page.locator("footer .primary").click();
        await page.locator(".terminal-plan summary").click();
        const cli = cliRoadmap(["--lang", locale, "--profile", id]);
        expect(cli.simulation).toBe(true);
        await expect(page.locator(".terminal-plan textarea")).toHaveValue(
          "devstation-beta-2-15 roadmap --lang " +
            locale +
            cli.selection.map((x: string) => " --item '" + x + "'").join(""),
        );
        await page.locator("footer .primary").click();
        await page.locator("footer .primary").click();
        await expect(page.locator(".road ol li span")).toHaveText(
          cli.steps.map((s: { name: string }) => s.name),
        );
        await page.locator(".road > button.link").click();
      }
    },
  );
  for (const [width, height, scale] of [
    [1024, 600, 1],
    [1920, 1080, 1],
    [960, 540, 2],
  ]) {
    test(
      "bilingual planning and recovery " + locale + " " + width + " @" + scale,
      async ({ browser }) => {
        const page = await browser.newPage({
          viewport: { width, height },
          deviceScaleFactor: scale,
        });
        try {
          await open(page);
          const en = locale === "en";
          if (en) await page.locator(".language").click();
          for (const light of [false, true]) {
            if (light)
              await page
                .getByRole("button", {
                  name: en ? "Light" : "Claro",
                  exact: true,
                })
                .click();
            await page
              .locator("aside nav button")
              .filter({ hasText: en ? "Tools" : "Ferramentas" })
              .click();
            const target = page.getByLabel("Spring Boot", { exact: true });
            if (!(await target.isChecked())) await target.check();
            await page.locator(".catalog-bar .primary").click();
            await page.locator(".terminal-plan summary").click();
            await expect(page.locator("textarea")).toHaveValue(
              "devstation-beta-2-15 roadmap --lang " +
                locale +
                " --item 'Spring Boot'",
            );
            expect(
              await page.evaluate(
                () => document.documentElement.scrollWidth <= innerWidth,
              ),
            ).toBeTruthy();
            await page.locator("footer .primary").click();
            await page.locator("footer .primary").click();
            const road = page.locator(".road");
            await expect(road.locator("ol li span")).toHaveText(
              cliRoadmap(["--item", "Spring Boot", "--lang", locale]).steps.map(
                (s: { name: string }) => s.name,
              ),
            );
            await road.locator(".primary").click();
            await road
              .getByText(en ? "Simulate failure" : "Simular falha")
              .click();
            await road
              .getByText(
                en
                  ? "Interrupted after confirmation"
                  : "Interrupção após confirmação",
                { exact: true },
              )
              .click();
            await road
              .getByRole("button", {
                name: en ? "Verify again" : "Verificar novamente",
              })
              .click();
            await road
              .getByRole("button", {
                name: en
                  ? "Simulate folder selection"
                  : "Simular escolha da pasta",
              })
              .click();
            await expect(road.locator("h3")).toHaveText("Spring Boot");
            await road
              .getByRole("button", { name: en ? "History" : "Histórico" })
              .click();
            await expect(road.locator(".log-panel")).toContainText(
              en
                ? "Verified without reinstalling"
                : "Verificação aprovada sem reinstalar",
            );
            expect(
              await page
                .locator("dialog")
                .evaluate((d) => d.scrollWidth <= d.clientWidth),
            ).toBeTruthy();
            await road.locator(":scope > button.link").click();
          }
        } finally {
          await page.close();
        }
      },
    );
  }
}

test("native history is separate from inventory and rejects invalid data", async ({
  page,
}) => {
  await page.addInitScript(() => {
    let reads = 0;
    (window as any).__TAURI__ = {
      core: {
        invoke: async (cmd: string) => {
          if (cmd !== "local_history") throw Error("unavailable");
          reads++;
          if (reads === 1)
            return [
              {
                started: 1780000000,
                status: "closed",
                passed: 1,
                checks: 2,
                tool: "VS Code",
                version: "1.150.0",
                operation: "install",
                revision: "private-canary",
              },
            ];
          if (reads === 2)
            return [
              {
                started: 1780000000,
                status: "private-canary",
                passed: 3,
                checks: 2,
              },
            ];
          if (reads === 3) return [];
          throw Error("private-canary");
        },
      },
    };
  });
  await open(page, true);
  await page.getByRole("tab", { name: "Diagnóstico" }).click();
  const section = page.locator(".local-history");
  const button = section.getByRole("button");
  await expect(section.locator("time")).toHaveCount(0);
  await button.click();
  await expect(section).toContainText("VS Code 1.150.0");
  await expect(section).toContainText("Instalação");
  await expect(section).toContainText("Etapas aprovadas · 1/2");
  await expect(section).not.toContainText("private-canary");
  await page.locator(".language").click();
  await expect(section).toContainText("Steps passed · 1/2");
  await button.click();
  await expect(section).toContainText("History unavailable");
  await expect(section.locator("time")).toHaveCount(0);
  await button.click();
  await expect(section).toContainText("No executions recorded");
  await button.click();
  await expect(section).toContainText("History unavailable");
  await expect(section).not.toContainText("private-canary");
});
test("HTML preview never offers a local database operation", async ({
  page,
}) => {
  await open(page, true);
  await expect(page.locator(".local-history")).toContainText(
    "Abra o aplicativo Linux",
  );
  await expect(page.locator(".local-history button")).toHaveCount(0);
});

test("automatic editor flow distinguishes failed save and verifies existing editor", async ({
  page,
}) => {
  await page.addInitScript(
    (snapshot) => {
      let installed = false;
      (window as any).applies = 0;
      (window as any).__TAURI__ = {
        core: {
          Channel: class {
            onmessage = () => {};
          },
          invoke: async (cmd: string, args: any) => {
            if (cmd === "inventory") return snapshot;
            if (cmd === "batch")
              return {
                revision: "batch",
                packages: [],
                changes: [],
                rows: [
                  {
                    id: "code",
                    route: "VS Code",
                    state: args.revision
                      ? args.editor
                        ? "done"
                        : "blocked"
                      : "pending",
                  },
                ],
              };
            if (cmd !== "editor") throw Error();
            if (!args.revision)
              return {
                existing: installed,
                version: "1.2.3",
                size: installed ? 0 : 2000,
                digest: "a".repeat(64),
                revision: "b".repeat(64),
              };
            if (args.revision !== "b".repeat(64)) throw Error();
            (window as any).applies++;
            args.progress.onmessage("ready");
            await new Promise((done) => setTimeout(done, 300));
            const verified = installed;
            installed = true;
            return { installed, verified, error: verified ? null : "timeout" };
          },
        },
      };
    },
    JSON.parse(readFileSync("src/sample.json", "utf8")),
  );
  await previewRun(page, "VS Code");
  const panel = page.locator(".batch");
  await expect(page.locator(".simulation")).toHaveCount(0);
  await expect(panel).toContainText("Bloqueada");
  await panel.getByText("Reavaliar seleção").click();
  await expect(panel).toContainText("verificado sem reinstalar"); await panel.getByText("Fechar",{exact:true}).click();
  await expect(panel).toBeHidden();
  await expect(page.locator(".result-notice")).toContainText(
    "verificado sem reinstalar",
  );
  expect(await page.evaluate(() => (window as any).applies)).toBe(2);
});
test("offline preview cannot request a real editor install", async ({
  page,
}) => {
  await previewRun(page, "VS Code");
  await expect(page.locator(".real-code button")).toHaveCount(0);
  await expect(page.locator(".real-code")).toContainText("apenas a simulação");
});
test("zoom controls, wheel, keyboard, persistence and exclusive simulation tabs", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1280, height: 727 });
  const road = await previewRun(page, "VS Code");
  const buttons = road.locator(":scope > .mode button");
  await buttons.nth(1).click();
  await buttons.nth(2).click();
  await expect(road.locator(":scope > .mode [aria-pressed=true]")).toHaveText(
    "Histórico",
  );
  await buttons.first().click();
  await expect(road.locator(".log-panel")).toBeHidden();
  await expect(road.locator(":scope > .mode [aria-pressed=true]")).toHaveText(
    "Manual",
  );
  await expect(page.locator("dialog .zoom")).toHaveCount(0);
  await page.keyboard.press("Escape");
  const zoom = page.locator("header .zoom");
  await zoom.locator("button").first().click();
  await expect(zoom).toContainText("90%");
  await page.keyboard.press("Control+Equal");
  await expect(zoom).toContainText("100%");
  await page.mouse.move(590, 250);
  await page.keyboard.down("Control");
  await page.mouse.wheel(0, 100);
  await page.keyboard.up("Control");
  await expect(zoom).toContainText("90%");
  await page.reload();
  await expect(page.locator("header .zoom")).toContainText("90%");
  await page.keyboard.press("Control+0");
  await expect(page.locator("header .zoom")).toContainText("100%");
});
test("single tool and review action fit the Mint desktop at default zoom", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1280, height: 727 });
  await open(page);
  await page.locator("aside").getByText("Ferramentas").click();
  await page.getByLabel("VS Code", { exact: true }).check();
  await page.locator(".catalog-bar .primary").click();
  await expect(page.locator("footer .primary")).toBeInViewport({ ratio: 1 });
  await expect(page.locator(".tool").first()).toBeInViewport({ ratio: 1 });
  await expect(page.locator("footer .adjust")).toBeInViewport({ ratio: 1 });
});
test("catalog remembers layout and order without changing the selection", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await open(page);
  const tools = page.locator("aside").getByText("Ferramentas");
  await tools.click();
  const opts = page.locator(".display-options select");
  await expect(opts.first()).toHaveValue("compact");
  await expect(opts.last()).toHaveValue("az");
  const check = page.getByLabel("VS Code", { exact: true });
  await check.check();
  for (const view of [
    "smallIcons",
    "mediumIcons",
    "largeIcons",
    "medium",
    "large",
    "cards",
    "compact",
    "details",
  ]) {
    await opts.first().selectOption(view);
    await expect(check).toBeChecked();
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBeTruthy();
  }
  await opts.last().selectOption("za");
  await expect(page.locator(".card-top strong").first()).not.toHaveText(
    "Angular",
  );
  await page.reload();
  await tools.click();
  await expect(opts.first()).toHaveValue("details");
  await expect(opts.last()).toHaveValue("za");
});
test("history is one line per execution at Mint size", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.addInitScript(() => {
    (window as any).__TAURI__ = {
      core: {
        invoke: async (cmd: string) => {
          if (cmd !== "local_history") throw Error();
          return [null, "install", "verify"].map((operation) => ({
            tool: "VS Code",
            version: operation ? "1.150.0" : null,
            started: 1780000000,
            status: "closed",
            passed: 1,
            checks: 1,
            operation,
          }));
        },
      },
    };
  });
  await open(page, true);
  await page.getByRole("tab", { name: "Diagnóstico" }).click();
  await page.locator(".local-history button").click();
  await expect(page.locator(".past-line")).toHaveCount(3);
  await expect(page.locator(".past-line").first()).toContainText(
    "Teste de gravação",
  );
  await expect(page.locator(".local-history")).not.toContainText(
    "Tipo desconhecido",
  );
  await expect(page.locator(".past-line").nth(1)).toContainText("Instalação");
  await expect(page.locator(".past-line").nth(2)).toContainText("Verificação");
  expect(
    await page
      .locator(".past-line")
      .evaluateAll((rows) =>
        rows.every(
          (row) =>
            row.clientHeight < 52 &&
            row.parentElement!.scrollWidth <=
              row.parentElement!.clientWidth + 1,
        ),
      ),
  ).toBeTruthy();
});
test("Studies uses Oracle Desktop for SQL and VS Code for programming", async ({
  page,
}) => {
  await open(page);
  const profile = page.locator(".profile").filter({ hasText: "Estudos" });
  await expect(profile).toHaveCount(1);
  await profile.click();
  const chips = page.locator(".chips");
  for (const name of [
    "VS Code",
    "Git",
    "Python 3",
    "Python venv",
    "Oracle HR",
    "Oracle SQL Developer Desktop",
    "OpenJDK 17",
    "bsdtar",
    "Podman",
    "Oracle AI Database Free",
  ])
    await expect(chips.getByLabel(name, { exact: true })).toBeChecked();
  await expect(chips.locator("input:checked")).toHaveCount(10);
  page.once("dialog", (d) => d.accept());
  await chips.getByLabel("Oracle HR", { exact: true }).uncheck();
  await expect(chips.getByLabel("Podman", { exact: true })).not.toBeChecked();
  await expect(chips).not.toContainText("SQLite");
  await expect(chips).not.toContainText("Oracle SQL Developer for VS Code");
});
test("legacy study choices merge without duplicates or lost custom items", async ({
  page,
}) => {
  await page.addInitScript(() => {
    const plan = {
      pt: "Anterior",
      en: "Previous",
      description: "",
      english: "",
    };
    localStorage.setItem(
      "devstation.profiles",
      JSON.stringify([
        { ...plan, id: "beginner", items: ["code", "SQLite", "Bruno"] },
        { ...plan, id: "studies", items: ["code", "SQLcl"] },
      ]),
    );
  });
  await open(page);
  await page.locator(".profile").last().click();
  await expect(page.locator(".chips input:checked")).toHaveCount(4);
  await expect(page.locator(".chips")).toContainText("Bruno");
  await expect(page.locator(".chips")).toContainText("SQLcl");
});
test("real batch continues after initial approval and returns only after verification", async ({
  page,
}) => {
  await page.addInitScript(
    (snapshot) => {
      (window as any).batchApply = 0;
      (window as any).__TAURI__ = {
        core: {
          Channel: class {
            onmessage = () => {};
          },
          invoke: async (cmd: string, args: any) => {
            if (cmd === "inventory") return snapshot;
            if (cmd === "local_history") return [];
            if (cmd !== "batch") throw Error();
            const row = {
              id: "git",
              route: "APT",
              state: "pending",
              target: "git",
            };
            if (!args.revision)
              return {
                revision: "test",
                packages: ["git"],
                changes: ["git=1"],
                rows: [row],
              };
            (window as any).batchApply++;
            args.progress.onmessage({ ...row, state: "running" });
            return { rows: [{ ...row, state: "done" }] };
          },
        },
      };
    },
    JSON.parse(readFileSync("src/sample.json", "utf8")),
  );
  await previewRun(page, "Git");
  const panel = page.locator(".batch");
  await expect(panel.getByText("Verificar instalação")).toHaveCount(0);
  await expect.poll(() => page.evaluate(() => (window as any).batchApply)).toBe(1);
  await expect(panel).toContainText("Instalação concluída");
  await panel.getByText("Fechar",{exact:true}).click();
  await expect(page.locator(".result-notice")).toContainText("1/1");
  await expect(page.getByRole("dialog")).toBeHidden();
  await page.getByRole("button", { name: "Ver histórico", exact: true }).click();
  await expect(page.getByRole("tab", { name: "Diagnóstico" })).toHaveAttribute(
    "aria-selected", "true",
  );
  await expect(page.locator(".local-history")).toContainText(
    "Nenhuma execução registrada.",
  );
});
for (const profile of [true, false]) {
  test("removal requires confirmation, scope " + profile, async ({ page }) => {
    await page.addInitScript(
      (snapshot) => {
        (window as any).removed = 0;
        (window as any).__TAURI__ = {
          core: {
            Channel: class {
              onmessage = () => {};
            },
            invoke: async (cmd: string, a: any) => {
              if (cmd === "inventory") return snapshot;
              if (cmd !== "batch" || !a.remove) throw Error();
              const row = {
                id: "git",
                state: "pending",
                route: "APT",
                external: a.profile === "single",
                target: "git 1.2",
              };
              if (!a.revision)
                return {
                  revision: "abc",
                  rows: [row],
                };
              (window as any).removed++;
              return { rows: [{ ...row, state: "removed" }] };
            },
          },
        };
      },
      JSON.parse(readFileSync("src/sample.json", "utf8")),
    );
    await open(page);
    if (profile) {
      await page.locator("aside").getByText("Perfil", { exact: true }).click();
      await page.locator("footer .primary").click();
    } else {
      await page.locator("aside").getByText("Ferramentas").click();
      await page.getByLabel("Git", { exact: true }).check();
      await page.locator(".catalog-bar .primary").click();
    }
    await page.locator(".remove-action").click();
    const panel = page.locator(".batch");
    await expect(panel).toContainText("todos os usuários");
    await expect(panel).toContainText(profile ? "DevStation" : "Externa");
    expect(await page.evaluate(() => (window as any).removed)).toBe(0);
    await panel.getByText("Confirmar desinstalação").click();
    await expect(panel).toContainText("Removida");
    await expect(panel).toContainText("As desinstalações terminaram. Clique em Fechar.");
    await panel.getByRole("button",{name:"Fechar", exact:true}).click();
    await expect(panel).toBeHidden();
    expect(await page.evaluate(() => (window as any).removed)).toBe(1);
  });
}
test("installed first, toggle the absent group without mixing uncertain entries", async ({
  page,
}) => {
  await open(page, true);
  await page.getByRole("tab", { name: "Inventário" }).click();
  const btn = page.locator(".inventory-toggle");
  await expect(btn).toHaveAttribute("aria-expanded", "false");
  await expect(page.locator(".ov-row.state2")).toHaveCount(0);
  await btn.click();
  await expect(btn).toHaveAttribute("aria-expanded", "true");
  await expect(page.locator(".ov-row")).toHaveCount(7);
  await expect(page.locator(".ov-row").nth(5)).toHaveClass(/state2/);
  await expect(page.locator(".ov-row").nth(6)).toHaveClass(/state2/);
  await btn.click();
  await expect(page.locator(".ov-row")).toHaveCount(5);
});
test("APT index retry shows required dependency changes before approval", async ({
  page,
}) => {
  await page.addInitScript(
    (snapshot) => {
      let updated = false;
      (window as any).count = 0;
      (window as any).__TAURI__ = {
        core: {
          Channel: class {
            onmessage = () => {};
          },
          invoke: async (cmd: string, a: any) => {
            if (cmd === "inventory") return snapshot;
            if (cmd === "refresh_apt") {
              updated = true;
              return true;
            }
            if (cmd !== "batch") throw Error();
            if (a.revision) (window as any).count++;
            return {
              revision: "abc",
              packages: updated ? ["sqlite3"] : [],
              changes: updated ? ["sqlite3=1"] : [],
              updates: updated ? ["libsqlite3-0 · 1 → 2"] : [],
              rows: [
                {
                  id: "SQLite",
                  state: updated
                    ? a.revision
                      ? "done"
                      : "pending"
                    : "blocked",
                  reason: updated ? null : "apt_resolution",
                  route: "APT",
                },
              ],
            };
          },
        },
      };
    },
    JSON.parse(readFileSync("src/sample.json", "utf8")),
  );
  await previewRun(page, "SQLite");
  await page.getByText("Tentar novamente com os pacotes do Linux").click();
  await expect.poll(() => page.evaluate(() => (window as any).count)).toBe(1);
  const panel = page.locator(".batch");
  await expect(panel).toContainText("Instalação concluída");
  await panel.getByText("Fechar",{exact:true}).click();
  await expect(page.locator(".result-notice")).toContainText("1/1");
});
for (const action of ["install", "update", "reinstall", "remove"]) {
  test("overview bulk review and progress " + action, async ({ page }) => {
    await page.addInitScript((action) => {
      const ids = ["curl", "wget"];
      (window as any).approved = false;
      const channels = new WeakSet();
      (window as any).__TAURI__ = {
        core: {
          Channel: class {
            onmessage = () => {};
          },
          invoke: async (cmd: string, args: any) => {
            if (cmd === "inventory")
              return {
                time: 1797233400,
                services: [],
                tools: ids.map((id) => ({
                  id,
                  presence: action === "install" ? "AbsentInScope" : "Present",
                  source: "dpkg",
                  version: "1",
                  candidate: "2",
                  freshness: "Outdated",
                })),
              };
            if (cmd !== "batch") throw Error();
            if (channels.has(args.progress)) throw Error("reused channel");
            channels.add(args.progress);
            if (
              args.ids.length !== 2 ||
              !ids.every((id) => args.ids.includes(id)) ||
              (args.remove ? "remove" : args.action) !== action
            )
              throw Error();
            const rows = ids.map((id) => ({
              id,
              route: "APT",
              state: "pending",
            }));
            if (!args.revision)
              return { revision: "abc", rows, packages: [], changes: [] };
            (window as any).approved = true;
            args.progress.onmessage({
              ...rows[0],
              phase: action==="update" ? "apt" : undefined,
              state: "running",
              task: "download",
              percent: 45,
            });
            await new Promise((r) => setTimeout(r, 700));
            return {
              rows: rows.map((r) => ({
                ...r,
                state: action === "remove" ? "removed" : "done",
              })),
            };
          },
        },
      };
    }, action);
    await open(page, true);
    await page
      .locator(".metrics button")
      .nth(action === "install" ? 2 : 1)
      .click();
    await page.getByLabel("Selecionar lista").check();
    if (action === "update") page.once("dialog", async d => { expect(d.message()).toContain("Atualizar as ferramentas"); await d.accept(); });
    await page.locator('[data-action="' + action + '"]').click();
    if (action === "install") await page.locator("footer .start").click();
    await expect(page.locator(".batch-row")).toHaveCount(2);
    if (action !== "install" && action !== "update") {
      expect(await page.evaluate(() => (window as any).approved)).toBe(false);
      await page.locator(".batch-action button.primary").click();
    }
    await expect(page.locator(".tool-progress progress")).toHaveAttribute(
      "value",
      "45",
    );
    await expect(page.getByText("Confirmar atualização")).toHaveCount(0); await page.locator(".batch-action").getByText("Fechar",{exact:true}).click();
    await expect(page.locator(".result-notice")).toContainText(action === "remove" ? "Removidas 2" : "2/2");
  });
}
test("Studies reuses an existing VS Code without repeating the editor apply", async ({
  page,
}) => {
  await page.addInitScript(
    (snapshot) => {
      (window as any).editorRuns = 0;
      (window as any).__TAURI__ = {
        core: {
          Channel: class {
            onmessage = () => {};
          },
          invoke: async (cmd: string, args: any) => {
            if (cmd === "inventory") return snapshot;
            if (cmd === "editor") {
              if (args.revision) (window as any).editorRuns++;
              return {
                existing: true,
                version: "1.150.0",
                revision: "f".repeat(64),
              };
            }
            if (cmd !== "batch") throw Error();
            const rows = args.ids.map((id: string) => ({
              id,
              route: id === "code" ? "VS Code" : "APT",
              state: args.revision
                ? "present"
                : id === "code" || id === "bsdtar"
                  ? "pending"
                  : "present",
            }));
            return {
              rows,
              packages: ["libarchive-tools"],
              changes: ["libarchive-tools=1"],
              revision: "review",
            };
          },
        },
      };
    },
    JSON.parse(readFileSync("src/sample.json", "utf8")),
  );
  await open(page);
  await page.locator(".profile").filter({ hasText: "Estudos" }).click();
  await page.locator("footer .primary").click();
  await page.locator("footer .primary").click();
  const row = page.locator(".batch-row").filter({ hasText: "1.150.0" });

  await expect(page.locator(".result-notice")).toContainText("10/10");
  expect(await page.evaluate(() => (window as any).editorRuns)).toBe(0);
});

test("Python.org is informational, only APT revisions trigger updates", async ({
  page,
}) => {
  await page.addInitScript(() => {
    let calls = 0;
    (window as any).__TAURI__ = {
      core: {
        invoke: async (cmd: string) => {
          if (cmd === "releases")
            return {
              python3: { latest: "3.15.3", lines: { "3.12": "3.12.16" } },
            };
          if (cmd !== "inventory") return {};
          const n = calls++;
          return {
            os: "linuxmint",
            arch: "x86_64",
            time: 1780000000,
            services: [],
            tools: [
              {
                id: "python3",
                presence: "Present",
                source: n ? "dpkg" : "--version",
                version: n ? "3.12.3-1ubuntu0.9" : "3.12.3",
                candidate:
                  n === 2
                    ? "3.12.3-1ubuntu0.18"
                    : n
                      ? "3.12.3-1ubuntu0.9"
                      : null,
                freshness: n === 2 ? "Outdated" : n ? "Same" : "Unknown",
              },
            ],
          };
        },
      },
    };
  });
  await open(page, true);
  await page.getByRole("tab", { name: "Inventário" }).click();
  const row = page
    .locator(".overview summary")
    .filter({ hasText: "Python 3" })
    .first();
  await expect(row).toContainText("Instalada");
  await row.click();
  await expect(page.getByText(/python.org.*3\.15\.3/).first()).toBeVisible();
  await expect(row).not.toContainText("3.12.16");
  await page.getByText("Atualizar leitura").click();
  await expect(row).toContainText("Atualizada");
  await page.getByText("Atualizar leitura").click();
  await expect(row).toContainText("Atualização disponível");
  await expect(row).toContainText("3.12.3-1ubuntu0.18");
});

test("source refresh precedes scan, distinguishes Oracle references and cache", async ({
  page,
}) => {
  await page.addInitScript(() => {
    const calls: string[] = [];
    (window as any).calls = calls;
    (window as any).__TAURI__ = {
      core: {
        invoke: async (cmd: string, args: any) => {
          calls.push(cmd);
          if (cmd === "registry_updates") {
            if (args.ids.length) return {};
            const ref = (version: string, cached = false) => ({
              host: "www.oracle.com",
              version,
              checked: 1780000000,
              cached,
            });
            return {
              "Oracle SQL Developer Desktop": ref("26.2.0.186.2220"),
              "Oracle AI Database Free": ref("23.26.4"),
              "Oracle SQL Developer for VS Code": ref("26.3.3"),
              Dart: ref("3.10.0", true),
            };
          }
          if (cmd === "inventory")
            return {
              os: "linuxmint",
              time: 1780000000,
              services: [],
              tools: Object.entries({
                "Oracle SQL Developer Desktop": "26.2.0.186.2220",
                "Oracle AI Database Free": "23.26.0",
                "Oracle SQL Developer for VS Code": "26.3.2",
                "Oracle HR": null,
                Dart: "3.9.0",
              }).map(([id, version]) => ({
                id,
                version,
                presence: "Present",
                source: "Local",
              })),
            };
          return {};
        },
      },
    };
  });
  await open(page, true);
  const row = (k: string) => page.locator('[data-tool="' + k + '"] .ov-row');
  await expect(row("Oracle SQL Developer Desktop")).toContainText("Atualizada");
  await expect(row("Oracle AI Database Free")).toContainText("23.26.4");
  await expect(row("Oracle AI Database Free")).toContainText("Referência");
  await expect(row("Oracle SQL Developer for VS Code")).toContainText(
    "Atualização disponível",
  );
  await expect(row("Oracle HR")).toContainText("Não se aplica");
  await expect(row("Dart")).toContainText("Em cache");
  await expect(page.locator(".metrics b").nth(1)).toHaveText("1");
  const calls = await page.evaluate(() => (window as any).calls);
  expect(calls.indexOf("inventory")).toBeGreaterThan(
    calls.indexOf("registry_updates"),
  );
});

test("21 installed, 19 current and two others with no duplicate rows", async ({
  page,
}) => {
  await page.addInitScript(() => {
    const tools = [
      "bsdtar",
      "build-essential",
      "ca-certificates",
      "curl",
      "Firefox",
      "git",
      "Google Chrome",
      "OpenJDK 17",
      "Oracle SQL Developer Desktop",
      "Oracle SQL Developer for VS Code",
      "pkg-config",
      "podman",
      "python3",
      "venv",
      "SQLite",
      "unzip",
      "code",
      "wget",
      "Dart",
      "Oracle HR",
      "Oracle AI Database Free",
    ].map((id, i) => ({
      id,
      presence: "Present",
      source: i >= 18 ? "Local" : "dpkg",
      version: i === 19 ? null : "3.1.0",
      candidate: i >= 18 ? null : "3.1.0",
      freshness: "Unknown",
    }));
    (window as any).__TAURI__ = {
      core: {
        invoke: async (cmd: string, args: any) => {
          if (cmd === "inventory")
            return { tools, os: "linuxmint", time: 1780000000, services: [] };
          if (cmd === "registry_updates" && !args.ids.length)
            return {
              Dart: {
                host: "storage.googleapis.com",
                version: "3.1.0",
                checked: 1780000000,
                cached: false,
              },
              "Oracle AI Database Free": {
                host: "www.oracle.com",
                version: "3.1.0",
                checked: 1780000000,
                cached: true,
              },
            };
          return {};
        },
      },
    };
  });
  await open(page, true);
  const rows = page.locator(".ov-row"),
    tiles = page.locator(".metrics button");
  await expect(rows).toHaveCount(21);
  await expect(page.locator(".metrics b")).toHaveText([
    "19",
    "0",
    "0",
    "0",
    "2",
  ]);
  await tiles.nth(0).click();
  await expect(rows).toHaveCount(19);
  await expect(page.locator(".ov-row.state0")).toHaveCount(19);
  await page.getByRole("tab", { name: "Resumo" }).click();
  await tiles.nth(4).click();
  await expect(rows).toHaveCount(2);
  await expect(rows).toContainText([/Oracle AI Database Free/, /Oracle HR/]);
  await page.getByText("Limpar filtro").click();
  await expect(rows).toHaveCount(21);
});

test("Oracle HR migration requires a live version and explicit approval", async ({
  page,
}) => {
  await page.addInitScript(() => {
    const id = "Oracle AI Database Free";
    (window as any).__TAURI__ = {
      core: {
        Channel: class {
          onmessage = () => {};
        },
        invoke: async (cmd: string, args: any) => {
          if (cmd === "inventory")
            return {
              time: 1797233400,
              services: [],
              tools: [
                {
                  id,
                  presence: "Present",
                  source: "Oracle SQL",
                  version: "23.26.0",
                },
              ],
            };
          if (cmd === "registry_updates")
            return args.ids.length
              ? {}
              : {
                  [id]: {
                    host: "www.oracle.com",
                    version: "23.26.4",
                    checked: 1797233400,
                    cached: false,
                  },
                };
          if (cmd !== "batch") throw Error();
          const row = {
            id,
            route: "Oracle",
            state: "pending",
            target: "23.26.0 → 23.26.4 · HR",
          };
          if (!args.revision)
            return { revision: "rev", rows: [row], packages: [], changes: [] };
          (window as any).approved = args.oracle;
          return { rows: [{ ...row, state: "done" }] };
        },
      },
    };
  });
  await open(page, true);
  await page.getByRole("tab", { name: "Inventário" }).click();
  await expect(page.locator(".ov-row")).toContainText("Atualização disponível");
  await page.getByLabel("Selecionar lista").check();
  await expect(page.locator('[data-action="reinstall"]')).toBeDisabled();
  await page.locator('[data-action="update"]').click();
  await expect(page.locator(".batch-row")).toContainText("23.26.4");
  const button = page.getByRole("button", { name: "Confirmar atualização" });
  await expect(button).toBeEnabled();
  await expect(page.locator(".oracle-opt input")).toHaveCount(0);
  await button.click();
  await expect
    .poll(() => page.evaluate(() => (window as any).approved))
    .toBe(true);
});

test("desktop shortcuts default on and persist opt-out", async ({ page }) => {
  await open(page, true);
  for (const first of [true, false]) {
    await page.getByRole("button", { name: "Preferências" }).first().click();
    const checkbox = page.getByRole("checkbox", {
      name: "Criar atalhos de aplicativos",
    });
    if (first) {
      await expect(checkbox).toBeChecked();
      await checkbox.uncheck();
      await page.reload();
    } else await expect(checkbox).not.toBeChecked();
  }
});

test("HR access works from inventory with existing SQL Developer", async ({
  page,
}) => {
  await page.addInitScript(() => {
    (window as any).__TAURI__ = {
      core: {
        invoke: async (cmd: string, args: any) => {
          if (cmd === "inventory")
            return {
              time: 1797233400,
              services: [],
              tools: [
                {
                  id: "Oracle SQL Developer Desktop",
                  presence: "Present",
                  source: "DevStation",
                  version: "26.2.0.186.2220",
                },
              ],
            };
          if (cmd === "oracle_hr") return args.password ? "closed" : "ready";
          return {};
        },
      },
    };
  });
  await open(page, true);
  await page.getByRole("button", { name: /Abrir Oracle HR/ }).click();
  await expect(page.locator(".hr-access")).toContainText("hr / hr");
  await expect(page.locator(".hr-access")).toContainText("FREEPDB1");
  await page.getByRole("button", { name: /Ver senha HR/ }).click();
  await expect(page.locator(".hr-access")).toContainText("hr.json");
});

test("clean profile refreshes lists before review, reports DNS and requires approval", async ({
  page,
}) => {
  await page.addInitScript(
    (snapshot) => {
      let tries = 0;
      (window as any).__TAURI__ = {
        core: {
          Channel: class {
            onmessage = () => {};
          },
          invoke: async (cmd: string, a: any) => {
            if (cmd === "inventory") return snapshot;
            if (cmd === "refresh_apt") {
              if (++tries === 1) throw "apt_dns";
              return true;
            }
            if (cmd !== "batch") throw Error();
            if (a.revision) throw Error("unexpected install");
            return tries < 2
              ? {
                  prepareLinux: true,
                  revision: "prepare-linux",
                  packages: [],
                  changes: [],
                  rows: [],
                }
              : {
                  revision: "reviewed",
                  packages: ["sqlite3"],
                  changes: ["sqlite3=1"],
                  rows: [{ id: "SQLite", route: "APT", state: "pending" }],
                };
          },
        },
      };
    },
    JSON.parse(readFileSync("src/sample.json", "utf8")),
  );
  await previewRun(page, "SQLite");
  await expect(page.locator(".batch-action")).toContainText("DNS");
  await expect(page.locator(".batch-rows")).toContainText("SQLite");
  await expect(
    page.getByRole("button", { name: "Atualizar índice APT", exact: true }),
  ).toHaveCount(0);
  await page.locator(".batch-action button.primary").click();
  await expect(page.getByRole("button", { name: "Autorizar instalação" })).toHaveCount(0);
});

test("profile retains VS Code network failure after batch returns", async ({
  page,
}) => {
  await page.addInitScript(
    (snapshot) => {
      (window as any).__TAURI__ = {
        core: {
          Channel: class {
            onmessage = () => {};
          },
          invoke: async (cmd: string, a: any) => {
            if (cmd === "inventory") return snapshot;
            if (cmd === "editor") throw "network";
            if (cmd !== "batch") throw Error();
            return {
              revision: "reviewed",
              packages: ["sqlite3"],
              changes: ["sqlite3=1"],
              rows: [
                {
                  id: "code",
                  route: "VS Code",
                  state: a.revision ? "blocked" : "pending",
                },
                {
                  id: "SQLite",
                  route: "APT",
                  state: a.revision ? "done" : "pending",
                },
              ],
            };
          },
        },
      };
    },
    JSON.parse(readFileSync("src/sample.json", "utf8")),
  );
  await previewRun(page, "VS Code");
  await expect(page.locator(".batch-rows")).toContainText("Microsoft");
  await expect(page.locator(".batch-action")).toContainText("1/2");
  await expect(page.locator(".batch-rows")).toContainText("Microsoft");
});

test("background installation survives navigation and stops after current task", async ({
  page,
}) => {
  await page.addInitScript(
    (snapshot) => {
      const w = window as any;
      w.__TAURI__ = {
        core: {
          Channel: class {
            onmessage = () => {};
          },
          invoke: async (cmd: string, a: any) => {
            if (cmd === "inventory") return snapshot;
            if (cmd === "request_stop") {
              w.stopId = a.jobId;
              return true;
            }
            if (cmd !== "batch") throw Error();
            const row = { id: "SQLite", route: "APT", state: "pending" };
            if (!a.revision)
              return {
                revision: "key",
                rows: [row],
                packages: ["sqlite3"],
                changes: ["sqlite3=1"],
              };
            w.batchId = a.jobId;
            a.progress.onmessage({ ...row, state: "running", percent: 42 });
            await new Promise((resolve) => {
              w.finishBatch = resolve;
            });
            return { rows: [{ ...row, state: "done" }] };
          },
        },
      };
    },
    JSON.parse(readFileSync("src/sample.json", "utf8")),
  );
  await previewRun(page, "SQLite");
  const dialog = page.locator(".install-window");
  await expect(dialog.locator('[data-phase="running"]')).toBeVisible();
  for (const [selector, delta] of [
    [".dialog-head h2", 20],
    [".grip", -45],
  ] as const) {
    const b = (await dialog.locator(selector).boundingBox())!;
    const x = b.x + b.width * 0.8,
      y = b.y + b.height * 0.8;
    const before = (await dialog.boundingBox())!;
    await page.mouse.move(x, y);
    await page.mouse.down();
    await page.mouse.move(x + delta, y + delta);
    await page.mouse.up();
    const after = (await dialog.boundingBox())!;
    expect(
      selector === ".grip" ? after.width - before.width : after.x - before.x,
    ).toBeCloseTo(delta, 0);
  }
  await dialog.locator(".dialog-head .square").last().click();
  await page.getByText("Continuar em segundo plano").click();
  await expect(dialog).toBeHidden();
  await page.locator("aside").getByText("Visão geral").click();
  await expect(page.locator(".activity-strip")).toContainText("42%");
  await page.locator("aside .extra button").first().click();
  await page.keyboard.press("Escape");
  await page.locator(".activity-strip").click();
  await expect(dialog).toBeVisible();
  await page.keyboard.press("Escape");
  await page.getByText("Parar instalação", { exact: true }).click();
  await expect(dialog).toContainText("Aguardando a etapa");
  expect(
    await page.evaluate(() => {
      const w = window as any;
      return w.stopId?.length === 32 && w.stopId === w.batchId;
    }),
  ).toBe(true);
  await page.evaluate(() => (window as any).finishBatch(true));
  await expect(dialog).toBeHidden();
  await expect(page.locator(".activity-strip")).toContainText("encerrada");
});

test("Studies lists all 10 tools while automatic APT refresh is pending", async ({
  page,
}) => {
  await page.addInitScript(
    (snapshot) => {
      const w = window as any;
      w.refreshes = 0;
      const channels = new WeakSet();
      w.__TAURI__ = {
        core: {
          Channel: class {},
          invoke: async (cmd: string, a: any) => {
            if (cmd === "inventory") return snapshot;
            if (a.progress) {
              if (channels.has(a.progress)) throw Error("channel already closed");
              channels.add(a.progress);
            }
            if (cmd === "refresh_apt") {
              a.progress.onmessage({phase:"index",percent:36});
              w.refreshes++;
              await new Promise((resolve) => {
                w.resumeApt = resolve;
              });
              return true;
            }
            if (cmd === "editor" && a.revision) {
              a.progress.onmessage({received:1024,total:2048});
              await new Promise(resolve=>{w.resumeCode=resolve});
              return {installed:true,verified:true};
            }
            if (cmd === "editor")
              return {
                existing: false,
                version: "1.150.0",
                revision: "a".repeat(64),
              };
            if (cmd !== "batch") throw Error();
            if (a.revision) {
              a.progress.onmessage({phase:"apt",task:"download",percent:62});
              await new Promise(resolve=>{w.resumeDownload=resolve});
              a.progress.onmessage({phase:"apt",task:"configure",package:"git",percent:74});
              await new Promise(resolve=>{w.resumeConfig=resolve});
              return { rows: a.ids.map((id: string) => ({id,route:"APT",state:"done"})) };
            }
            if (!w.refreshes)
              return {
                prepareLinux: true,
                rows: [],
                packages: [],
                changes: [],
                revision: "prepare-linux",
              };
            return {
              rows: a.ids.map((id: string) => ({
                id,
                route: id==="code"?"VS Code":"APT", target:id,
                state: "pending",
              })),
              packages: ["sqlite3"],
              changes: ["sqlite3=1"],
              revision: "current",
            };
          },
        },
      };
    },
    JSON.parse(readFileSync("src/sample.json", "utf8")),
  );
  await open(page);
  await page.locator(".profile").filter({ hasText: "Estudos" }).click();
  await page.locator("footer .primary").click();
  await page.locator("footer .primary").click();
  await expect(page.locator(".batch-head")).toContainText("automaticamente");
  await expect(page.locator(".batch-row")).toHaveCount(10);
  await expect(page.locator(".batch-rows")).toContainText("Oracle HR");
  await expect(page.locator(".batch-action button.primary")).toHaveCount(0);
  await expect(page.locator(".apt-live")).toContainText("36%");
  await page.evaluate(() => (window as any).resumeApt(true));
  await expect(page.locator(".tool-progress")).toContainText("50%");
  await page.evaluate(() => (window as any).resumeCode(true));
  await expect(page.locator(".apt-live")).toContainText("62%");
  await page.evaluate(() => (window as any).resumeDownload(true));
  await expect(page.locator(".apt-live")).toContainText("Configurando pacote · git · 74%");
  await expect(page.locator(".batch-row[data-phase=running]")).toContainText("Git");
  await page.evaluate(() => (window as any).resumeConfig(true));
  await expect(page.locator(".apt-live")).toHaveCount(0);
  await expect(page.getByText("Autorizar instalação")).toHaveCount(0);
  expect(await page.evaluate(() => (window as any).refreshes)).toBe(1);
});

test("profile blocks a partial refresh until a successful refresh and reviewed install", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1280, height: 728 });
  await page.addInitScript(
    (snapshot) => {
      const w = window as any;
      w.calls = [];
      w.__TAURI__ = {
        core: {
          Channel: class {},
          invoke: async (cmd: string, a: any) => {
            if (cmd === "inventory") return snapshot;
            if (cmd === "editor")
              return {
                existing: true,
                version: "1.150.0",
                revision: "f".repeat(64),
              };
            if (cmd === "refresh_apt") {
              w.calls.push("refresh");
              return w.calls.filter((c: string) => c === "refresh").length === 1
                ? { warning: "apt_dns" } : true;
            }
            if (cmd !== "batch") throw Error();
            if (!a.afterRefresh) {
              w.calls.push("check");
              return {
                prepareLinux: true,
                rows: [],
                packages: [],
                changes: [],
                revision: "prepare-linux",
              };
            }
            w.calls.push(a.revision ? "apply" : "review");
            return {
              rows: a.ids.map((id: string) => ({
                id,
                route: "APT",
                state: a.revision ? "done" : "pending",
              })),
              packages: ["git"],
              changes: ["git=1"],
              revision: "ok",
            };
          },
        },
      };
    },
    JSON.parse(readFileSync("src/sample.json", "utf8")),
  );
  await open(page);
  await page.locator(".profile").filter({ hasText: "Estudos" }).click();
  const top = page.locator(".review-top"),
    bottom = page.locator("footer .primary");
  await expect(top).toBeInViewport();
  const a = (await top.boundingBox())!,
    b = (await page.getByText("Salvar como novo").boundingBox())!;
  expect(a.x - b.x - b.width).toBeGreaterThan(40);
  expect(Math.abs(a.y - b.y)).toBeLessThan(6);
  await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
  await expect
    .poll(async () => {
      let box = (await bottom.boundingBox())!;
      return 728 - box.y - box.height;
    })
    .toBeGreaterThanOrEqual(12);
  await top.click();
  await page.locator("footer .primary").click();
  await expect(page.locator(".batch-action")).toContainText("DNS");
  expect(await page.evaluate(() => (window as any).calls)).toEqual(["check", "refresh"]);
  await expect(page.getByText("Autorizar instalação")).toHaveCount(0);
  await page.locator(".batch-action button.primary").click();
  await expect(page.getByText("Autorizar instalação")).toHaveCount(0);
  await page.locator(".batch-action").getByText("Fechar",{exact:true}).click();
  await expect(page.locator(".result-notice")).toContainText("10/10");
  expect(await page.evaluate(() => (window as any).calls)).toEqual([
    "check",
    "refresh",
    "check",
    "refresh",
    "review",
    "apply",
  ]);
});

test("initial scan shows indeterminate progress until actual inventory resolves", async ({ page }) => {
  await page.addInitScript(snapshot => {
    const w = window as any;
    w.__TAURI__ = {core: { Channel: class {}, invoke: async (cmd: string) => {
      if (cmd === "inventory") { await new Promise(resolve => { w.completeInventory = resolve; }); return snapshot; }
      throw Error();
    }}};
  }, JSON.parse(readFileSync("src/sample.json", "utf8")));
  await open(page, true);
  await expect(page.locator(".dev-welcome")).toBeVisible();
  await expect(page.getByText("Verificando seu sistema…")).toBeVisible();
  await expect(page.getByRole("progressbar", {name:"Leitura em andamento"})).toBeVisible();
  await expect(page.locator(".shell")).toHaveCount(0);
  await expect(page.locator("html")).toHaveClass("s0");
  await expect(page.getByText("Ferramentas instaladas · —")).toHaveCount(0);
  await expect.poll(() => page.evaluate(() => typeof (window as any).completeInventory)).toBe("function");
  await page.evaluate(() => (window as any).completeInventory());
  await expect(page.locator(".dev-welcome")).toHaveCount(0);
  await expect(page.locator("html")).toHaveClass("s6");
  await expect(page.locator(".scan-panel")).toHaveCount(0);
  await expect(page.locator(".metrics")).toBeVisible();
  await expect.poll(() => page.evaluate(() => localStorage.getItem("devstation.welcome.2.15"))).toBe("seen");
  await page.reload();
  await expect(page.locator(".dev-welcome")).toHaveCount(0);
  await expect(page.locator(".scan-panel")).toBeVisible();
  await expect.poll(() => page.evaluate(() => typeof (window as any).completeInventory)).toBe("function");
  await page.evaluate(() => (window as any).completeInventory());
  await expect(page.locator(".metrics")).toBeVisible();
});

test("review excludes one dependency, cancel leaves it selected, recheck restores it", async ({page}) => {
  await open(page);
  await page.locator("aside").getByText("Ferramentas").click();
  await page.getByLabel("Laravel",{exact:true}).check();
  await page.locator(".catalog-bar .primary").click();
  const composer=page.getByLabel("Composer",{exact:true});
  const laravel=page.getByLabel("Laravel",{exact:true});
  const php=page.getByLabel("PHP",{exact:true});
  await expect(composer).toBeChecked();
  page.once("dialog", d=>d.dismiss());
  await composer.click();
  await expect(composer).toBeChecked();
  page.once("dialog", d=>d.accept());
  await composer.click();
  await expect(composer).not.toBeChecked();
  await expect(laravel).toBeChecked();
  await expect(php).toBeChecked();
  await expect(page.locator(".excluded-note")).toBeVisible();
  await composer.check();
  await expect(composer).toBeChecked();
  await expect(laravel).toBeChecked();
});

test("native partial selection reaches batch without omitted dependency", async ({page}) => {
  await page.addInitScript(snapshot=>{
    const w=window as any;
    w.seen=[];
    w.__TAURI__={core:{Channel:class {onmessage=()=>{}},invoke:async(cmd:string,a:any)=>{
      if(cmd==="inventory") return snapshot;
      if(cmd==="batch"){
        w.seen.push({ids:a.ids,excluded:a.excluded,revision:a.revision});
        return {revision:"plan",packages:[],changes:[],rows:a.ids.map((id:string)=>({id,route:"APT",state:a.revision?"done":"pending"}))};
      }
      throw Error(cmd);
    }}};
  },JSON.parse(readFileSync("src/sample.json","utf8")));
  await open(page);
  await page.locator("aside").getByText("Ferramentas").click();
  await page.getByLabel("Laravel",{exact:true}).check();
  await page.locator(".catalog-bar .primary").click();
  page.once("dialog",d=>d.accept());
  await page.getByLabel("Composer",{exact:true}).click();
  await page.locator("footer .start").click();
  await expect.poll(()=>page.evaluate(()=> (window as any).seen.length)).toBe(2);
  const seen=await page.evaluate(()=> (window as any).seen);
  expect(seen[0].ids).toContain("Laravel");
  expect(seen[0].ids).not.toContain("Composer");
  expect(seen[0].excluded).toContain("Composer");
  expect(seen[1].ids).toEqual(seen[0].ids);
  expect(seen[1].excluded).toEqual(seen[0].excluded);
});

test("first-run welcome failure returns to overview without recording success", async ({page}) => {
  await page.addInitScript(() => {
    const w = window as any;
    w.__TAURI__ = {core: {Channel: class {}, invoke: async (cmd: string) => {
      if (cmd === "inventory") { await new Promise(resolve => { w.failInventory = resolve; }); throw Error("unavailable"); }
      throw Error();
    }}};
    localStorage.setItem("devstation.lang", "en");
  });
  await open(page, true);
  await expect(page.locator(".dev-welcome")).toBeVisible();
  await expect(page.getByRole("progressbar", {name:"Scan in progress"})).toBeVisible();
  await expect.poll(() => page.evaluate(() => typeof (window as any).failInventory)).toBe("function");
  await page.evaluate(() => (window as any).failInventory());
  await expect(page.locator(".dev-welcome")).toHaveCount(0);
  await expect(page.getByText("Scan failed. Try again.")).toBeVisible();
  expect(await page.evaluate(() => localStorage.getItem("devstation.welcome.2.15"))).toBeNull();
});

test("pending verification shows a result and closes without claiming success", async ({page}) => {
  await page.addInitScript(snapshot => {
    (window as any).__TAURI__ = {core:{
      Channel: class { onmessage = () => {}; },
      invoke: async (cmd:string, a:any) => {
        if(cmd==="inventory") return snapshot;
        if(cmd!=="batch") throw Error();
        const row = {id:"git",route:"APT"};
        if(!a.revision) return {revision:"mock",rows:[{...row,state:"pending"}]};
        await new Promise(resolve=>setTimeout(resolve,1500));
        return {rows:[{...row,state:"done",check:"pending"}]};
      }
    }};
  },JSON.parse(readFileSync("src/sample.json","utf8")));
  await previewRun(page,"Git");
  const panel=page.locator(".batch");
  await expect(panel.locator(".batch-wait")).toContainText("dependências");
  await expect(panel).toContainText("Operação finalizada");
  await expect(panel).toContainText("Verificação pendente");
  await expect(panel).not.toContainText("Instalação concluída");
  await panel.getByText("Fechar",{exact:true}).click();
  await expect(panel).toBeHidden();
  await expect(page.locator("aside")).toBeVisible();
});

test("Studies keeps HR access during an inconclusive scan", async ({page})=>{
  await page.addInitScript(() => {
    (window as any).__TAURI__ = {core:{invoke:async (cmd:string)=>{
      if(cmd==="inventory") return {time:1797233400,services:[],tools:[{id:"Oracle HR",presence:"Unknown",source:"Oracle"}]};
      if(cmd==="oracle_hr") return "account";
      return {};
    }}};
  });
  await open(page);
  await page.locator(".profile").filter({hasText:"Estudos"}).click();
  await page.locator("aside").getByText("Visão geral").click();
  await page.getByRole("button",{name:/Abrir Oracle HR/}).click();
  await expect(page.locator(".hr-access")).toContainText("reativar o laboratório");
});

test("native preferences and profile geometry across six styles", async ({page}) => {
  await page.setViewportSize({width:1280,height:800});
  await page.addInitScript(()=>{
    localStorage.setItem("devstation.style","1");
    localStorage.setItem("devstation.welcome.2.15","seen");
    (window as any).__TAURI__={core:{invoke:async (cmd:string)=>{
      if(cmd!=="inventory") throw Error("offline");
      return {time:1780000000,os:"linuxmint",release:"22.3",arch:"x86_64",
        desktop:"Cinnamon",target:"Planned",services:[],tools:[]};
    }}};
  });
  await open(page);
  await expect(page.locator("html")).toHaveClass("s0");
  await page.locator("aside .extra button").first().click();
  const panel=page.locator("dialog[open]");
  await expect(panel.locator("option")).toHaveCount(6);
  for(const style of [0,2,3,4,5,6]){
    await panel.locator("select").selectOption(String(style));
    await page.evaluate(()=>document.fonts.ready);
    await expect(panel).toHaveCSS("width","540px");
    await expect(panel).toHaveCSS("height","438px");
    await expect(panel.locator(".pref-actions button")).toHaveCount(3);
    expect.soft(await panel.locator(".pref-actions button").evaluateAll(nodes=>new Set(nodes.map(e=>e.getBoundingClientRect().top)).size)).toBe(1);
    expect.soft(await panel.evaluate(e=>e.scrollHeight<=e.clientHeight && e.scrollWidth<=e.clientWidth)).toBe(true);
    expect.soft(await page.locator(".profile strong").evaluateAll(nodes=>nodes.every(e=>e.clientWidth>120))).toBe(true);
    if(style===6) await expect(panel.locator(".square")).toHaveCSS("width","21px");
  }
  await panel.locator("select").selectOption("5");
  await page.keyboard.press("Escape");
  expect(await page.locator("aside").evaluate(e=>e.scrollWidth<=e.clientWidth)).toBe(true);
});

test("OpenClaw distinguishes local health from account login and only opens on request",async ({page})=>{
  await page.addInitScript(()=>{
    localStorage.setItem("devstation.welcome.2.15","seen");
    const calls:string[]=[];
    (window as any).workspaceCalls=calls;
    (window as any).__TAURI__={core:{invoke:async(cmd:string,args:any)=>{
      if(cmd==="inventory")return {time:1797233400,os:"linuxmint",release:"22.3",arch:"x86_64",desktop:"Cinnamon",target:"Planned",services:[],tools:[{id:"openclaw",presence:"Present",version:"2026.12.16",source:"npm-user"}]};
      if(cmd!=="workspace")return {};
      calls.push(args.action);
      if(args.action==="providers")return {checked:new Date().toISOString(),providers:[{provider:"openai",configured:true,status:"ok",methods:["oauth"],accounts:[{kind:"oauth",status:"ok",billing:"unknown"}]}],models:[],catalogReady:true,gatewayReady:true};
      if(args.action==="open")return true;
      return {gateway:true,bridge:true,room:true,cli:true,adaptive:true,skills:true,account:calls.includes("provider-sync")};
    }}};
  });
  await open(page,true);
  await page.getByRole("tab", { name: "OpenClaw" }).click();
  const panel=page.locator(".ds-workspace");
  await expect(panel).toContainText("Conta de IA · Pendente");
  await expect(panel).toContainText("Control Room · OK");
  await panel.getByRole("button",{name:"Provedores e modelos"}).click();
  page.once("dialog",d=>d.accept());
  await panel.getByText("Vincular ao Equilíbrio").click();
  await expect(panel).toContainText("Conta de IA · OK");
  await panel.getByText("Abrir ambiente",{exact:true}).click();
  await expect.poll(()=>page.evaluate(()=>(window as any).workspaceCalls)).toEqual(["status","providers","provider-sync","open"]);
});

test("OpenClaw keeps the overview in sync after the installation login",async ({page})=>{
  await page.addInitScript(()=>{
    localStorage.setItem("devstation.welcome.2.15","seen");
    (window as any).__TAURI__={core:{invoke:async(cmd:string)=>{
      if(cmd==="inventory")return {time:1797233400,os:"linuxmint",release:"22.3",arch:"x86_64",desktop:"Cinnamon",target:"Planned",services:[],tools:[{id:"openclaw",presence:"Present",version:"2026.12.16",source:"npm-user"}]};
      if(cmd==="workspace")return {gateway:true,bridge:false,room:true,cli:true,adaptive:true,skills:true,account:false};
      return {};
    }}};
  });
  await open(page,true);
  await page.getByRole("tab", { name: "OpenClaw" }).click();
  const panel=page.locator(".ds-workspace");
  await expect(panel).toContainText("Conta de IA · Pendente");
  await page.evaluate(()=>window.dispatchEvent(new CustomEvent("workspace-connected",{
    detail:{gateway:true,bridge:false,room:true,cli:true,adaptive:true,skills:true,account:true},
  })));
  await expect(panel).toContainText("Conta de IA · OK");
  await expect(panel).toContainText("Bridge · Pendente");
  await expect(panel.getByRole("button",{name:"Provedores e modelos"})).toBeEnabled();
});

test("OpenClaw shows local counts on request and flags incomplete history",async ({page})=>{
  await page.addInitScript(()=>{
    localStorage.setItem("devstation.welcome.2.15","seen");
    (window as any).__TAURI__={core:{invoke:async(cmd:string,args:any)=>{
      if(cmd==="inventory")return {time:1797233400,os:"linuxmint",release:"22.3",arch:"x86_64",desktop:"Cinnamon",target:"Planned",services:[],tools:[{id:"openclaw",presence:"Present",version:"2026.12.16",source:"npm-user"}]};
      if(cmd==="workspace" && args.action==="history")return {stores:2,main:3,executor:1,reviewer:0,other:0,archived:1,linked:2,partial:true,alternate:true,legacy:false};
      if(cmd==="workspace")return {gateway:false,bridge:false,room:false,cli:true,adaptive:true,skills:true,account:false};
      return {};
    }}};
  });
  await open(page,true);
  await page.getByRole("tab", { name: "OpenClaw" }).click();
  const panel=page.locator(".ds-workspace");
  await expect(panel).not.toContainText("Sessões locais");
  await panel.getByText("Consultar sessões").click();
  for(const text of ["Orquestrador 3","arquivadas 1","Vinculadas a projetos 2","Leitura incompleta","outra configuração"])
    await expect(panel).toContainText(text);
});

test("Local backup verifies selected archive, respects cancellation and exposes safety copy",async ({page})=>{
  await page.addInitScript(()=>{
    localStorage.setItem("devstation.welcome.2.15","seen");
    const id="a".repeat(32),safety="b".repeat(32);
    const row={id,created:"2026-12-26T12:00:00Z",version:"2026.12.16",size:1120,preventive:false};
    const log:string[]=[];
    (window as any).actions=log;
    (window as any).__TAURI__={core:{invoke:async(cmd:string,args:any)=>{
      if(cmd==="inventory")return {time:1797233400,os:"linuxmint",release:"22.3",arch:"x86_64",desktop:"Cinnamon",target:"Planned",services:[],tools:[{id:"openclaw",presence:"Present",version:"2026.12.16",source:"npm-user"}]};
      if(cmd!=="workspace")return {};
      log.push(args.action);
      if(args.action==="backups")return {rows:[],invalid:0};
      if(args.action==="backup-create" || args.action==="backup-verify:"+id)
        return {rows:[row],invalid:0,verified:id,technicalNames:["ariel-agent-skills"],projects:[{path:"/Projetos/ariel-agent-skills",revision:null,dirty:false,ahead:0},{path:"/sample",revision:"9af123",dirty:true,ahead:1}],external:[]};
      if(args.action==="backup-restore:"+id)return {rows:[{...row,id:safety,preventive:true},row],invalid:0,safety};
      return {gateway:true,bridge:true,room:true,cli:true,adaptive:true,skills:true,account:true};
    }}};
  });
  await open(page,true);
  await page.getByRole("tab", { name: "OpenClaw" }).click();
  await page.getByRole("button",{name:"Backup local"}).click();
  const dialog=page.getByRole("dialog",{name:"Backup local do OpenClaw"});
  await expect(dialog).toContainText("Nenhuma cópia encontrada");
  page.once("dialog",d=>d.accept());
  await dialog.getByText("Criar backup").click();
  await dialog.getByText("Verificar backup").click();
  await dialog.getByText("Inventário externo no momento da cópia (1)").click();
  await expect(dialog.getByText(/ariel-agent-skills/)).not.toBeVisible();
  await dialog.getByText("Repositórios técnicos (1)").click();
  await expect(dialog.getByText(/ariel-agent-skills/)).toBeVisible();
  await expect(dialog).toContainText("Alterações locais");
  page.once("dialog",d=>d.dismiss());
  await dialog.getByText("Restaurar backup").click();
  expect(await page.evaluate(()=>(window as any).actions.some((a:string)=>a.startsWith("backup-restore")))).toBe(false);
  page.once("dialog",d=>d.accept());
  await dialog.getByText("Restaurar backup").click();
  await expect(dialog).toContainText("Restauração concluída");
  await dialog.getByText("Fechar").click();
  await expect(dialog).not.toBeVisible();
});

async function gitHubPanel(page:Page, outcome:string){
  await page.addInitScript((event:string)=>{
    localStorage.setItem("devstation.welcome.2.15","seen");
    let active="",accounts:string[]=[];
    (window as any).__TAURI__={core:{invoke:async(cmd:string,args:any)=>{
      if(cmd==="inventory")return {time:1797233400,os:"linuxmint",release:"22.3",arch:"x86_64",desktop:"Cinnamon",target:"Planned",services:[],tools:[{id:"openclaw",presence:"Present",version:"2026.12.16",source:"npm-user"}]};
      if(cmd==="workspace")return {gateway:false,bridge:false,room:false,cli:true,adaptive:true,skills:true,account:false};
      if(cmd!=="github_account")return {};
      const {op,arg}=args;
      if(op==="login"){
        if(event==="locked")throw "github_keyring";
        return {event:"pending",code:"ABCD-1234"};
      }
      if(op==="browser")return {event:"opened"};
      if(op==="cancel")return {event:"cancelled"};
      if(op==="poll"){
        if(event==="waiting")return {event:"pending",code:"ABCD-1234"};
        if(event!=="success")return {event};
        active="first";accounts=["first","second"];
      }
      if(op==="switch")active=arg;
      if(op==="logout"){accounts=accounts.filter(n=>n!==arg);active=accounts[0]||"";}
      if(op==="repository")return arg==="org/repo"?
        {state:"found",repository:arg,read:true,write:false,private:true,archived:false}:
        {state:"forbidden",repository:arg};
      if(event==="revoked" && op==="status")return {state:"revoked",accounts:["first"]};
      return {accounts,login:active,state:active?"connected":"disconnected"};
    }}};
  },outcome);
  await open(page,true);
  await page.getByRole("tab", { name: "OpenClaw" }).click();
  await page.getByRole("button",{name:"Conectar com GitHub"}).click();
  const panel=page.getByRole("dialog",{name:"GitHub",exact:true});
  await expect(panel).toBeVisible();
  return panel;
}
test("GitHub via browser, repo permissions, account switch and local logout",async({page})=>{
  const panel=await gitHubPanel(page,"success");
  page.on("dialog",d=>d.accept());
  await panel.getByText("Conectar pelo navegador").click();
  await expect(panel).toContainText("ABCD-1234");
  await panel.getByText("Abrir GitHub no navegador").click();
  await expect(panel).toContainText("Conta verificada · @first");
  await expect(panel).not.toContainText("ABCD-1234");
  await expect(panel.getByText(/A conta já está conectada/)).toBeVisible();
  await expect(panel.locator("input")).toBeHidden();
  await panel.getByText(/Verificar acesso a um repositório/).click();
  await panel.locator("input").fill("org/repo");
  await panel.getByRole("button",{name:"Verificar acesso",exact:true}).click();
  await expect(panel).toContainText("Escrita · não");
  await panel.locator("input").fill("org/other");
  await panel.getByRole("button",{name:"Verificar acesso",exact:true}).click();
  await expect(panel).toContainText("Permissão insuficiente");
  await panel.locator("select").selectOption("second");
  await panel.getByText("Ativar conta").click();
  await expect(panel).toContainText("Conta verificada · @second");
  await panel.getByText("Desconectar",{exact:true}).click();
  await expect(panel).toContainText("Conta verificada · @first");
  await panel.getByRole("button",{name:"Fechar",exact:true}).click();
  await expect(page.getByRole("button",{name:"Backup local"})).toBeEnabled();
});
for (const [event,expected] of [["waiting","Conexão cancelada"],["expired","O código expirou"],["revoked","Credencial inválida"],["locked","Desbloqueie o cofre"],["denied","Autorização negada"]]){
  test("GitHub handles "+event,async({page})=>{
    const panel=await gitHubPanel(page,event);
    if(event!=="revoked"){
      page.once("dialog",d=>d.accept());
      await panel.getByText("Conectar pelo navegador").click();
      if(event==="waiting")await panel.getByText("Cancelar conexão").click();
    }
    await expect(panel).toContainText(expected);
    await expect(panel).not.toContainText("ABCD-1234");
  });
}

test("cloud backup discovers a destination and confirms an encrypted upload",async({page})=>{
  await page.addInitScript(()=>{
    localStorage.setItem("devstation.welcome.2.15","seen");
    (window as any).cloudOps=[];
    (window as any).__TAURI__={core:{invoke:async(cmd:string,args:any)=>{
      if(cmd==="inventory")return {time:1797233400,os:"linuxmint",release:"22.3",arch:"x86_64",desktop:"Cinnamon",target:"Planned",services:[],tools:[{id:"openclaw",presence:"Present",version:"2026.12.16",source:"npm-user"}]};
      if(cmd==="workspace")return args.action==="backups"?{rows:[{id:"a".repeat(32),created:"2026-12-26",version:"1.2.3"}],invalid:0}:{gateway:false,bridge:false,room:false,cli:true,adaptive:true,skills:true,account:false};
      if(cmd==="cloud_backup"){
        if(args.op==="status")return {gh:true,gpg:true,vault:true,login:"person",openclaw:true,schedule:{}};
        if(args.op==="discover"&&args.repository==="person/devstation-backups")throw "cloud_missing";
        (window as any).cloudOps.push(args.op);
        if(args.op==="create"&&args.repository==="devstation-backups"&&args.options.login==="person")return {repository:"person/devstation-backups",id:50};
        if(args.op==="discover")return {repository:"person/backup",id:42};
        if(args.op==="upload")return {tag:"devstation-backup-"+"b".repeat(32)};
        if(args.op==="list" && (window as any).failList)throw "cloud_access";
        if(args.op==="list")return {rows:!(window as any).cloudOps.includes("upload")?[]:[{tag:"devstation-backup-"+"b".repeat(32),created:"2026-12-26"}]};
        if(args.op==="download")return {id:"a".repeat(32)};
        if(args.op==="schedule")return {repository:args.repository,...args.options};
        if(args.op==="off")return {};
      }
      return {};
    }}};
  });
  await open(page,true);
  await page.getByRole("tab", { name: "OpenClaw" }).click();
  await page.getByRole("button",{name:"Backup em nuvem"}).click();
  const panel=page.getByRole("dialog",{name:"Backup em nuvem"});
  await panel.getByLabel("Repositório existente (dono/nome) ou nome para criar").fill("person/backup");
  await panel.getByRole("button",{name:"Localizar destino"}).click();
  await expect(panel).toContainText("Destino verificado: person/backup");
  await expect(panel).toContainText("Nenhuma cópia encontrada");
  const tab=(name:string)=>panel.getByRole("tab",{name,exact:true});
  await tab("Destino").press("ArrowRight");
  await expect(tab("Enviar")).toBeFocused();
  await panel.getByText("Gerar chave de recuperação").click();
  const key=panel.getByLabel("Senha de recuperação",{exact:true});
  await expect(key).toHaveValue(/^([a-f0-9]{4}-){7}[a-f0-9]{4}$/);
  await tab("Agenda").click();
  await expect(key).toHaveValue("");
  await tab("Enviar").click();
  await panel.getByLabel("Senha de recuperação",{exact:true}).fill("short");
  await panel.getByLabel("Confirme a senha para enviar").fill("short");
  await panel.getByRole("button",{name:"Enviar cópia criptografada"}).click();
  await expect(panel).toContainText("pelo menos 12 caracteres");
  expect(await page.evaluate(()=>(window as any).cloudOps)).toEqual(["discover","list"]);
  await panel.getByLabel("Senha de recuperação",{exact:true}).fill("example-password");
  await panel.getByLabel("Confirme a senha para enviar").fill("example-password");
  page.once("dialog",d=>d.dismiss());
  await panel.getByRole("button",{name:"Enviar cópia criptografada"}).click();
  expect(await page.evaluate(()=>(window as any).cloudOps)).toEqual(["discover","list"]);
  page.once("dialog",d=>d.accept());
  await panel.getByRole("button",{name:"Enviar cópia criptografada"}).click();
  await expect(panel).toContainText("Cópia enviada e conferida na nuvem");
  await expect(panel.getByLabel("Senha de recuperação",{exact:true})).toHaveValue("");
  await expect(panel).toContainText("Cópias encontradas · 1");
  await expect(panel.locator(".cloud-receipt")).toContainText("devstation-backup-"+"b".repeat(32));
  await tab("Recuperar").click();
  await panel.getByRole("button",{name:"Listar cópias na nuvem"}).click();
  await panel.getByLabel("Senha de recuperação",{exact:true}).fill("example-password");
  page.once("dialog",d=>d.accept());
  await panel.getByRole("button",{name:"Baixar para backup local"}).click();
  await expect(panel).toContainText("Cópia importada");
  expect(await page.evaluate(()=>(window as any).cloudOps)).toEqual(["discover","list","upload","list","list","download"]);
  await tab("Agenda").click();
  await panel.getByLabel("Frequência").selectOption("7");
  await panel.getByLabel("Cópias automáticas na nuvem").selectOption("3");
  await panel.getByLabel("Senha de recuperação",{exact:true}).fill("example-password");
  await panel.getByLabel("Confirme a senha para enviar").fill("example-password");
  page.once("dialog",d=>d.accept());
  await panel.getByText("Ativar agenda").click();
  await expect(panel).toContainText("Semanal · Manter 3");
  page.once("dialog",d=>d.accept());
  await panel.getByText("Desativar agenda").click();
  await expect(panel).toContainText("Agenda desativada");
  await tab("Recuperar").click();
  await panel.getByLabel("Senha de recuperação",{exact:true}).fill("example-password");
  page.once("dialog",async first=>{
    page.once("dialog",second=>second.dismiss());
    await first.accept();
  });
  await panel.getByText("Baixar e restaurar").click();
  await expect(panel).toContainText("Cópia importada");
  expect(await page.evaluate(()=>(window as any).cloudOps)).not.toContain("restore");
  await panel.getByLabel("Senha de recuperação",{exact:true}).fill("example-password");
  await page.keyboard.press("Escape");
  await page.getByRole("button",{name:"Backup em nuvem"}).click();
  await expect(panel.getByLabel("Repositório existente (dono/nome) ou nome para criar")).toHaveValue("person/devstation-backups");
  page.once("dialog",d=>d.accept());
  await panel.getByRole("button",{name:"Criar repositório privado"}).click();
  await expect(panel).toContainText("Destino verificado: person/devstation-backups");
  await page.evaluate(()=>{(window as any).failList=true});
  await panel.getByRole("button",{name:"Listar cópias na nuvem"}).click();
  await expect(panel).toContainText("Lista de cópias não confirmada");
  await expect(panel).not.toContainText("Nenhuma cópia encontrada");
});

test("provider status and official login require explicit action",async({page})=>{
  await page.setViewportSize({width:1024,height:600});
  await page.addInitScript(()=>{
    localStorage.setItem("devstation.welcome.2.15","seen");
    (window as any).providerOps=[];
    (window as any).__TAURI__={core:{invoke:async(cmd:string,args:any)=>{
      if(cmd==="inventory")return {time:1797233400,os:"linuxmint",release:"22.3",arch:"x86_64",desktop:"Cinnamon",target:"Planned",services:[],tools:[{id:"openclaw",presence:"Present",version:"2026.12.16",source:"npm-user"}]};
      if(cmd==="workspace"){
        (window as any).providerOps.push(args.action);
        if(args.action==="providers")return {checked:new Date().toISOString(),gatewayReady:true,catalogReady:true,
          providers:[
            {provider:"openai",status:"expired",configured:true,accounts:[{kind:"oauth",billing:"unknown",status:"expired"}],methods:["oauth"]},
            {provider:"anthropic",status:"configured",configured:true,accounts:[{kind:"api_key",billing:"api",status:"static"}],methods:["api-key"]},
            {provider:"moonshot",status:"missing",configured:false,accounts:[],methods:[]}],
          models:[{key:"openai/test",available:true},{key:"anthropic/example",available:true}]};
        if(args.action==="provider-probe:anthropic")return {checked:new Date().toISOString(),results:[{model:"anthropic/example",status:"ok"}]};
        return {gateway:true,bridge:true,room:true,cli:true,adaptive:true,skills:true,account:true};
      }
      return {};
    }}};
  });
  await open(page,true);
  await page.getByRole("tab", { name: "OpenClaw" }).click();
  await page.getByRole("button",{name:"Provedores e modelos"}).click();
  const panel=page.getByRole("dialog",{name:"Provedores e modelos"});
  await expect(panel.locator("strong").filter({hasText:"OpenAI · Expirada"})).toBeVisible();
  const accounts = panel.getByRole("tab",{name:"Contas"});
  const models = panel.getByRole("tab",{name:"Modelos"});
  const testTab = panel.getByRole("tab",{name:"Teste de inferência"});
  await expect(accounts).toHaveAttribute("aria-selected","true");
  await accounts.press("ArrowRight");
  await expect(models).toBeFocused();
  await expect(panel.getByRole("button",{name:/Fechar janela/})).toBeInViewport({ratio:1});
  await expect(panel.getByRole("button",{name:"Fechar",exact:true})).toBeInViewport({ratio:1});
  await expect(panel.getByText(/openai\/test/)).toBeVisible();
  await panel.getByRole("searchbox").fill("test");
  await models.press("Home");
  await expect(panel.getByText("Reautenticar no navegador")).toBeVisible();
  await panel.getByRole("combobox").selectOption("moonshot");
  await expect(panel).toContainText("Nenhum login gráfico");
  await testTab.click();
  await expect(panel.getByText(/Conecte uma conta na aba/)).toBeVisible();
  await expect(panel.getByText(/Testar inferência/)).toHaveCount(0);
  await panel.getByRole("combobox").selectOption("anthropic");
  await models.click();
  await expect(panel.getByRole("searchbox")).toHaveValue("");
  await expect(panel.getByText("anthropic/example",{exact:false})).toBeVisible();
  await accounts.click();
  await expect(panel).toContainText("cobrança por uso possível");
  const connect=panel.getByText("Gerenciar contas no navegador");
  const probe=panel.getByRole("button",{name:/Testar inferência/});
  page.once("dialog",d=>d.dismiss());
  await connect.click();
  await testTab.click();
  page.once("dialog",d=>d.dismiss());
  await probe.click();
  expect(await page.evaluate(()=>(window as any).providerOps)).toEqual(["status","providers"]);
  page.once("dialog",d=>d.accept());
  await probe.click();
  await expect(panel).toContainText("Inferência comprovada neste teste");
  await accounts.click();
  page.once("dialog",d=>d.accept());
  await connect.click();
  await expect(panel).toContainText("No navegador, confirme o agente main");
  expect(await page.evaluate(()=>(window as any).providerOps)).toContain("provider-login:anthropic");
  await page.evaluate(()=>window.dispatchEvent(new Event("focus")));
  await expect.poll(()=>page.evaluate(()=>(window as any).providerOps.at(-1))).toBe("providers");
  await expect(panel.getByText(/Inferência comprovada/)).toHaveCount(0);
});

test("role profiles preserve explicit activation and credential-free export",async({page})=>{
  await page.addInitScript(()=>{
    localStorage.setItem("devstation.welcome.2.15","seen");
    const routes=Object.fromEntries(["chat","planner","worker1","worker2","worker3","specialist","direct","reviewer"].map(k=>[k,{model:"local/test",thinking:"low"}]));
    const profiles:any={equilibrio:{version:1,name:"Equilíbrio",purpose:"general",routes}};
    let active="equilibrio";
    (window as any).__TAURI__={core:{invoke:async(cmd:string,args:any)=>{
      if(cmd==="inventory")return {time:1797233400,os:"linuxmint",release:"22.3",arch:"x86_64",desktop:"Cinnamon",target:"Planned",services:[],tools:[{id:"openclaw",presence:"Present",version:"2026.12.16",source:"npm-user"}]};
      if(cmd==="workspace")return {gateway:true,bridge:true,room:true,cli:true,adaptive:true,skills:true,account:true};
      if(cmd==="role_profiles"){
        if(args.op==="save")profiles.second=args.data.profile;
        if(args.op==="activate"&&args.data.authorized===true)active=args.data.id;
        const suggested={...profiles.equilibrio,name:"Equilíbrio 2.14",routes:{...routes,planner:{model:"local/test",thinking:"medium"}}};
        return {profiles,active,suggested,selected:args.op==="save"?"second":active,models:{"local/test":["low","medium"],"other/code":["high"]}};
      }
      return {};
    }}};
  });
  await open(page,true);
  await page.getByRole("tab", { name: "OpenClaw" }).click();
  await page.getByRole("button",{name:"Perfis de execução"}).click();
  const panel=page.getByRole("dialog",{name:"Perfis de execução"});
  const button=(name:string)=>panel.getByRole("button",{name,exact:true});
  await button("Editar").click();
  await expect(panel.getByLabel("Nome do perfil")).toHaveValue("Equilíbrio (2)");
  await panel.getByLabel("Executor 3 · Modelo").selectOption("other/code");
  await button("Cancelar").click();
  await button("Configurar Equilíbrio 2.14").click();
  await expect(panel.getByLabel("Planejamento · Nível")).toHaveValue("medium");
  await expect(panel.getByLabel("Executor 3 · Nível")).toHaveValue("low");
  await button("Cancelar").click();
  await button("Duplicar").click();
  await panel.getByLabel("Nome do perfil").fill("Estudos");
  await panel.getByLabel("Executor 2 · Modelo").selectOption("other/code");
  await expect(panel.getByLabel("Executor 2 · Nível")).toHaveValue("high");
  await expect(panel.getByLabel("Executor 1 · Nível")).toHaveValue("low");
  await button("Salvar perfil").click();
  await expect(button("Ativar perfil")).toBeDisabled();
  await panel.getByRole("checkbox").check();
  await button("Ativar perfil").click();
  await expect(panel.getByText("Ativo · Estudos")).toBeVisible();
  await button("Editar").click();
  await expect(panel.getByLabel("Nome do perfil")).toHaveValue("Estudos (2)");
  await expect(panel.getByLabel("Executor 2 · Modelo")).toHaveValue("other/code");
  await button("Cancelar").click();
  await expect(button("Excluir")).toHaveCount(0);
  await button("Exportar").click();
  const portable=JSON.parse(await panel.locator("textarea").inputValue());
  expect(Object.keys(portable).sort()).toEqual(["name","purpose","routes","version"]);
  expect(portable.routes.worker2.model).toBe("other/code");
  await button("Voltar").click();
  await button("Importar").click();
  await panel.locator("textarea").fill("invalid json");
  await button("Validar e importar").click();
  await expect(panel.getByRole("status")).toContainText("Revise o nome");
});

test("overview tabs support keyboard, preserve inventory state and isolate panels", async ({
  page,
}) => {
  await open(page, true);
  const tabs = page.getByRole("tab");
  await expect(tabs).toHaveText([
    "Resumo",
    "OpenClaw",
    "Inventário",
    "Diagnóstico",
  ]);
  await tabs.first().focus();
  for (const [key, index] of [
    ["ArrowLeft", 3],
    ["Home", 0],
    ["ArrowRight", 1],
    ["End", 3],
    ["ArrowLeft", 2],
  ] as const) {
    await page.keyboard.press(key);
    await expect(tabs.nth(index)).toBeFocused();
    await expect(tabs.nth(index)).toHaveAttribute("aria-selected", "true");
    await expect(page.getByRole("tabpanel")).toHaveCount(1);
    await expect(page.getByRole("tabpanel")).toHaveAttribute(
      "aria-labelledby",
      (await tabs.nth(index).getAttribute("id"))!,
    );
  }
  const filter = page.getByLabel("Filtrar por situação");
  await filter.selectOption("2");
  await tabs.first().click();
  await expect(page.locator(".ov-list")).toBeHidden();
  await tabs.nth(2).click();
  await expect(filter).toHaveValue("2");
  await expect(page.locator(".ov-row.state2")).toHaveCount(2);
  await page.locator(".language").click();
  await expect(tabs).toHaveText([
    "Summary",
    "OpenClaw",
    "Inventory",
    "Diagnostics",
  ]);
  await expect(tabs.nth(2)).toHaveAttribute("aria-selected", "true");
});

test("inventory scrolls inside the panel and keeps actions reachable across six styles", async ({
  page,
}) => {
  await page.addInitScript(() => {
    localStorage.setItem("devstation.welcome.2.15", "seen");
    (window as any).__TAURI__ = {
      core: {
        invoke: async (cmd: string) =>
          cmd === "inventory"
            ? {
                time: 1797233400,
                os: "linuxmint",
                release: "22.3",
                arch: "x86_64",
                desktop: "Cinnamon",
                target: "Planned",
                services: [],
                tools: Array.from({ length: 40 }, (_, i) => ({
                  id: "app-" + i,
                  presence: "Present",
                  source: "dpkg",
                  version: "1.0.0",
                  freshness: "Same",
                })),
              }
            : {},
      },
    };
  });
  await open(page, true);
  for (let style = 1; style <= 6; style++) {
    await page.evaluate(
      (s) => localStorage.setItem("devstation.style", String(s)),
      style,
    );
    await page.reload();
    await page.getByRole("tab", { name: "Inventário" }).click();
    const list = page.locator(".ov-list");
    await expect(list.locator(".ov-row")).toHaveCount(40);
    await page.getByLabel("Selecionar lista").check();
    for (const [width, height] of [
      [1280, 800],
      [1024, 600],
    ]) {
      await page.setViewportSize({ width, height });
      await list.evaluate((el) => {
        el.scrollTop = el.scrollHeight;
      });
      await expect(page.locator(".ov-row").last()).toBeInViewport();
      await expect(page.locator(".ov-actions")).toBeInViewport({ ratio: 1 });
      await expect(page.getByRole("tablist")).toBeInViewport({ ratio: 1 });
      expect(
        await page.evaluate(
          () =>
            document.documentElement.scrollWidth <= innerWidth &&
            document.documentElement.scrollHeight <= innerHeight + 1,
        ),
        "style " + style + " at " + width,
      ).toBe(true);
    }
    await page.getByRole("tab", { name: "Diagnóstico" }).click();
    await expect(page.locator(".ov-actions")).toBeHidden();
    await page.getByRole("tab", { name: "Inventário" }).click();
    await expect(page.getByLabel("Selecionar lista")).toBeChecked();
  }
});

test("workspace windows keep controls visible and block X and Escape while busy", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1024, height: 600 });
  await page.addInitScript(() => {
    localStorage.setItem("devstation.welcome.2.15", "seen");
    localStorage.setItem("devstation.style", "6");
    (window as any).__TAURI__ = {
      core: {
        invoke: async (cmd: string, args: any) => {
          if (cmd === "inventory")
            return {
              time: 1797233400,
              services: [],
              tools: [
                { id: "openclaw", presence: "Present", source: "npm-user" },
              ],
            };
          if (cmd === "workspace" && args.action === "backups")
            return { rows: [], invalid: 0 };
          if (cmd === "workspace" && args.action === "status")
            return { gateway: true, account: true };
          if (cmd === "cloud_backup" && args.op === "status")
            return new Promise((resolve) => {
              (window as any).finishStatus = () =>
                resolve({
                  gh: true,
                  gpg: true,
                  vault: true,
                  login: "person",
                  openclaw: true,
                  schedule: {},
                });
            });
          if (cmd === "cloud_backup" && args.op === "discover")
            return { id: 1, repository: "person/devstation-backups" };
          return {};
        },
      },
    };
  });
  await open(page, true);
  await page.getByRole("tab", { name: "OpenClaw" }).click();
  for (const name of [
    "Backup em nuvem",
    "Backup local",
    "Conectar com GitHub",
    "Provedores e modelos",
    "Perfis de execução",
  ]) {
    const trigger = page.getByRole("button", { name, exact: true });
    await trigger.click();
    const dialog = page.getByRole("dialog");
    const close = dialog.getByRole("button", { name: /^Fechar janela/ });
    if (name === "Backup em nuvem") {
      await expect(close).toBeDisabled();
      await page.keyboard.press("Escape");
      await expect(dialog).toBeVisible();
      await page.evaluate(() => (window as any).finishStatus());
      await dialog.getByRole("tab", { name: "Agenda" }).click();
      await dialog.locator(".ds-window-scroll").evaluate((el) => {
        el.scrollTop = el.scrollHeight;
      });
      expect(
        await dialog
          .locator(".ds-window-scroll")
          .evaluate((el) => el.scrollTop),
      ).toBeGreaterThan(0);
    }
    await expect(close).toBeEnabled();
    await expect(close).toBeInViewport({ ratio: 1 });
    await expect(dialog.getByText("Fechar", { exact: true })).toBeInViewport({
      ratio: 1,
    });
    if (name === "Backup local") await page.keyboard.press("Escape");
    else await close.click();
    await expect(dialog).toHaveCount(0);
  }
});

test("catalog favorites survive reload without selecting tools", async ({
  page,
}) => {
  await page.addInitScript(() => {
    if (!localStorage.getItem("devstation.favorites"))
      localStorage.setItem("devstation.favorites", "invalid");
  });
  await open(page);
  const tools = page.locator("aside").getByText("Ferramentas");
  await tools.click();
  const star = page.getByRole("button", {
    name: "Favorita · VS Code",
    exact: true,
  });
  await expect(star).toHaveAttribute("aria-pressed", "false");
  await star.click();
  await expect(page.getByLabel("VS Code", { exact: true })).not.toBeChecked();
  await expect(page.locator(".catalog-bar .primary")).toBeDisabled();
  await page.reload();
  await tools.click();
  await page.locator(".catalog-quick").getByText("Favoritas").click();
  await expect(page.locator(".card strong")).toHaveText(["VS Code"]);
  await expect(star).toHaveAttribute("aria-pressed", "true");
  await star.click();
  await expect(page.locator(".no-tools")).toContainText("Use a estrela");
  await page.getByText("Limpar filtros").click();
  await expect(page.locator(".card")).toHaveCount(145);
});
test("catalog categories and search preserve selections saved as a profile", async ({
  page,
}) => {
  await open(page);
  await page.locator("aside").getByText("Ferramentas").click();
  const section = page
    .locator(".catalog-sections summary")
    .filter({ hasText: "Back-end" });
  await section.click();
  await page
    .locator(".catalog-sections details[open] button")
    .filter({ hasText: "PHP" })
    .click();
  const input = page.getByLabel("Filtrar ferramentas");
  await input.fill("php LaRÁveL");
  await expect(page.locator(".card strong")).toHaveText(["Laravel"]);
  await page.getByLabel("Laravel", { exact: true }).check();
  await section.click();
  await page.getByText("Limpar filtros").click();
  await input.fill("vS códe");
  await page.getByLabel("VS Code", { exact: true }).check();
  await page.locator(".catalog-quick").getByText("Selecionadas").click();
  await expect(page.locator(".card strong")).toHaveText(["VS Code"]);
  await input.clear();
  const names = ["Composer", "Laravel", "PHP", "VS Code"];
  await expect(page.locator(".card strong")).toHaveText(names);
  await expect(page.locator(".catalog-total")).toContainText(
    "2 diretas · 2 dependências",
  );
  await page.getByText("Salvar como perfil").click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.locator(".choices label")).toHaveCount(4);
  await dialog.getByLabel("Nome", { exact: true }).fill("Minha aplicação PHP");
  await dialog.getByLabel("Descrição").fill("Laravel com editor");
  await dialog.getByRole("button", { name: "Salvar", exact: true }).click();
  await page.reload();
  await page.locator(".overview .primary").click();
  await page
    .locator(".profile")
    .filter({ hasText: "Minha aplicação PHP" })
    .click();
  await expect(page.locator(".chips span")).toHaveCount(4);
  for (const name of names)
    await expect(
      page.locator(".chips").getByLabel(name, { exact: true }),
    ).toBeChecked();
});
test("catalog filters separate missing, installed, outdated and unknown tools", async ({
  page,
}) => {
  await page.addInitScript(() => {
    localStorage.setItem("devstation.welcome.2.15", "seen");
    (window as any).__TAURI__ = {
      core: {
        invoke: async (cmd: string) =>
          cmd === "inventory"
            ? {
                time: 1797233400,
                services: [],
                tools: [
                  {
                    id: "git",
                    presence: "Present",
                    source: "dpkg",
                    version: "1.0",
                    candidate: "1.1",
                    freshness: "Outdated",
                  },
                  { id: "code", presence: "AbsentInScope", source: "dpkg" },
                  { id: "node", presence: "Unknown", source: "dpkg" },
                  {
                    id: "npm",
                    presence: "Present",
                    version: "1.2",
                    source: "npm-user",
                  },
                ],
              }
            : {},
      },
    };
  });
  await open(page, true);
  await page.locator("aside").getByText("Ferramentas").click();
  const filters = page.locator(".catalog-quick");
  for (const [label, names] of [
    ["Instaladas", ["Git", "npm"]],
    ["Atualizações", ["Git"]],
    ["Não instaladas", ["VS Code"]],
  ] as const) {
    await filters
      .getByRole("button", { name: new RegExp("^" + label) })
      .click();
    await expect(page.locator(".card strong")).toHaveText([...names]);
  }
});
test("catalog keeps actions and search visible while scrolling in six styles", async ({
  page,
}) => {
  await open(page, true);
  for (const width of [1280, 1024]) {
    await page.setViewportSize({ width, height: width === 1280 ? 800 : 600 });
    for (let style = 1; style <= 6; style++) {
      await page.evaluate(
        (s) => localStorage.setItem("devstation.style", String(s)),
        style,
      );
      await page.reload();
      await page.locator("aside").getByText("Ferramentas").click();
      await page.evaluate(() => document.fonts.ready);
      await page
        .locator(".tool-grid")
        .evaluate((el) => (el.scrollTop = el.scrollHeight));
      await expect(page.locator(".card").last()).toBeInViewport();
      await expect(page.locator(".catalog-controls")).toBeInViewport({
        ratio: 1,
      });
      await expect(page.locator(".catalog-bar .primary")).toBeInViewport({
        ratio: 1,
      });
      expect(
        await page.evaluate(
          () => document.documentElement.scrollWidth - innerWidth,
        ),
        width + "/" + style,
      ).toBeLessThanOrEqual(0);
    }
  }
});

test("cloud recovery sends no password from the UI for a scheduled copy", async ({ page }) => {
  await page.setViewportSize({ width: 1024, height: 600 });
  await page.addInitScript(() => {
    localStorage.setItem("devstation.welcome.2.15", "seen");
    const repository = "person/scheduled";
    (window as any).__TAURI__ = { core: { invoke: async (cmd: string, args: any) => {
      if (cmd === "inventory") return { time: 1797233400, os: "linuxmint", release: "22.3", arch: "x86_64", desktop: "Cinnamon", target: "Planned", services: [], tools: [
        { id: "openclaw", presence: "Present", version: "2026.12.16", source: "npm-user" },
      ] };
      if (cmd === "workspace") return args.action === "backups" ? { rows: [] } : { gateway: false, bridge: false, room: false, cli: true, adaptive: true, skills: true, account: false };
      if (cmd !== "cloud_backup") return {};
      if (args.op === "status") return { gh: true, gpg: true, vault: true, login: "person", openclaw: true, schedule: { repository, days: 1 } };
      if (args.op === "discover") return { repository, id: 42 };
      if (args.op === "list") return { rows: [
        { tag: "devstation-backup-" + "a".repeat(32), created: "2026-12-26", vault: true },
        { tag: "devstation-backup-" + "b".repeat(32), created: "2026-12-25", vault: false },
      ] };
      if (args.op === "download") {
        (window as any).usedVault = args.options.useVault && args.password === "";
        return { id: "a".repeat(32) };
      }
      return {};
    } } };
  });
  await open(page, true);
  await page.getByRole("tab", { name: "OpenClaw" }).click();
  await page.getByRole("button", { name: "Backup em nuvem" }).click();
  const panel = page.getByRole("dialog", { name: "Backup em nuvem" });
  await panel.getByRole("tab", { name: "Recuperar" }).click();
  const vault = panel.getByRole("checkbox", { name: /Usar o cofre/ });
  await vault.check();
  await expect(panel.locator("input[type=password]")).toHaveCount(0);
  const copies = panel.getByLabel("Cópia na nuvem para baixar");
  await copies.selectOption({ index: 1 });
  await expect(vault).toHaveCount(0);
  await copies.selectOption({ index: 0 });
  await expect(vault).not.toBeChecked();
  await vault.check();
  page.once("dialog", d => d.accept());
  await panel.getByRole("button", { name: "Baixar para backup local" }).click();
  await expect(panel).toContainText("Cópia importada");
  expect(await page.evaluate(() => (window as any).usedVault)).toBe(true);
  await expect(panel.getByRole("button", { name: /Fechar janela/ })).toBeInViewport();
});

test("recovery preserves local access offline and defers external downloads", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1024, height: 600 });
  await page.addInitScript(() => {
    localStorage.setItem("devstation.welcome.2.15", "seen");
    const actions: string[] = [];
    (window as any).recoveryOps = actions;
    const projects = ["alpha", "beta", "occupied", "Adaptive-Control-Room"].map(
      (folder, index) => ({
        folder,
        index,
        github: "owner/" + folder,
        commit: "a".repeat(40),
        branch: "main",
        partial: index === 1,
        occupied: index === 2,
      }),
    );
    (window as any).__TAURI__ = {
      core: {
        invoke: async (cmd: string, args: any) => {
          if (cmd === "inventory")
            return {
              time: 1797233400,
              os: "linuxmint",
              release: "22.3",
              arch: "x86_64",
              desktop: "Cinnamon",
              target: "Planned",
              services: [],
              tools: [
                {
                  id: "openclaw",
                  presence: "Present",
                  version: "2026.12.16",
                  source: "npm-user",
                },
              ],
            };
          if (cmd === "workspace") {
            if (args.action === "backups")
              return {
                rows: ["a", "b"].map((id) => ({
                  id: id.repeat(32),
                  version: "2026.12.16",
                  created: "2026-12-26",
                })),
              };
            if (args.action === "history") return { main: 4, linked: 2 };
            return {
              gateway: true,
              bridge: true,
              room: true,
              cli: true,
              adaptive: true,
              skills: true,
              account: false,
            };
          }
          if (cmd !== "cloud_backup") return {};
          actions.push(args.op);
          if (args.op === "status")
            return { gh: true, login: "user", gpg: true, openclaw: true };
          if (args.op === "discover") throw "cloud_access";
          if (args.op === "restore") return { safety: "c".repeat(32) };
          if (args.op === "projects")
            return {
              projects,
              unavailable: ["manual"],
              technicalNames: ["adaptive-control-room"],
            };
          if (args.op === "project") {
            if (args.options.expected.folder !== "beta") throw "cloud_project";
            return { project: "owner/beta" };
          }
          throw "selection";
        },
      },
    };
  });
  await open(page, true);
  await page.getByRole("tab", { name: "OpenClaw" }).click();
  const trigger = page.getByRole("button", {
    name: "Recuperar ambiente",
    exact: true,
  });
  await trigger.click();
  const panel = page.getByRole("dialog", { name: "Recuperar ambiente" });
  await expect(panel).toContainText("Sem permissão");
  const select = panel.getByLabel("Cópia local para enviar ou recuperar");
  await select.selectOption({ index: 1 });
  const restore = panel.getByRole("button", {
    name: "Restaurar no usuário atual",
  });
  page.once("dialog", (d) => d.dismiss());
  await restore.click();
  const ops = () => page.evaluate(() => (window as any).recoveryOps);
  expect(await ops()).toEqual(["status", "discover"]);
  page.once("dialog", (d) => d.accept());
  await restore.click();
  await expect(panel).toContainText("Cópia preventiva · cccccccc");
  await expect(panel).toContainText("Sessões do Orquestrador · 4");
  await expect(panel).toContainText("manual · Sem repositório");
  await expect(panel.getByLabel(/owner\/occupied/)).toBeDisabled();
  expect(await ops()).toEqual(["status", "discover", "restore", "projects"]);
  await expect(
    panel.getByRole("button", { name: /Restaurar todos os disponíveis/ }),
  ).toContainText("(2)");
  await panel.getByText("Repositórios técnicos", { exact: false }).click();
  await expect(
    panel.getByRole("button", { name: "Baixar owner/Adaptive-Control-Room" }),
  ).toBeVisible();
  await panel.getByLabel(/owner\/alpha/).check();
  await panel.getByLabel(/owner\/beta/).check();
  page.once("dialog", (d) => d.accept());
  await panel.getByRole("button", { name: /Restaurar selecionados/ }).click();
  await expect(panel).toContainText("Projetos baixados · 1 / 2");
  await expect(panel).toContainText("~/Projetos/beta · Baixado");
  await expect(panel).toContainText("~/Projetos/alpha · Destino ocupado");
  await panel.getByRole("button", { name: "Fechar", exact: true }).click();
  await trigger.click();
  await expect(select).toHaveValue("b".repeat(32));
});

test("installation offers recovery before login without restoring automatically", async ({
  page,
}) => {
  await page.addInitScript(
    (snapshot) => {
      (window as any).__TAURI__ = {
        core: {
          Channel: class {
            onmessage = () => {};
          },
          invoke: async (cmd: string, args: any) => {
            if (cmd === "inventory") return snapshot;
            if (cmd === "workspace" && args.action === "backups")
              return {
                rows: [
                  { id: "a".repeat(32), version: "1", created: "2026-12-26" },
                ],
              };
            if (cmd === "cloud_backup" && args.op === "status") return {};
            if (cmd === "batch") {
              const row = { id: "bridge", route: "OpenClaw", state: "pending" };
              if (!args.revision)
                return {
                  revision: "test",
                  packages: [],
                  changes: [],
                  rows: [row],
                };
              return { rows: [{ ...row, state: "done", needsLogin: true }] };
            }
            return {};
          },
        },
      };
    },
    JSON.parse(readFileSync("src/sample.json", "utf8")),
  );
  await previewRun(page, "Adaptive Bridge");
  const panel = page.locator(".batch");
  await expect(panel).toContainText("Cópias locais encontradas · 1");
  await panel.getByRole("button", { name: "Recuperar ambiente" }).click();
  const dialog = page.getByRole("dialog", { name: "Recuperar ambiente" });
  await expect(dialog.getByRole("tab", { name: "Recuperar" })).toHaveAttribute(
    "aria-selected",
    "true",
  );
  await expect(
    dialog.getByRole("button", { name: "Restaurar no usuário atual" }),
  ).toBeEnabled();
});

test("project catalog keeps new and resumed sessions separate", async ({
  page,
}) => {
  await page.addInitScript(() => {
    const actions: string[] = ((window as any).projectActions = []);
    (window as any).__TAURI__ = {
      core: {
        invoke: async (cmd: string, args: any) => {
          if (cmd === "inventory")
            return {
              time: 1797233400,
              os: "linuxmint",
              release: "22.3",
              arch: "x86_64",
              desktop: "Cinnamon",
              target: "Planned",
              services: [],
              tools: [
                {
                  id: "openclaw",
                  presence: "Present",
                  version: "2026.12.16",
                  source: "npm-user",
                },
              ],
            };
          if (cmd !== "workspace") return {};
          if (!args.action.startsWith("project"))
            return {
              gateway: true,
              bridge: true,
              room: true,
              cli: true,
              adaptive: true,
              skills: true,
              account: true,
            };
          actions.push(args.action);
          if (args.action === "projects")
            return {
              names: ["A"],
              agents: [{ role: "main", folder: "workspace", present: true }],
            };
          if (args.action === "project-create:B") return { names: ["A", "B"] };
          if (args.action === "project-resume:B") return { missing: true };
          return { opened: true };
        },
      },
    };
  });
  await open(page, true);
  await page.getByRole("tab", { name: "OpenClaw" }).click();
  await page.getByRole("button", { name: "Projetos", exact: true }).click();
  const dialog = page.getByRole("dialog", { name: "Projetos" });
  await dialog.getByText(/Pastas técnicas dos agentes/).click();
  await expect(dialog).toContainText("~/.openclaw/workspace");
  await expect(dialog.locator("option")).toHaveCount(1);
  await dialog.getByRole("textbox").fill("B");
  await dialog.getByText("Criar pasta").click();
  await expect(dialog.getByRole("combobox")).toHaveValue("B");
  await dialog.getByText("Retomar última sessão", { exact: true }).click();
  await expect(dialog).toContainText("Nenhuma sessão compatível");
  await dialog.getByText("Nova sessão", { exact: true }).click();
  await expect(dialog).toContainText("Abertura solicitada");
  expect(await page.evaluate(() => (window as any).projectActions)).toEqual([
    "projects",
    "project-create:B",
    "project-resume:B",
    "project-new:B",
  ]);
});

test("remote execution requires consent, uses a pinned revision and polls by ID", async ({
  page,
}) => {
  await page.addInitScript(() => {
    const calls: any[] = ((window as any).cloudCalls = []);
    (window as any).__TAURI__ = {
      core: {
        invoke: async (cmd: string, args: any) => {
          if (cmd === "inventory")
            return {
              time: 1797233400,
              os: "linuxmint",
              release: "22.3",
              arch: "x86_64",
              desktop: "Cinnamon",
              target: "Planned",
              services: [],
              tools: [
                {
                  id: "openclaw",
                  presence: "Present",
                  version: "2026.12.16",
                  source: "npm-user",
                },
              ],
            };
          if (cmd !== "workspace") return {};
          if (!args.action.startsWith("remote:"))
            return { cli: true, gateway: false };
          const req = JSON.parse(args.action.slice(7));
          if (req.vps === "read") return { mode: "alias", target: "initial" };
          if (req.vps === "test")
            return {
              checks: {
                tools: true,
                service: true,
                linger: true,
                gateway: true,
                repositories: true,
              },
            };
          if (req.vps === "activate")
            return { mode: "vps", config: req.config, target: "changed" };
          if (req.vps === "off") return { mode: "off", target: "disabled" };
          if (req.target !== "initial") throw Error("unexpected destination");
          delete req.target;
          calls.push(req);
          if (req.check) return { state: "chatgpt" };
          return { job: "a".repeat(32), state: req.job ? "BLOCKED" : "queued" };
        },
      },
    };
  });
  await open(page, true);
  await page.getByRole("tab", { name: "OpenClaw" }).click();
  await page.getByRole("button", { name: "Execução remota" }).click();
  const dialog = page.getByRole("dialog", { name: "Execução remota" });
  await dialog.getByLabel("GitHub").fill("owner/demo");
  await dialog.getByLabel("Objetivo").fill("Testar");
  const submit = dialog.getByText("Enviar ao Adaptive");
  await expect(submit).toBeDisabled();
  await dialog.getByLabel(/Commit de partida/).fill("b".repeat(40));
  page.once("dialog", (d) => d.dismiss());
  await submit.click();
  expect(await page.evaluate(() => (window as any).cloudCalls)).toEqual([]);
  page.once("dialog", (d) => d.accept());
  await submit.click();
  await expect(dialog).toContainText("Na fila");
  await dialog.getByText("Consultar estado").click();
  await expect(dialog).toContainText("Bloqueado");
  expect(await page.evaluate(() => (window as any).cloudCalls)).toEqual([
    {
      billing: "subscription",
      repo: "owner/demo",
      objective: "Testar",
      sha: "b".repeat(40),
    },
    { job: "a".repeat(32) },
  ]);
  await dialog.getByText("Verificar assinaturas no servidor").click();
  await expect(dialog).toContainText(
    "Assinatura detectada no servidor · ChatGPT",
  );
  const paid = dialog.getByRole("checkbox");
  await expect(paid).not.toBeChecked();
  await paid.check();
  page.once("dialog", (d) => d.accept());
  await submit.click();
  await expect(paid).not.toBeChecked();
  expect(
    await page.evaluate(() => (window as any).cloudCalls.slice(-2)),
  ).toEqual([
    { check: "subscription" },
    {
      billing: "metered",
      repo: "owner/demo",
      objective: "Testar",
      sha: "b".repeat(40),
    },
  ]);
  await dialog.getByText("Configurar VPS").click();
  await dialog.getByLabel(/DNS ou IPv4/).fill("server.example");
  await dialog.getByLabel("Usuário Linux").fill("dev");
  await dialog
    .getByLabel(/Chave pública do servidor/)
    .fill("ssh-ed25519 " + "A".repeat(68));
  const activate = dialog.getByText("Ativar VPS", { exact: true });
  await expect(activate).toBeDisabled();
  await dialog.getByText("Testar VPS").click();
  await expect(activate).toBeEnabled();
  await dialog.getByLabel("Porta SSH").fill("2200");
  await expect(activate).toBeDisabled();
  await dialog.getByText("Testar VPS").click();
  page.once("dialog", (d) => d.accept());
  await activate.click();
  await expect(dialog).toContainText("dev@server.example:2200");
  await expect(dialog.getByLabel("Identificador da execução")).toHaveValue("");
  await dialog.getByText("Configurar VPS").click();
  page.once("dialog", (d) => d.accept());
  await dialog.getByText("Desativar execução remota").click();
  await expect(dialog.getByText("Tarefas", { exact: true })).toBeDisabled();
});
