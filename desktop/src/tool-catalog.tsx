import { useState, useRef, useLayoutEffect } from "react";
import {
  ChevronRight,
  Star,
  Search,
  X,
  Check,
  RefreshCw,
  Package,
  ArrowRight,
  ArrowLeft,
  type LucideIcon,
} from "lucide-react";
import { catalog, index, plans, resolve, type Plan, type Tool } from "./plans";
import type { useInventory } from "./overview";
import { copy } from "./copy";

export function restoreFavorites(value: string | null) {
  try {
    const ids = JSON.parse(value || "[]");
    if (Array.isArray(ids))
      return new Set<string>(
        ids.filter((id) => typeof id === "string" && index.has(id)),
      );
  } catch {
    /* Invalid preferences must not block the catalog. */
  }
  return new Set<string>();
}

const groups = [...new Set(catalog.map((t) => t.group))].sort();
const sections = [
  ["Ambiente", "Environment", ["Base", "IDE", "Desktop", "Web"]],
  ["IA e automação", "AI and automation", ["OpenClaw"]],
  [
    "Linguagens e SDKs",
    "Languages and SDKs",
    ["Node.js", "JavaScript", "Python", "PHP", "JVM", "SDK"],
  ],
  ["Bancos de dados", "Databases", ["SQL", "NoSQL", "Oracle"]],
  ["API e DevOps", "API and DevOps", ["API", "DevOps"]],
  [
    "Front-end",
    "Front-end",
    groups.filter((g) => g.startsWith("Front-end · ")),
  ],
  ["Back-end", "Back-end", groups.filter((g) => g.startsWith("Back-end · "))],
] satisfies [string, string, string[]][];
const other = groups.filter(
  (g) => !sections.some(([, , members]) => members.includes(g)),
);
if (other.length) sections.push(["Outras", "Other", other]);

type Props = {
  inventory: ReturnType<typeof useInventory>;
  profile: Plan;
  items: string[];
  standalone: boolean;
  search: string;
  match: (term: string) => Tool[];
  iconFor: (item: Tool) => LucideIcon;
  toggle: (id: string) => void;
  favorites: Set<string>;
  toggleFavorite: (id: string) => void;
  views: string[];
  orders: string[];
  view: string;
  setView: (value: string) => void;
  order: string;
  setOrder: (value: string) => void;
  setMode: (separate: boolean) => void;
  clear: () => void;
  save: () => void;
  review: () => void;
  back: () => void;
  remove?: () => void;
};

