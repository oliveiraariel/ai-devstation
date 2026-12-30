import { execFileSync } from "node:child_process";
import { test, expect, type Page } from "@playwright/test";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const origin = "http://devstation.test";
async function open(page: Page, overview = false) {
  await page.route("**/*", (route) => {
    const url = new URL(route.request().url());
    if (url.origin !== origin) throw new Error("Unexpected external request");
    return route.fulfill({ path: resolve("dist", "." + url.pathname) });
  });
  await page.goto(origin + "/index.html");
  if (overview) return;
  await page.locator(".overview .primary:visible").click();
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
  await expect(page.locator(".overview .primary:visible")).toBeFocused();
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
  await page.locator(".overview .primary:visible").click();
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
  await page.locator(".overview .primary:visible").click();
  await page.locator(".profile").last().click();
  await expect(page.locator(".chips span")).toHaveCount(1);
  await page.locator(".edit-profile").last().click();
  await page.getByLabel("Nome", { exact: true }).fill("Edição");
  await page.getByRole("button", { name: "Salvar", exact: true }).click();
  await page.reload();
  await page.locator(".overview .primary:visible").click();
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
      if (view === 0) await page.locator(".overview .primary:visible").click();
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
  await page.locator(".overview .primary:visible").click();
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
  await page.locator(".overview .primary:visible").click();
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
  await page.locator(".overview .primary:visible").click();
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
  await page.locator(".overview .primary:visible").click();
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
    await page.locator(".overview .primary:visible").click();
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
          "devstation-beta-2-21 roadmap --lang " +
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
              "devstation-beta-2-21 roadmap --lang " +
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
  await expect(page.getByLabel("Ambiente Oracle")).toHaveCount(0);
  const chips = page.locator(".chips");
  for (const name of [
    "VS Code",
    "Git",
    "GitHub CLI",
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
  await expect(chips.locator("input:checked")).toHaveCount(11);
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
    if (action === "update") {
      await expect(page.locator("#update-effects")).toBeVisible();
      page.on("dialog", async d => { await d.dismiss(); throw Error(d.message()); });
    }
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
  const alerts:string[]=[];
  page.on("dialog", async d=>{alerts.push(d.message());await d.dismiss();});
  await expect(page.locator(".summary")).toContainText("15 GiB");
  await expect(page.locator(".summary")).toContainText("pedir sua senha");
  await page.locator("footer .primary").click();
  const row = page.locator(".batch-row").filter({ hasText: "1.150.0" });

  await expect(page.locator(".result-notice")).toContainText("11/11");
  expect(alerts).toEqual([]);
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

test("Studies lists all 11 tools while automatic APT refresh is pending", async ({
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
              a.progress.onmessage({id:"Oracle AI Database Free",state:"running",route:"Oracle",task:"database"});
              await new Promise(resolve=>{w.resumeDatabase=resolve});
              a.progress.onmessage({id:"Oracle HR",state:"running",route:"Oracle",task:"listener"});
              await new Promise(resolve=>{w.resumeListener=resolve});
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
  await page.locator(".review-top").click();
  await page.locator("footer .primary").click();
  await expect(page.locator(".batch-head")).toContainText("automaticamente");
  await expect(page.locator(".batch-row")).toHaveCount(11);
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
  await expect(page.locator(".tool-progress")).toContainText("abertura de FREEPDB1");
  await page.evaluate(() => (window as any).resumeDatabase(true));
  await expect(page.locator(".batch-row").filter({hasText:"Oracle HR"})).toContainText("porta 1521");
  await page.evaluate(() => (window as any).resumeListener(true));
  await expect(page.locator(".apt-live")).toHaveCount(0);
  await expect(page.getByText("Autorizar instalação")).toHaveCount(0);
  await expect(page.locator(".batch .github-access")).toContainText("VS Code");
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
  await expect(page.locator(".result-notice")).toContainText("11/11");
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
  await expect.poll(() => page.evaluate(() => localStorage.getItem("devstation.welcome.2.21"))).toBe("seen");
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
  expect(await page.evaluate(() => localStorage.getItem("devstation.welcome.2.21"))).toBeNull();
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
    localStorage.setItem("devstation.welcome.2.21","seen");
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
    localStorage.setItem("devstation.welcome.2.21","seen");
    const calls:string[]=[];
    (window as any).workspaceCalls=calls;
    (window as any).__TAURI__={core:{invoke:async(cmd:string,args:any)=>{
      if(cmd==="inventory")return {time:1797233400,os:"linuxmint",release:"22.3",arch:"x86_64",desktop:"Cinnamon",target:"Planned",services:[],tools:[{id:"openclaw",presence:"Present",version:"2026.12.16",source:"npm-user"}]};
      if(cmd!=="workspace")return {};
      calls.push(args.action);
      if(args.action==="legacy-status")return "none";
      if(args.action==="open")return true;
      return {teamIssues:args.action==="verify"?["main.grill-me"]:undefined,gateway:true,bridge:true,room:true,cli:true,adaptive:true,skills:true,equilibrium:true,canLink:true,providers:[{id:"openai",methods:["oauth"]}],account:calls.includes("link-adaptive")};
    }}};
  });
  await open(page,true);
  await page.getByRole("tab", { name: "OpenClaw" }).click();
  const panel=page.locator(".ds-workspace");
  await expect(panel).toContainText("Perfil de IA · Pendente");
  await expect(panel).toContainText("Control Room · OK");
  await expect(panel).toContainText("openai (OAuth)");
  await panel.getByText("Gerenciar provedores de IA").click();
  await expect(panel.getByRole("button",{name:/Backup|Recuperar ambiente|Provedores e modelos|Projetos|Execução remota|Consultar sessões/})).toHaveCount(0);
  page.once("dialog",d=>d.accept());
  await panel.getByText("Vincular conta existente ao Adaptive").click();
  await expect(panel).toContainText("Perfil de IA · OK");
  await panel.getByText("Abrir ambiente",{exact:true}).click();
  await expect.poll(()=>page.evaluate(()=>(window as any).workspaceCalls)).toEqual(["legacy-status","status","open-providers","link-adaptive","open"]);
});

test("OpenClaw keeps the overview in sync after the installation login",async ({page})=>{
  await page.addInitScript(()=>{
    localStorage.setItem("devstation.welcome.2.21","seen");
    (window as any).__TAURI__={core:{invoke:async(cmd:string)=>{
      if(cmd==="inventory")return {time:1797233400,os:"linuxmint",release:"22.3",arch:"x86_64",desktop:"Cinnamon",target:"Planned",services:[],tools:[{id:"openclaw",presence:"Present",version:"2026.12.16",source:"npm-user"}]};
      if(cmd==="workspace")return {gateway:true,bridge:false,room:true,cli:true,adaptive:true,skills:true,account:false};
      return {};
    }}};
  });
  await open(page,true);
  await page.getByRole("tab", { name: "OpenClaw" }).click();
  const panel=page.locator(".ds-workspace");
  await expect(panel).toContainText("Perfil de IA · Pendente");
  await page.evaluate(()=>window.dispatchEvent(new CustomEvent("workspace-connected",{
    detail:{gateway:true,bridge:false,room:true,cli:true,adaptive:true,skills:true,account:true},
  })));
  await expect(panel).toContainText("Perfil de IA · OK");
  await expect(panel).toContainText("Bridge · Pendente");
  await expect(panel.getByRole("button",{name:"Provedores e modelos"})).toHaveCount(0);
});

async function gitHubPanel(page:Page, outcome:string){
  await page.addInitScript((event:string)=>{
    localStorage.setItem("devstation.welcome.2.21","seen");
    let active="",accounts:string[]=[];
    (window as any).__TAURI__={core:{invoke:async(cmd:string,args:any)=>{
      if(cmd==="inventory")return {time:1797233400,os:"linuxmint",release:"22.3",arch:"x86_64",desktop:"Cinnamon",target:"Planned",services:[],tools:[{id:"openclaw",presence:"Present",version:"2026.12.16",source:"npm-user"}]};
      if(cmd==="workspace")return {gateway:false,bridge:false,room:false,cli:true,adaptive:true,skills:true,account:false};
      if(cmd!=="github_account")return {};
      const {op,arg}=args;
      if(op==="login"){
        (window as any).loginCount=((window as any).loginCount??0)+1;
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
      if(event==="network" && op==="status")return {state:"network",accounts:[]};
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
  await expect(panel.getByText("Conectar pelo navegador")).toHaveCount(0);
  await expect(panel.getByLabel("Código de autorização")).toHaveValue("ABCD-1234");
  await panel.getByText("Abrir GitHub no navegador").click();
  await expect(panel).toContainText("Conta verificada · @first");
  await expect(panel.getByLabel("Código de autorização")).toHaveCount(0);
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
  await expect(page.getByRole("button",{name:"Backup local"})).toHaveCount(0);
  await expect(page.getByRole("button",{name:"Perfis de execução"})).toBeEnabled();
});
for (const [event,expected] of [["waiting","Conexão cancelada"],["expired","O código expirou"],["network","Não foi possível confirmar a conta"],["revoked","Credencial inválida"],["locked","Desbloqueie o cofre"],["denied","Autorização negada"]]){
  test("GitHub handles "+event,async({page})=>{
    const panel=await gitHubPanel(page,event);
    if(event==="waiting")await panel.getByText("Cancelar conexão").click();
    await expect(panel).toContainText(expected);
    expect(await page.evaluate(()=>(window as any).loginCount??0)).toBe(["revoked","network"].includes(event)?0:1);
    await expect(panel.getByLabel("Código de autorização")).toHaveCount(0);
  });
}

test("role profiles preserve explicit activation and credential-free export",async({page})=>{
  await page.addInitScript(()=>{
    localStorage.setItem("devstation.welcome.2.21","seen");
    const routes=Object.fromEntries(["chat","planner","worker1","worker2","worker3","specialist","direct","reviewer"].map(k=>[k,{model:"local/test",thinking:"low"}]));
    const profiles:any={equilibrio:{version:1,name:"Equilíbrio",purpose:"general",routes}};
    (window as any).externalProfile=()=>{profiles.external={...profiles.equilibrio,name:"Externo",routes:{...routes,worker2:{model:"other/code",thinking:"high"}}}};
    let active="equilibrio";
    (window as any).__TAURI__={core:{invoke:async(cmd:string,args:any)=>{
      if(cmd==="inventory")return {time:1797233400,os:"linuxmint",release:"22.3",arch:"x86_64",desktop:"Cinnamon",target:"Planned",services:[],tools:[{id:"openclaw",presence:"Present",version:"2026.12.16",source:"npm-user"}]};
      if(cmd==="workspace")return {gateway:true,bridge:true,room:true,cli:true,adaptive:true,skills:true,account:true};
      if(cmd==="role_profiles"){
        if(args.op==="save")profiles.second=args.data.profile;
        if(args.op==="activate"&&args.data.authorized===true)active=args.data.id;
        return {profiles,active,stamp:"fixture",capabilities:{groups:{orchestrator:["planner"],executor:["worker1","worker2","worker3"],reviewer:["reviewer"]},fields:["model","thinking"],purposes:["general","study"]},selected:args.op==="save"?"second":active,
          roleAgents:{planner:"main",direct:"main",worker1:"executor",worker2:"executor",worker3:"executor",specialist:"executor",reviewer:"reviewer"},
          agentModels:{main:{"local/test":["low","medium"]},reviewer:{"local/test":["low"]},executor:{"local/test":["low","medium"],"other/code":["high"]}},
          models:{"local/test":["low","medium"],"other/code":["high"]}};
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
  await expect(panel.getByLabel("Revisor · Modelo").locator('option[value="other/code"]')).toHaveCount(0);
  await panel.getByLabel("Executor · Modelo").selectOption("other/code");
  await button("Cancelar").click();
  await expect(button("Configurar Equilíbrio 2.14")).toHaveCount(0);
  await expect(panel.locator(".ds-role-row")).toHaveCount(3);
  await button("Duplicar").click();
  await panel.getByLabel("Nome do perfil").fill("Estudos");
  await panel.getByLabel("Executor · Modelo").selectOption("other/code");
  await expect(panel.getByLabel("Executor · Nível")).toHaveValue("high");
  await expect(panel.getByLabel("Revisor · Nível")).toHaveValue("low");
  await button("Salvar perfil").click();
  await expect(button("Ativar perfil")).toBeDisabled();
  await panel.getByRole("checkbox").check();
  await button("Ativar perfil").click();
  await expect(panel.getByText("Ativo · Estudos")).toBeVisible();
  await button("Editar").click();
  await expect(panel.getByLabel("Nome do perfil")).toHaveValue("Estudos (2)");
  await expect(panel.getByLabel("Executor · Modelo")).toHaveValue("other/code");
  await button("Cancelar").click();
  await expect(button("Excluir")).toHaveCount(0);
  await button("Exportar").click();
  const portable=JSON.parse(await panel.locator("textarea").inputValue());
  expect(Object.keys(portable).sort()).toEqual(["name","purpose","routes","version"]);
  expect(portable.routes.worker2.model).toBe("other/code");
  expect(portable.routes.worker1).toEqual(portable.routes.worker3);
  expect(portable.routes.worker1.model).toBe("other/code");
  expect(portable.routes.specialist.model).toBe("local/test");
  await button("Voltar").click();
  await button("Importar").click();
  await panel.locator("textarea").fill("invalid json");
  await button("Validar e importar").click();
  await expect(panel.getByRole("status")).toContainText("Revise o nome");
  await button("Voltar").click();
  await page.evaluate(()=>(window as any).externalProfile());
  await button("Atualizar catálogo").click();
  await panel.getByLabel("Perfil salvo").selectOption("external");
  await expect(panel.getByText("Conferir valores individuais")).toBeVisible();
  await button("Editar").click();
  await expect(panel.getByLabel("Executor · Modelo")).toHaveValue("");
  await panel.getByLabel("Nome do perfil").fill("Externo atualizado");
  await button("Salvar perfil").click();
  await button("Exportar").click();
  const mixed=JSON.parse(await panel.locator("textarea").inputValue());
  expect(mixed.routes.worker2.model).toBe("other/code");
  expect(mixed.routes.worker1.model).toBe("local/test");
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
    localStorage.setItem("devstation.welcome.2.21", "seen");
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
  await page.locator(".overview .primary:visible").click();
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
    localStorage.setItem("devstation.welcome.2.21", "seen");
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

test("installation redirects account setup to OpenClaw", async ({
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
  await open(page);
  await page.locator(".profile").filter({hasText:"OpenClaw"}).first().click();
  await page.locator(".review-top").click();
  const permission=page.locator(".workspace-permission input");
  await expect(permission).not.toBeChecked();
  await page.locator("footer .start").click();
  await expect(permission).toBeFocused();
  await expect(page.locator("#access-warning")).toBeVisible();
  await expect(page.locator(".batch")).toHaveCount(0);
  await permission.check();
  await page.locator("footer .start").click();
  const panel = page.locator(".batch");

  await expect(panel.getByText("Verificar",{exact:true})).toBeVisible();
  const toggle=panel.getByRole("button",{name:/Ver ferramentas/});
  await expect(toggle).toHaveAttribute("aria-expanded","false");
  await expect(panel.locator(".batch-rows")).toBeHidden();
  await toggle.click();
  await expect(panel.locator(".batch-rows")).toBeVisible();
  await panel.getByRole("button",{name:/Ocultar ferramentas/}).click();
  for(const [width,height] of [[1280,800],[1440,900]]) {
    await page.setViewportSize({width,height});
    const fits=await panel.evaluate(node=>{
      const frame=node.closest("dialog")!.getBoundingClientRect();
      const body=node.querySelector(".batch-scroll")!;
      const bar=node.querySelector(".batch-action")!.getBoundingClientRect();
      return frame.top>=0 && frame.bottom<=innerHeight+1 && bar.bottom<=frame.bottom+1 &&
        body.scrollWidth<=body.clientWidth+1 && body.scrollHeight<=body.clientHeight+1;
    });
    expect(fits).toBe(true);
  }
  await expect(panel.getByRole("button",{name:/Backup|Recuperar ambiente|Provedores e modelos/})).toHaveCount(0);
});

test("old schedule needs explicit consent and confirmed shutdown", async ({page})=>{
  await page.addInitScript(()=>{
    localStorage.setItem("devstation.welcome.2.21","seen");
    (window as any).__TAURI__={core:{invoke:async(cmd:string,args:any)=>{
      if(cmd==="workspace" && args.action==="legacy-status")return "enabled";
      if(cmd==="workspace" && args.action==="legacy-disable")return "off";
      return {};
    }}};
  });
  await open(page,true);
  const button=page.getByRole("button",{name:"Desativar agenda antiga"});
  page.once("dialog",d=>d.dismiss());
  await button.click();
  await expect(button).toBeVisible();
  page.once("dialog",d=>d.accept());
  await button.click();
  await expect(page.getByText(/Agenda antiga desativada/)).toBeVisible();
});

test("OpenClaw groups fit Mint and explain each shortcut on hover and focus",async ({page})=>{
  await page.setViewportSize({width:1280,height:800});
  await page.addInitScript(()=>{
    localStorage.setItem("devstation.welcome.2.21","seen");
    const calls:string[]=[];
    (window as any).workspaceCalls=calls;
    (window as any).__TAURI__={core:{invoke:async(cmd:string,args:any)=>{
      if(cmd==="inventory")return {time:1797233400,os:"linuxmint",release:"22.3",arch:"x86_64",desktop:"Cinnamon",target:"Planned",services:[],tools:[{id:"openclaw",presence:"Present",version:"2026.12.16",source:"npm-user"}]};
      if(cmd!=="workspace")return {};
      calls.push(args.action);
      if(args.action==="legacy-status")return "none";
      if(args.action==="open")return true;
      return {teamIssues:args.action==="verify"?["main.grill-me"]:undefined,gateway:true,bridge:true,room:true,cli:true,adaptive:true,skills:true,equilibrium:true,canLink:true,providers:[{id:"openai",methods:["oauth"]}],account:calls.includes("link-adaptive")};
    }}};
  });
  await open(page,true);
  await page.getByRole("tab", { name: "OpenClaw" }).click();
  const panel=page.locator(".ds-workspace");

  await expect(panel.locator(".oc-groups h3")).toHaveText(["Ambiente","Configuração","Manutenção","Diagnóstico"]);
  const actions=panel.locator(".oc-action > button");
  await expect(actions).toHaveCount(10);
  await page.evaluate(()=>document.fonts.ready);
  await expect(panel).toBeInViewport({ratio:1});
  for(const action of await actions.filter({visible:true}).all()){
    const tip=page.locator('[id="'+await action.getAttribute("aria-describedby")+'"]');
    await action.hover();
    await expect(tip).toBeVisible();
    await expect(tip).toBeInViewport({ratio:1});
    await page.mouse.move(0,0);
    await action.focus();
    await expect(tip).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(tip).toBeHidden();
  }
  await panel.getByRole("button",{name:"Verificar",exact:true}).click();
  await expect(panel.getByText(/main.grill-me/)).toBeVisible();
  await expect(panel.getByRole("button",{name:"Agentes do OpenClaw"})).toBeHidden();
  await panel.getByText("Configurações avançadas",{exact:true}).click();
  await panel.getByRole("button",{name:"Agentes do OpenClaw"}).click();
  await expect.poll(()=>page.evaluate(()=>(window as any).workspaceCalls)).toContain("settings");
  await page.setViewportSize({width:520,height:720});
  await expect.poll(()=>panel.evaluate(e=>e.scrollWidth<=e.clientWidth)).toBeTruthy();
  await panel.getByRole("button",{name:"Diagnóstico da estação"}).click();
  await expect(page.locator("#tab-diagnostics")).toBeFocused();
  await expect(page.locator("#panel-diagnostics")).toBeVisible();
});

test("Studies connects an existing GitHub CLI account without OpenClaw",async({page})=>{
  await page.addInitScript(()=>{
    localStorage.setItem("devstation.welcome.2.21","seen");
    (window as any).__TAURI__={core:{invoke:async(cmd:string,args:any)=>{
      if(cmd==="inventory")return {time:1797233400,os:"linuxmint",release:"22.3",arch:"x86_64",desktop:"Cinnamon",target:"Planned",services:[],tools:["git","gh"].map(id=>({id,presence:"Present",version:"2",source:"dpkg"}))};
      if(cmd==="github_account" && args.op==="status")return {state:"connected",accounts:["student"],login:"student"};
      return {};
    }}};
  });
  await open(page,true);
  const summary=page.locator("#panel-summary");
  await expect(summary).toContainText("VS Code pode pedir outra autorização");
  await summary.getByRole("button",{name:"Conectar com GitHub"}).click();
  await expect(page.getByRole("dialog",{name:"GitHub",exact:true})).toContainText("Conta verificada · @student");
});

for(const mode of ["clipboard","selection","denied"]){
  test("device code copy via "+mode, async({page})=>{
    await page.addInitScript(method=>{
      Object.defineProperty(navigator,"clipboard",{value:{writeText:async(value:string)=>{
        if(method!=="clipboard")throw Error("denied");
        (window as any).copied=value;
      }}});
      document.execCommand=(name:string)=>{
        if(method!=="selection" || name!=="copy")return false;
        const field=document.querySelector<HTMLInputElement>(".ds-github-code")!;
        (window as any).copied=field.value.slice(field.selectionStart!,field.selectionEnd!);
        return true;
      };
    },mode);
    const panel=await gitHubPanel(page,"waiting");
    const copy=panel.getByRole("button",{name:"Copiar código"});
    await copy.click();
    if(mode==="denied"){
      await expect(panel.getByRole("alert")).toContainText("Ctrl+C");
      await expect(panel.getByLabel("Código de autorização")).toBeFocused();
      await expect(panel.getByText("Copiado!")).toHaveCount(0);
    }else{
      await expect(panel.getByText("Copiado!")).toBeVisible();
      expect(await page.evaluate(()=>(window as any).copied)).toBe("ABCD-1234");
      await expect(copy).toBeVisible();
    }
    await panel.getByText("Cancelar conexão").click();
    await expect(panel.getByLabel("Código de autorização")).toHaveCount(0);
  });
}

test("agent diagnostics never probe automatically and distinguish missing effort",async({page})=>{
 await page.addInitScript(()=>{
  localStorage.setItem("devstation.welcome.2.21","seen");
  const w=window as any;
  w.probes=[];
  w.__TAURI__={core:{invoke:async(cmd:string,args:any)=>{
    if(cmd==="inventory")return {time:1797233400,os:"linuxmint",release:"22.3",arch:"x86_64",desktop:"Cinnamon",target:"Planned",services:[],tools:[{id:"openclaw",presence:"Present",version:"2026.12.16",source:"npm-user"}]};
    if(cmd==="github_account")return {state:"connected"};
    if(cmd==="role_profiles"){
     w.probes.push(args);
     return {completed:true,requested:"demo/mock",effective:"demo/other",rerouted:true};
    }
    if(cmd!=="workspace"||args.action==="legacy-status")return "none";
    const service={configured:true,running:true};
    const route={role:"planner",agent:"main",model:"demo/mock",native:"demo/mock",thinking:"low",available:true,testable:true};
    return {gateway:true,bridge:true,room:true,cli:true,adaptive:true,skills:true,account:true,teamIssues:[],
     diagnostic:args.action==="verify"?{versions:{OpenClaw:"2026.12.16"},services:{gateway:service,room:service},
     profile:{name:"Estudos",stamp:"snapshot",routes:[route,{...route,role:"worker1",agent:"executor",native:"demo/other"}]}}:undefined};
  }}};
 });
 await open(page,true);
 await page.getByRole("tab",{name:"OpenClaw"}).click();
 await page.getByRole("button",{name:"Verificar",exact:true}).click();
 const dialog=page.getByRole("dialog",{name:"Diagnóstico do OpenClaw"});
 await expect(dialog.getByText(/GitHub · Conta verificada/)).toBeVisible();
 await dialog.getByText("Teste opcional com consumo").click();
 const run=dialog.getByRole("button",{name:"Testar agente"});
 await expect(run).toBeDisabled();
 await dialog.getByRole("checkbox").check();
 await dialog.getByRole("combobox").selectOption("1");
 await expect(run).toBeDisabled();
 await expect(dialog.getByText(/O padrão do agente difere/)).toBeVisible();
 await dialog.getByRole("combobox").selectOption("0");
 expect(await page.evaluate(()=>(window as any).probes)).toEqual([]);
 await dialog.getByRole("checkbox").check();
 await run.click();
 await expect(dialog.getByText(/Esforço efetivo · Sem evidência/)).toBeVisible();
 await expect(dialog.getByText(/Resultado divergente/)).toBeVisible();
 await expect(run).toBeDisabled();
 expect(await page.evaluate(()=>(window as any).probes)).toEqual([{op:"probe",data:{authorized:true,role:"planner",stamp:"snapshot",native:"demo/mock",thinking:"low"}}]);
});

test("plan actions stay at the bottom while tools scroll and the window resizes", async ({page})=>{
  await page.setViewportSize({width:1440,height:900});
  await open(page);
  await page.locator(".profile").filter({hasText:"OpenClaw"}).first().click();
  await page.locator(".review-top").click();
  const panel=page.locator(".plan-scroll");
  const last=panel.locator(".list .tool").last();
  for(const [width,height] of [[1440,900],[1280,800],[1100,680]]){
    await page.setViewportSize({width,height});
    for(const end of [false,true]){
      await panel.evaluate((el,end)=>{el.scrollTop=end?el.scrollHeight:0},end);
      const bar=await page.locator("main footer").boundingBox();
      expect(Math.abs(bar!.y+bar!.height-height)).toBeLessThanOrEqual(1);
      const bounds=await panel.boundingBox();
      expect(bounds!.y+bounds!.height).toBeLessThanOrEqual(bar!.y+1);
      if(end){
        await last.locator("input").focus();
        await expect(last).toBeInViewport({ratio:0.99});
        const row=await last.boundingBox();
        expect(row!.y+row!.height).toBeLessThanOrEqual(bar!.y+1);
      }
    }
  }
});

test("profile repair reviews only absent components", async ({page})=>{
  await page.addInitScript(()=>{
    localStorage.setItem("devstation.welcome.2.21","seen");
    (window as any).__TAURI__={core:{invoke:async (cmd:string)=>{
      if(cmd!=="inventory") throw Error("offline");
      return {time:1780000000,os:"linuxmint",release:"22.3",arch:"x86_64",
        desktop:"Cinnamon",target:"Planned",services:[],
        tools:["git","venv","python3","curl","ca-certificates","unzip"].map(id=>({
          id,owners:["essential"],source:"dpkg",presence:id==="venv"?"AbsentInScope":"Present",
          actions:id==="venv"?["install"]:[],partial:false,copies:id==="venv"?0:1,
          version:null,candidate:null,freshness:"Unknown"
        }))};
    }}};
  });
  await open(page);
  const card=page.locator(".profile-box").first();
  await expect(card).toContainText("Instalação incompleta · 5/6");
  await card.locator(".repair-profile").click();
  await expect(page.locator("main")).toContainText("Python venv");
  await expect(page.locator("main")).toContainText("Já instaladas e preservadas");
});

test("whole progress labels in six styles and both themes", async ({page})=>{
  await open(page);
  const failures=await page.evaluate(async ()=>{
    const fails:string[]=[];
    const box=document.createElement("div");
    box.className="install-window";
    box.innerHTML='<div class="batch"><div class="batch-rows"></div></div>';
    document.querySelector(".shell")!.append(box);
    const rows=box.querySelector(".batch-rows")!;
    for(const label of ["Conta desativada","Executando","Arquivada","Removida","Verificação pendente"]){
      rows.insertAdjacentHTML("beforeend",'<div class="batch-row"><svg></svg><div>Oracle SQL Developer Desktop<progress></progress></div><b>'+label+'</b></div>');
    }
    for(const style of [0,2,3,4,5,6]) for(const theme of ["light","dark"]) {
      document.documentElement.className="s"+style;
      document.documentElement.dataset.theme=theme;
      await document.fonts.ready;
      for(const width of [300,480,780]) {
        box.style.width=width+"px";
        for(const b of rows.querySelectorAll("b")){
          const bad=Array.from(b.textContent!.matchAll(/\S+/g)).some(word=>{
            const range=document.createRange();
            range.setStart(b.firstChild!,word.index!);
            range.setEnd(b.firstChild!,word.index!+word[0].length);
            return range.getClientRects().length!==1;
          });
          if(bad || rows.scrollWidth>rows.clientWidth+1) fails.push([style,theme,width,b.textContent].join("/"));
        }
      }
    }
    return fails;
  });
  expect(failures).toEqual([]);
});

test("compact removal keeps the tools scrollable below preservation notices", async ({page}) => {
  await open(page);
  const failures = await page.evaluate(async () => {
    const dialog = document.createElement("dialog");
    dialog.className = "install-window";
    dialog.style.cssText = "width:390px;height:240px";
    dialog.innerHTML = `
      <div class="between dialog-head"><h2>Desinstalação</h2><button>×</button></div>
      <div class="dialog-body"><div class="job-body"><div class="batch">
        <div class="batch-scroll">
          <div class="batch-head"><strong>Desinstalando Oracle SQL Developer Desktop...</strong><b>11 / 11</b></div>
          <progress></progress>
          <div class="remove-note">Itens preservados serão apenas desvinculados deste perfil. Os arquivos serão movidos para o diretório de preservados. O contêiner selecionado será removido. O volume de dados será preservado.</div>
          <div class="batch-rows"></div>
          <div class="batch-wait">Tempo decorrido · 0:17<br>O sistema pode levar alguns minutos para encerrar serviços e remover pacotes. Aguarde a conclusão.</div>
        </div>
        <div class="batch-action"><span>Itens concluídos · 10/11</span><button>Fechar</button><button>Reavaliar seleção</button></div>
      </div></div></div>`;
    document.querySelector(".shell")!.append(dialog);
    const list = dialog.querySelector(".batch-rows")!;
    list.innerHTML = '<div class="batch-row"><svg width="17" height="17"></svg><div>Oracle SQL Developer Desktop<small>Arquivos alterados desde a instalação</small><progress></progress></div><b>Conta desativada</b></div>'.repeat(11);
    dialog.showModal();
    const failures: string[] = [];
    for (const style of [0,2,3,4,5,6]) for (const theme of ["light","dark"]) {
      document.documentElement.className = "s"+style;
      document.documentElement.dataset.theme = theme;
      await document.fonts.ready;
      const panel = dialog.querySelector(".batch-scroll")!;
      list.scrollTop = list.scrollHeight;
      panel.scrollTop = panel.scrollHeight;
      const actions = dialog.querySelector(".batch-action")!.getBoundingClientRect();
      if (list.clientHeight < 45 || list.scrollTop === 0 ||
          list.scrollWidth > list.clientWidth + 1 ||
          actions.top < panel.getBoundingClientRect().bottom - 1 ||
          actions.bottom > dialog.getBoundingClientRect().bottom + 1)
        failures.push(style + "/" + theme);
    }
    return failures;
  });
  expect(failures).toEqual([]);
});
