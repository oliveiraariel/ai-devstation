import React, { useEffect, useLayoutEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  ArrowRight,
  ArrowLeft,
  Box,
  Boxes,
  Check,
  ChevronRight,
  CircleHelp,
  ClipboardCheck,
  Command,
  FileCode2,
  GitBranch,
  Globe2,
  Info,
  Layers3,
  Menu,
  Moon,
  Package,
  PanelLeft,
  Search,
  Settings2,
  Sun,
  Terminal,
  Waypoints,
  X,
  Workflow,
  RadioTower,
  BookOpen,
  Server,
  Braces,
  FolderCode,
} from "lucide-react";
import {
  catalog,
  index,
  resolve,
  plans,
  restore,
  styles,
  type Plan,
} from "./plans";
import { Settings, Plus, Monitor, Database } from "lucide-react";
import stack from "./stack.svg";
import mark from "./mark.svg";
import "./style.css";

import { copy } from "./copy";
import "./themes.css";
const nav = [Layers3, Package, ClipboardCheck];
const icons: Record<string, typeof Box> = {
  git: GitBranch,
  python3: Braces,
  venv: FolderCode,
  gh: Terminal,
  node: Box,
  npm: Package,
  gateway: RadioTower,
  adaptive: Workflow,
  skills: BookOpen,
  bridge: Waypoints,
  "control-room": Server,
  openclaw: Command,
};
type Modal = "help" | "settings" | "search" | "menu" | "save";
function read(key: string) {
  try {
    return localStorage.getItem("devstation." + key);
  } catch {
    return null;
  }
}
function ProfileIcon({ index }: { index: number }) {
  if (index === 2) return <Database />;
  if (index === 3) return <Monitor />;
  if (index === 1)
    return (
      <svg
        viewBox="0 0 32 32"
        width="29"
        height="29"
        fill="currentColor"
        aria-hidden="true"
      >
        <path d="M8 4c-7 3-7 12 0 14l3-5-5-2Zm16 0c7 3 7 12 0 14l-3-5 5-2ZM11 12q5-4 10 0c5 5 1 14-5 17-6-3-10-12-5-17Z" />
        <path
          d="m13 11-2-5m8 5 2-5M9 19l-4 3m5 0-3 4m16-7 4 3m-5 0 3 4"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
        />
        <path
          d="M13 15v1m6-1v1"
          stroke="#361923"
          strokeWidth="2.6"
          strokeLinecap="round"
        />
      </svg>
    );
  return index === 0 ? <Terminal size={26} /> : <Boxes size={27} />;
}
function Dialog({
  title,
  close,
  children,
  label,
}: {
  title: string;
  close: () => void;
  children: React.ReactNode;
  label: string;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useLayoutEffect(() => {
    const d = ref.current!;
    const trigger = document.activeElement;
    d.showModal();
    d.querySelector("input")?.focus();
    return () => {
      d.close();
      if (trigger instanceof HTMLElement) trigger.focus();
    };
  }, []);
  return (
    <dialog
      ref={ref}
      aria-labelledby="dialog-title"
      onCancel={close}
      onClick={(e) => {
        if (e.target === ref.current) close();
      }}
    >
      <div className="dialog-body">
        <div className="between">
          <h2 id="dialog-title">{title}</h2>
          <button className="square" onClick={close} aria-label={label}>
            <X />
          </button>
        </div>
        {children}
      </div>
    </dialog>
  );
}
function App() {
  const [lang, setLang] = useState<"pt" | "en">(
    read("lang") === "en" ? "en" : "pt",
  );
  const [light, setLight] = useState(read("theme") === "light");
  const [collapsed, setCollapsed] = useState(read("menu") === "small");
  const [locked, setLocked] = useState(false);
  const [page, setPage] = useState(0);
  const [modal, setModal] = useState<Modal | null>(null);
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("");
  const [reviewed, setReviewed] = useState(false);
  const [selected, select] = useState(0);

  const [custom, setCustom] = useState(() => restore(read("profiles")));
  const profiles = [...plans, ...custom];
  const profile = profiles[selected];
  const [style, setStyle] = useState(() => {
    const n = Number(read("style") ?? 2);
    return Number.isInteger(n) && styles[n] ? n : 2;
  });
  const [items, setItems] = useState(plans[0].items);
  const [category, setCategory] = useState("");
  const [name, setName] = useState("");
  const [desc, setDesc] = useState("");
  const [editing, setEditing] = useState(false);
  const title = useRef<HTMLHeadingElement>(null);
  const t = copy[lang],
    tr = (pt: string, en: string) => (lang === "pt" ? pt : en);
  const chosen = resolve(items);
  const tools = chosen.map((id) => index.get(id)!);
  const deps = chosen.filter((id) => !items.includes(id)).length;
  const pool = [...new Set([...resolve(profile.items), ...chosen])].map((id) =>
    index.get(id)!,
  );
  function update(next: string[]) {
    setItems(next);
    setReviewed(false);
  }
  function toggle(id: string) {
    if (!chosen.includes(id)) {
      update([...items, id]);
      return;
    }
    const next = items.filter((x) => !resolve([x]).includes(id));
    const removed = chosen.filter(
      (x) => x !== id && !resolve(next).includes(x),
    );
    if (
      removed.length &&
      !window.confirm(
        tr("Também sairão da seleção", "Also removed from selection") +
          " — " +
          removed.map((x) => index.get(x)!.name).join(", ") +
          ".",
      )
    )
      return;
    update(next);
  }
  function save(edit: boolean) {
    setEditing(edit);
    setName(edit ? profile.pt : "");
    setDesc(edit ? profile.description : "");
    setModal("save");
  }
  function persist() {
    const plan: Plan = {
      id: editing ? profile.id : "user-" + Date.now(),
      pt: name.trim(),
      en: name.trim(),
      description: desc.trim(),
      english: desc.trim(),
      items,
    };
    const next = editing
      ? custom.map((x) => (x.id === plan.id ? plan : x))
      : [...custom, plan];
    try {
      localStorage.setItem("devstation.profiles", JSON.stringify(next));
    } catch {
      setLocked(true);
    }
    setCustom(next);
    select(plans.length + next.indexOf(plan));
    setModal(null);
    setReviewed(false);
    go(0);
  }
  const normalize = (s: string) =>
    s
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase()
      .trim();

  const match = (term: string) =>
    catalog.filter((x) =>
      normalize(x.name + " " + x[lang] + " " + x.group).includes(
        normalize(term),
      ),
    );
  const forProfile = (group: string) => {
    if (["Base", "IDE"].includes(group)) return true;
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
  const visible =
    page === 2
      ? tools
      : match(filter).filter((x) =>
          category === "related"
            ? forProfile(x.group)
            : category === "chosen"
              ? chosen.includes(x.id)
              : !category || x.group === category,
        );
  useLayoutEffect(() => {
    document.documentElement.className = "s" + style;
  }, [style]);
  useEffect(() => {
    document.documentElement.lang = lang === "pt" ? "pt-BR" : "en";
    document.title = t.pages[page] + " · AI DevStation";
    document.documentElement.dataset.theme = light ? "light" : "dark";
    try {
      for (const [k, v] of Object.entries({
        lang,
        style: String(style),
        theme: light ? "light" : "dark",
        menu: collapsed ? "small" : "large",
      }))
        localStorage.setItem("devstation." + k, v);
    } catch {
      setLocked(true);
    }
  }, [lang, light, collapsed, page, t, style]);
  useEffect(() => {
    function key(e: KeyboardEvent) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        if (!modal) {
          setSearch("");
          setModal("search");
        }
      }
    }
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [modal]);
  function go(next: number, value = "") {
    setPage(next);
    setFilter(value);
    setCategory("");
    setModal(null);
    requestAnimationFrame(() => {
      window.scrollTo(0, 0);
      title.current?.focus({ preventScroll: true });
    });
  }
  const themeButton = (
    <button
      className="square"
      title={light ? t.dark : t.light}
      aria-label={light ? t.dark : t.light}
      onClick={() => setLight(!light)}
    >
      {light ? <Moon /> : <Sun />}
    </button>
  );
  const links = (
    <nav aria-label={t.nav}>
      {nav.map((Icon, i) => (
        <button
          key={i}
          disabled={!profile}
          title={t.pages[i]}
          aria-label={t.pages[i]}
          aria-current={page === i ? "page" : undefined}
          onClick={() => go(i)}
        >
          <Icon />
          <span>{t.pages[i]}</span>
        </button>
      ))}
    </nav>
  );
  const extra = (
    <div className="extra">
      {(
        [
          ["settings", Settings2, t.settings],
          ["help", CircleHelp, t.help],
        ] as const
      ).map(([id, Icon, label]) => (
        <button
          key={id}
          title={label}
          aria-label={label}
          onClick={() => setModal(id)}
        >
          <Icon />
          <span>{label}</span>
        </button>
      ))}
    </div>
  );
  const pages = t.pages
    .map((name, i) => ({ name, i }))
    .filter((x) => normalize(x.name).includes(normalize(search)));
  const matches = match(search);
  return (
    <div className={"shell" + (collapsed ? " collapsed" : "")}>
      <a className="skip" href="#content">
        {t.skip}
      </a>
      <aside>
        <div className="brand">
          <img src={mark} alt="" />
          <strong>AI DevStation</strong>
        </div>
        <div className="nav-title">{t.station}</div>
        {links}
        {extra}
        <div className="version">
          <span>v0.1.0</span>
          <span>{t.preview}</span>
        </div>
      </aside>
      <div className="workspace">
        <header>
          <button
            className="square desktop"
            onClick={() => setCollapsed(!collapsed)}
            aria-expanded={!collapsed}
            aria-label={collapsed ? t.expand : t.collapse}
          >
            <PanelLeft />
          </button>
          <button
            className="square mobile"
            aria-label={t.expand}
            onClick={() => setModal("menu")}
          >
            <Menu />
          </button>
          <div className="crumb">
            <span>{t.station}</span>
            <ChevronRight size={14} />
            <b>{t.pages[page]}</b>
          </div>
          <button
            className="find"
            aria-keyshortcuts="Control+k"
            onClick={() => {
              setSearch("");
              setModal("search");
            }}
          >
            <Search size={16} />
            <span>{t.search}</span>
            <kbd aria-hidden="true">Ctrl K</kbd>
          </button>
          <button
            className="language"
            aria-label={lang === "pt" ? "PT · English" : "EN · Português"}
            onClick={() => setLang(lang === "pt" ? "en" : "pt")}
          >
            <Globe2 size={17} />
            {lang.toUpperCase()}
          </button>
          {themeButton}
        </header>
        <main id="content" tabIndex={-1}>
          {locked && <p role="alert">{t.blocked}</p>}
          <div className={"hero" + (page ? " compact" : "")}>
            {!page && <img src={stack} alt="" />}
            <div>
              <div className="eyebrow">
                <span />
                {t.preview}
              </div>
              <h1 tabIndex={-1} ref={title}>
                {t.titles[page]}
              </h1>
              <p>
                {page === 1
                  ? tr(
                      "Selecione aplicações e configurações manualmente. Limpe a seleção para começar do zero.",
                      "Select tools and settings manually. Clear the selection to start from scratch.",
                    )
                  : page === 2
                    ? tr(
                        "Confira os itens e requisitos antes de prosseguir. Esta prévia não executa instalações.",
                        "Check items and requirements. This preview does not install anything.",
                      )
                    : t.subtitle}
              </p>
            </div>
          </div>
          {page === 0 && (
            <fieldset>
              <legend>{t.choose}</legend>
              <div className="profiles">
                {profiles.map((p, i) => (
                  <label
                    className={
                      "profile p" + i + (i === selected ? " selected" : "")
                    }
                    key={p.id}
                  >
                    <input
                      type="radio"
                      name="profile"
                      checked={i === selected}
                      onChange={() => {
                        select(i);
                        update(p.items);
                      }}
                    />
                    <span className="profile-icon">
                      <ProfileIcon index={i} />
                    </span>
                    <span className="radio">
                      {i === selected && <Check size={14} strokeWidth={3} />}
                    </span>
                    <strong>{p[lang]}</strong>
                    <span className="desc">{tr(p.description, p.english)}</span>
                    <span className="count">
                      <Package size={15} />
                      {resolve(p.items).length} {t.tools}
                    </span>
                  </label>
                ))}
              </div>
              <div className="actions">
                <button
                  className="link"
                  onClick={() => {
                    update([]);
                    go(1);
                  }}
                >
                  <Plus size={16} />
                  {tr("Adicionar perfil", "Add profile")}
                </button>
                <button className="link" onClick={() => update(profile.items)}>
                  {tr("Restaurar seleção", "Reset selection")}
                </button>
                <button
                  className="link"
                  disabled={!items.length}
                  onClick={() => save(false)}
                >
                  {tr("Salvar como novo", "Save as new")}
                </button>
                {selected >= plans.length && (
                  <button
                    className="link"
                    disabled={!items.length}
                    onClick={() => save(true)}
                  >
                    {tr("Editar perfil", "Edit profile")}
                  </button>
                )}
              </div>
            </fieldset>
          )}
          {page === 2 && (
            <section className="summary">
              <h2>
                {reviewed ? (
                  <>
                    <Check />
                    {t.done}
                  </>
                ) : (
                  t.summary
                )}
              </h2>
              <p role="status">{reviewed ? t.saved : t.notice}</p>
              <dl>
                {[
                  [t.count, tools.length],
                  [t.base, tools.length - deps],
                  [t.deps, deps],
                ].map(([k, v]) => (
                  <div key={k}>
                    <dt>{k}</dt>
                    <dd>{v}</dd>
                  </div>
                ))}
              </dl>
            </section>
          )}
          <section className="tools">
            <div className="prep">
              <Settings />
              <div>
                <strong>
                  {tr(
                    "Preparação do sistema · Essencial",
                    "System preparation · Required",
                  )}
                </strong>
                <p>
                  {tr(
                    "Verificar compatibilidade, permissões e dependências antes de instalar. Apenas o necessário para a seleção.",
                    "Check compatibility, permissions and dependencies before installation. Only what your selection requires.",
                  )}
                </p>
                {chosen.length > 0 && (
                  <p>
                    {tr("Requisitos", "Requirements")} ·{" "}
                    {[...new Set(tools.flatMap((t) => t.dependencies))]
                      .map((id) => index.get(id)!.name)
                      .join(", ") ||
                      tr(
                        "Nenhum adicional previsto",
                        "No extra requirements planned",
                      )}
                  </p>
                )}
                {tools.some((x) => x.project) && (
                  <p>
                    {tr(
                      "Frameworks e bibliotecas ficam no diretório do projeto.",
                      "Frameworks and libraries belong in the project directory.",
                    )}
                  </p>
                )}
              </div>
            </div>

            <div className="between">
              <h2>
                {page === 1 ? tr("Seleção", "Selection") : t.includes}
                <span className="badge">{tools.length}</span>
              </h2>
              {page === 0 ? (
                <button className="link" onClick={() => go(1)}>
                  {tr("Catálogo", "Catalog")}
                  <ChevronRight size={16} />
                </button>
              ) : (
                <button className="link" onClick={() => go(0)}>
                  {t.change}
                </button>
              )}
            </div>
            {page === 1 && (
              <>
                <div className="actions">
                  <select
                    aria-label={tr("Categoria", "Category")}
                    value={category}
                    onChange={(e) => setCategory(e.target.value)}
                  >
                    <option value="">
                      {tr("Todas as categorias", "All categories")} (
                      {catalog.length})
                    </option>
                    <option value="chosen">
                      {tr("Somente selecionadas", "Selected only")}
                    </option>
                    {selected < plans.length && (
                      <option value="related">
                        {tr("Opções para ", "Options for ")}
                        {profile[lang]}
                      </option>
                    )}
                    {[...new Set(catalog.map((t) => t.group))]
                      .sort()
                      .map((g) => (
                        <option key={g}>{g}</option>
                      ))}
                  </select>
                  <button className="link" onClick={() => update([])}>
                    {tr("Limpar seleção", "Clear selection")}
                  </button>
                  <button
                    className="link"
                    disabled={!items.length}
                    onClick={() => save(false)}
                  >
                    {tr("Salvar como perfil", "Save as profile")}
                  </button>
                </div>
                <div className="filter">
                  <Search size={18} />
                  <input
                    aria-label={t.filter}
                    placeholder={t.filter}
                    value={filter}
                    onChange={(e) => setFilter(e.target.value)}
                  />
                  {filter && (
                    <button
                      aria-label={t.clear}
                      className="square"
                      onClick={() => setFilter("")}
                    >
                      <X />
                    </button>
                  )}
                </div>
              </>
            )}
            {page === 0 ? (
              <div className="chips" aria-live="polite">
                {pool.map((item) => {
                  const Icon = icons[item.id] ?? Box;
                  return (
                    <label key={item.id}>
                      <span>
                        <input
                          type="checkbox"
                          checked={chosen.includes(item.id)}
                          onChange={() => toggle(item.id)}
                        />
                        <Icon size={17} className={item.id} />
                        {item.name}
                      </span>
                    </label>
                  );
                })}
              </div>
            ) : (
              <div className="list">
                {visible.map((item) => {
                  const Icon = icons[item.id] ?? Box;
                  return (
                    <div className="tool" key={item.id}>
                      {page === 1 && (
                        <input
                          type="checkbox"
                          aria-label={item.name}
                          checked={chosen.includes(item.id)}
                          onChange={() => toggle(item.id)}
                        />
                      )}
                      <Icon className={item.id} />
                      <div>
                        <strong>{item.name}</strong>
                        <p>
                          {item.group} · {item[lang]}
                          {item.dependencies.length
                            ? " · " +
                              tr("Requer ", "Requires ") +
                              item.dependencies
                                .map((x) => index.get(x)!.name)
                                .join(", ")
                            : ""}
                        </p>
                      </div>
                      <small>
                        {chosen.includes(item.id) && !items.includes(item.id)
                          ? t.dependency
                          : item.project
                            ? tr("Projeto", "Project")
                            : tr("Ambiente", "Environment")}
                      </small>
                    </div>
                  );
                })}
                {!visible.length && <p role="status">{t.none}</p>}
              </div>
            )}
          </section>
          <footer>
            {page === 0 ? (
              <div>
                <Info size={17} />
                {t.notice}
              </div>
            ) : (
              <button className="link" onClick={() => go(page - 1)}>
                <ArrowLeft size={17} />
                {t.back}
              </button>
            )}
            {page !== 2 ? (
              <button
                disabled={!items.length}
                className="primary"
                onClick={() => go(2)}
              >
                {t.next}
                <ArrowRight size={18} />
              </button>
            ) : reviewed ? (
              <button className="primary" onClick={() => go(0)}>
                {t.change}
              </button>
            ) : (
              <button
                className="primary"
                disabled={!items.length}
                onClick={() => {
                  setReviewed(true);
                  go(2);
                }}
              >
                {t.confirm}
                <Check size={18} />
              </button>
            )}
          </footer>
        </main>
      </div>
      {modal && (
        <Dialog
          key={modal}
          title={
            modal === "save"
              ? tr("Salvar perfil", "Save profile")
              : modal === "menu"
                ? "AI DevStation"
                : t[modal]
          }
          label={t.close}
          close={() => setModal(null)}
        >
          {modal === "save" ? (
            <>
              <label>
                {tr("Nome", "Name")}
                <input
                  className="entry"
                  maxLength={42}
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                />
              </label>
              <label>
                {tr("Descrição", "Description")}
                <input
                  className="entry"
                  maxLength={150}
                  value={desc}
                  onChange={(e) => setDesc(e.target.value)}
                />
              </label>
              <p>
                {tools.length} {t.tools}
              </p>
              <button
                className="primary"
                disabled={
                  !name.trim() ||
                  !desc.trim() ||
                  profiles.some(
                    (p) =>
                      (!editing || profile.id !== p.id) &&
                      [p.pt, p.en].some(
                        (n) => normalize(n) === normalize(name),
                      ),
                  )
                }
                onClick={persist}
              >
                {tr("Salvar", "Save")}
              </button>
            </>
          ) : modal === "menu" ? (
            <>
              {links}
              {extra}
            </>
          ) : modal === "help" ? (
            <>
              <p>{t.guide}</p>
              <p>{t.keys}</p>
              <p>{t.notice}</p>
            </>
          ) : modal === "settings" ? (
            <>
              <div className="setting">
                <label>
                  {tr("Estilo visual", "Visual style")}{" "}
                  <select
                    value={style}
                    onChange={(e) => setStyle(Number(e.target.value))}
                  >
                    {styles.map((n, i) => (
                      <option key={n} value={i}>
                        {n}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
              <div className="setting">
                {t.theme}
                <button className="link" onClick={() => setLight(!light)}>
                  {light ? t.light : t.dark}
                </button>
              </div>
              <div className="setting">
                {t.language}
                <button
                  className="link"
                  onClick={() => setLang(lang === "en" ? "pt" : "en")}
                >
                  {lang === "pt" ? "Português" : "English"}
                </button>
              </div>
            </>
          ) : (
            <>
              <div className="filter">
                <Search size={18} />
                <input
                  aria-label={t.search}
                  placeholder={t.search}
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                />
              </div>
              <nav aria-label={t.search}>
                {pages.map((x) => (
                  <button key={x.i} disabled={!profile} onClick={() => go(x.i)}>
                    <Layers3 />
                    {x.name}
                  </button>
                ))}
                {matches.map((x) => (
                  <button key={x.id} onClick={() => go(1, x.name)}>
                    <FileCode2 />
                    {x.name}
                  </button>
                ))}
              </nav>
              {!pages.length && !matches.length && (
                <p role="status">{t.none}</p>
              )}
            </>
          )}
        </Dialog>
      )}
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