export function ToolCatalog({
  inventory,
  profile,
  items,
  standalone,
  search,
  match,
  iconFor,
  toggle,
  favorites,
  toggleFavorite,
  views,
  orders,
  view,
  setView,
  order,
  setOrder,
  setMode,
  clear,
  save,
  review,
  back,
  remove,
}: Props) {
  const { tr, lang, chosen } = inventory;
  const t = copy[lang];
  const [category, setCategory] = useState("");
  const [filter, setFilter] = useState(search);
  const [quick, setQuick] = useState("all");
  const list = useRef<HTMLDivElement>(null);
  const field = useRef<HTMLInputElement>(null);
  const facts = new Map(inventory.entries.map((row) => [row.t.id, row]));
  const satisfied = (id: string) =>
    !items.includes(id) &&
    chosen.includes(id) &&
    !inventory.demo &&
    facts.get(id)?.t.presence === "Present";
  const deps = chosen.filter((id) => !items.includes(id)).length;
  const reset = () => {
    setFilter("");
    setQuick("all");
    setCategory("");
  };
  useLayoutEffect(() => {
    if (list.current) list.current.scrollTop = 0;
  }, [filter, category, quick, view, order, standalone]);
  const forProfile = (group: string) => {
    if (["Base", "IDE"].includes(group)) return true;
    if (profile.id === "education")
      return ["SQL", "Python", "Oracle", "DevOps"].includes(group);
    if (profile.id === "front")
      return (
        group.startsWith("Front-end") ||
        ["Node.js", "JavaScript", "Web", "Desktop", "SDK"].includes(group)
      );
    if (profile.id === "back")
      return (
        group.startsWith("Back-end") ||
        [
          "Node.js",
          "JavaScript",
          "SDK",
          "Python",
          "PHP",
          "JVM",
          "SQL",
          "NoSQL",
          "API",
          "DevOps",
        ].includes(group)
      );
    return profile.id === "adaptive"
      ? ["OpenClaw", "Node.js", "Python"].includes(group)
      : false;
  };
  const filters = [
    ["all", tr("Todas", "All"), Package, (_: Tool) => true],
    [
      "favorites",
      tr("Favoritas", "Favorites"),
      Star,
      (x: Tool) => favorites.has(x.id),
    ],
    [
      "installed",
      tr("Instaladas", "Installed"),
      Check,
      (x: Tool) => facts.get(x.id)?.t.presence === "Present",
    ],
    [
      "absent",
      tr("Não instaladas", "Not installed"),
      X,
      (x: Tool) => facts.get(x.id)?.state === 2,
    ],
    [
      "updates",
      tr("Atualizações", "Updates"),
      RefreshCw,
      (x: Tool) => facts.get(x.id)?.state === 1,
    ],
    [
      "chosen",
      tr("Selecionadas", "Selected"),
      Check,
      (x: Tool) => chosen.includes(x.id),
    ],
  ] satisfies [string, string, LucideIcon, (x: Tool) => boolean][];
  const quickMatch = filters.find(([key]) => key === quick)![3];
  const searched = match(filter);
  const scoped = searched.filter((x) => {
    switch (category) {
      case "system":
        return !x.project;
      case "project":
        return x.project;
      case "observed":
        return facts.has(x.id);
      case "chosen":
        return chosen.includes(x.id);
      case "related":
        return forProfile(x.group);
      default:
        return !category || x.group === category;
    }
  });
  const visible = scoped.filter(quickMatch);
  const counts = new Map<string, number>();
  for (const x of searched)
    if (quickMatch(x)) counts.set(x.group, (counts.get(x.group) ?? 0) + 1);
  const cmp = new Intl.Collator(lang, { numeric: true, sensitivity: "base" });
  visible.sort((a, b) => {
    const name = cmp.compare(a.name, b.name),
      fa = facts.get(a.id),
      fb = facts.get(b.id);
    if (order === "group") return cmp.compare(a.group, b.group) || name;
    if (order === "status") return (fa?.state ?? 9) - (fb?.state ?? 9) || name;
    if (order === "small" || order === "big") {
      const x = fa?.t.download,
        y = fb?.t.download;
      if (x == null || y == null)
        return Number(x == null) - Number(y == null) || name;
      return (order === "small" ? x - y : y - x) || name;
    }
    return order === "za" ? -name : name;
  });
  return (
    <section className="tools catalog-browser" aria-label={t.pages[1]}>
      <div className="catalog-controls">
        <div className="mode">
          {[true, false].map((m) => (
            <button
              key={String(m)}
              aria-pressed={standalone === m}
              onClick={() => {
                if (standalone !== m) {
                  setMode(m);
                  reset();
                }
              }}
            >
              {m
                ? tr("Seleção avulsa", "Individual selection")
                : tr("Ajustar perfil", "Adjust profile") +
                  " · " +
                  profile[lang]}
            </button>
          ))}
        </div>
        <div className="filter">
          <Search size={17} aria-hidden="true" />
          <input
            ref={field}
            aria-label={t.filter}
            placeholder={t.filter}
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
          />
          {filter && (
            <button
              aria-label={t.clear}
              className="square"
              onClick={() => {
                setFilter("");
                field.current?.focus();
              }}
            >
              <X />
            </button>
          )}
        </div>
      </div>
      <div
        className="catalog-quick"
        role="group"
        aria-label={tr("Filtros rápidos", "Quick filters")}
      >
        {filters.map(([key, label, Icon, test]) => (
          <button
            key={key}
            aria-pressed={quick === key}
            onClick={() => setQuick(quick === key ? "all" : key)}
          >
            <Icon size={15} aria-hidden="true" />
            {label}
            <b>{scoped.filter(test).length}</b>
          </button>
        ))}
      </div>
      <div className="catalog-layout">
        <div
          className="catalog-sections"
          role="group"
          aria-label={tr("Categorias", "Categories")}
        >
          <button aria-pressed={!category} onClick={() => setCategory("")}>
            {tr("Todas as categorias", "All categories")}
            <b>{searched.filter(quickMatch).length}</b>
          </button>
          {sections.map(([pt, en, members]) => (
            <details key={pt}>
              <summary>
                <ChevronRight size={15} aria-hidden="true" />
                {tr(pt, en)}
                <b>
                  {members.reduce(
                    (total, g) => total + (counts.get(g) ?? 0),
                    0,
                  )}
                </b>
              </summary>
              {members.map((g) => (
                <button
                  key={g}
                  aria-pressed={category === g}
                  onClick={() => setCategory(category === g ? "" : g)}
                >
                  {g.replace(/^(Back|Front)-end · /, "")}
                  <b>{counts.get(g) ?? 0}</b>
                </button>
              ))}
            </details>
          ))}
        </div>
        <div className="catalog-results">
          <div className="catalog-options">
            <select
              aria-label={tr("Categoria", "Category")}
              value={category}
              onChange={(e) => setCategory(e.target.value)}
            >
              <option value="">
                {tr("Todas as categorias", "All categories")}
              </option>
              <option value="system">
                {tr("Ferramentas do ambiente", "Environment tools")}
              </option>
              <option value="project">
                {tr(
                  "Bibliotecas e componentes de projeto",
                  "Project libraries and components",
                )}
              </option>
              <option value="observed">
                {tr("Com leitura de inventário", "Inventory supported")}
              </option>
              <option value="chosen">
                {tr("Somente selecionadas", "Selected only")}
              </option>
              {plans.some((p) => p.id === profile.id) && (
                <option value="related">
                  {tr("Opções para ", "Options for ")}
                  {profile[lang]}
                </option>
              )}
              {sections.map(([pt, en, members]) => (
                <optgroup key={pt} label={tr(pt, en)}>
                  {members.map((g) => (
                    <option key={g}>{g}</option>
                  ))}
                </optgroup>
              ))}
            </select>
            <div className="display-options">
              <label>
                {tr("Exibir", "View")}{" "}
                <select value={view} onChange={(e) => setView(e.target.value)}>
                  {views.map((v, i) => (
                    <option key={v} value={v}>
                      {
                        (lang === "pt"
                          ? [
                              "Lista compacta",
                              "Lista média",
                              "Lista grande",
                              "Detalhes",
                              "Ícones pequenos",
                              "Ícones médios",
                              "Ícones grandes",
                              "Cartões",
                            ]
                          : [
                              "Compact list",
                              "Medium list",
                              "Large list",
                              "Details",
                              "Small icons",
                              "Medium icons",
                              "Large icons",
                              "Cards",
                            ])[i]
                      }
                    </option>
                  ))}
                </select>
              </label>
              <label>
                {tr("Ordenar por", "Sort by")}{" "}
                <select
                  value={order}
                  onChange={(e) => setOrder(e.target.value)}
                >
                  {orders.map((v, i) => (
                    <option key={v} value={v}>
                      {
                        (lang === "pt"
                          ? [
                              "Nome A–Z",
                              "Nome Z–A",
                              "Categoria",
                              "Situação",
                              "Download APT ↑",
                              "Download APT ↓",
                            ]
                          : [
                              "Name A–Z",
                              "Name Z–A",
                              "Category",
                              "Status",
                              "APT download ↑",
                              "APT download ↓",
                            ])[i]
                      }
                    </option>
                  ))}
                </select>
              </label>
            </div>{" "}
          </div>
          <div className="catalog-result-count">
            <span aria-live="polite">
              {visible.length} / {catalog.length} {tr("opções", "options")}
              {inventory.demo
                ? tr(" · Dados ilustrativos", " · Sample data")
                : inventory.busy
                  ? tr(" · Lendo inventário…", " · Scanning…")
                  : inventory.failed
                    ? tr(
                        " · Falha na leitura. Atualize em Visão geral.",
                        " · Scan failed. Refresh in Overview.",
                      )
                    : null}
            </span>
            {(filter || category || quick !== "all") && (
              <button className="link" onClick={reset}>
                {tr("Limpar filtros", "Clear filters")}
              </button>
            )}
          </div>
          <div className="list tool-grid" ref={list} data-view={view}>
            {view === "details" && (
              <div className="sort-head">
                {[
                  ["az", "za", tr("Nome", "Name")],
                  ["group", "group", tr("Categoria", "Category")],
                  ["status", "status", tr("Situação", "Status")],
                  ["small", "big", tr("Download APT", "APT download")],
                ].map(([up, down, label]) => (
                  <button
                    key={up}
                    className="link"
                    onClick={() => setOrder(order === up ? down : up)}
                  >
                    {label}
                    {order === up ? " ↑" : order === down ? " ↓" : ""}
                  </button>
                ))}
              </div>
            )}
            {visible.map((item) => {
              const Icon = iconFor(item);
              const needed =
                chosen.includes(item.id) && !items.includes(item.id);
              const roots = needed
                ? items
                    .filter((id) => resolve([id]).includes(item.id))
                    .map((id) => index.get(id)!.name)
                : [];
              const fact = facts.get(item.id);
              const starred = favorites.has(item.id);
              return (
                <div key={item.id} className="catalog-item">
                  <label
                    className={
                      "tool card" + (chosen.includes(item.id) ? " picked" : "")
                    }
                  >
                    <div className="card-top">
                      <Icon size={20} />
                      <strong>{item.name}</strong>
                      <input
                        type="checkbox"
                        aria-label={item.name}
                        checked={
                          chosen.includes(item.id) && !satisfied(item.id)
                        }
                        disabled={satisfied(item.id)}
                        title={
                          satisfied(item.id)
                            ? tr(
                                "Dependência já instalada. Será verificada sem reinstalar.",
                                "Installed dependency. Will check without reinstalling.",
                              )
                            : undefined
                        }
                        onChange={() => toggle(item.id)}
                      />
                    </div>
                    {view === "details" ? (
                      <div className="extra-info fixed-cols">
                        <span title={item[lang]}>
                          {item.group}
                          <small>
                            {item.dependencies.length
                              ? tr("Requer ", "Requires ") +
                                item.dependencies
                                  .map((x) => index.get(x)!.name)
                                  .join(", ")
                              : item[lang]}
                          </small>
                        </span>
                        <span
                          className={"status-dot state" + (fact?.state ?? 3)}
                        >
                          {fact
                            ? fact.t.presence === "Unknown"
                              ? tr("Falha de leitura", "Read failed")
                              : inventory.states[fact.state]
                            : tr("Aguardando leitura", "Waiting for scan")}
                          {fact?.t.version && (
                            <small>
                              {fact.t.version}
                              {fact.candidate &&
                              fact.candidate !== fact.t.version
                                ? " → " + fact.candidate
                                : ""}
                            </small>
                          )}
                        </span>
                        <span>
                          {fact?.t.download
                            ? (fact.t.download / 1048576).toFixed(1) + " MiB"
                            : "—"}
                        </span>
                      </div>
                    ) : (
                      <div className="extra-info">
                        <span>
                          {item.group} · {item[lang]}
                        </span>
                        <span className="source">
                          {item.origin ??
                            (item.project
                              ? tr("Projeto", "Project")
                              : tr("Ambiente", "Environment"))}
                        </span>
                        {fact && (
                          <span className={"status-dot state" + fact.state}>
                            {inventory.states[fact.state]}
                            <br />
                            {tr("Local", "Local")} {fact.t.version ?? "—"} ·{" "}
                            {tr("Canal", "Channel")} {fact.display ?? "—"}
                            {fact.saved
                              ? tr(" · Em cache", " · Cached")
                              : fact.fallback || fact.referenceOnly
                                ? tr(" · Referência", " · Reference")
                                : ""}
                          </span>
                        )}
                        {item.dependencies.length > 0 && (
                          <span>
                            {tr("Requer ", "Requires ") +
                              item.dependencies
                                .map((x) => index.get(x)!.name)
                                .join(", ")}
                          </span>
                        )}
                        {needed && (
                          <span className="required">
                            {tr("Incluída por ", "Included by ") +
                              roots.join(", ")}
                          </span>
                        )}
                      </div>
                    )}
                  </label>
                  <button
                    className="favorite"
                    aria-label={tr("Favorita", "Favorite") + " · " + item.name}
                    aria-pressed={starred}
                    title={
                      starred
                        ? tr("Remover das favoritas", "Remove from favorites")
                        : tr("Adicionar às favoritas", "Add to favorites")
                    }
                    onClick={() => toggleFavorite(item.id)}
                  >
                    <Star
                      size={16}
                      fill={starred ? "currentColor" : "none"}
                      aria-hidden="true"
                    />
                  </button>
                </div>
              );
            })}
            {!visible.length && (
              <p className="no-tools" role="status">
                {quick === "favorites" && favorites.size === 0
                  ? tr(
                      "Use a estrela ao lado de uma ferramenta para adicioná-la às favoritas.",
                      "Use the star beside a tool to add it to favorites.",
                    )
                  : t.none}
              </p>
            )}
          </div>
        </div>
      </div>
      <footer className="catalog-bar">
        <button className="link" onClick={back}>
          <ArrowLeft />
          {t.back}
        </button>
        <div className="catalog-total">
          <strong>
            {tr("Seleção", "Selection")} · {chosen.length}
          </strong>
          <span>
            {items.length} {tr("diretas", "direct")} · {deps}{" "}
            {tr("dependências", "dependencies")}
          </span>
        </div>
        <button disabled={!items.length} onClick={clear}>
          {tr("Limpar seleção", "Clear selection")}
        </button>
        <button disabled={!items.length} onClick={save}>
          {tr("Salvar como perfil", "Save as profile")}
        </button>
        {remove && (
          <button
            className="catalog-remove"
            disabled={!items.some((id) => chosen.includes(id))}
            onClick={remove}
          >
            {tr("Desinstalar selecionadas", "Uninstall selected")}
          </button>
        )}
        <button className="primary" disabled={!chosen.length} onClick={review}>
          {t.next} ({chosen.length})<ArrowRight />
        </button>
      </footer>
    </section>
  );
}
