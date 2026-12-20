import { Batch, requestStop } from "./batch";
import { Environment } from "./environment";
import { Editor } from "./editor";
import type { Entry } from "./recovery";
import { Roadmap } from "./roadmap";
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
  terminalPlan,
  type Plan,
} from "./plans";
import { Settings, Plus, Monitor, Database } from "lucide-react";
import stack from "./stack.svg";
import mark from "./mark.svg";
import "./style.css";

import { copy } from "./copy";
import "./themes.css";
import "./catalog.css";
import "./compact.css";
import { useZoom } from "./zoom";
import { Overview, useInventory } from "./overview";
import "./classic.css";
import { Welcome } from "./welcome";
const nav = [Layers3, Package, ClipboardCheck, Monitor];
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
type Modal =
  "help" | "settings" | "search" | "menu" | "save" | "selection" | "install";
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
  installation = false,
  hidden = false,
  locked = false,
  title,
  close,
  children,
  label,
}: {
  installation?: boolean;
  hidden?: boolean;

  title: string;
  close: () => void;
  locked?: boolean;
  children: React.ReactNode;
  label: string;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useLayoutEffect(() => {
    if (hidden) return;
    const d = ref.current!;
    const trigger = document.activeElement;
    d.showModal();
    function clamp() {
      if (!installation || !d.style.left) return;
      const z = d.getBoundingClientRect().width / d.offsetWidth || 1;
      d.style.left =
        Math.max(
          0,
          Math.min(parseFloat(d.style.left), innerWidth / z - d.offsetWidth),
        ) + "px";
      d.style.top =
        Math.max(
          0,
          Math.min(parseFloat(d.style.top), innerHeight / z - d.offsetHeight),
        ) + "px";
    }
    clamp();
    const observer = new ResizeObserver(clamp);
    observer.observe(d);
    window.addEventListener("resize", clamp);
    d.querySelector("input")?.focus();
    return () => {
      observer.disconnect();
      window.removeEventListener("resize", clamp);
      d.close();
      if (trigger instanceof HTMLElement) trigger.focus();
    };
  }, [hidden]);
  function drag(e: React.PointerEvent, resize = false) {
    if (
      !installation ||
      e.button !== 0 ||
      (!resize && (e.target as Element).closest("button,.zoom"))
    )
      return;
    const d = ref.current!,
      handle = e.currentTarget as HTMLElement,
      b = d.getBoundingClientRect();
    const z = b.width / d.offsetWidth || 1,
      x = e.clientX,
      y = e.clientY;
    e.preventDefault();
    handle.setPointerCapture(e.pointerId);
    Object.assign(d.style, {
      margin: "0",
      left: b.left / z + "px",
      top: b.top / z + "px",
    });
    handle.onpointermove = (m) => {
      if (resize) {
        d.style.width =
          Math.min(innerWidth - b.left, b.width + m.clientX - x) / z + "px";
        d.style.height =
          Math.min(innerHeight - b.top, b.height + m.clientY - y) / z + "px";
      } else {
        d.style.left =
          Math.max(0, Math.min(innerWidth - b.width, b.left + m.clientX - x)) /
            z +
          "px";
        d.style.top =
          Math.max(0, Math.min(innerHeight - b.height, b.top + m.clientY - y)) /
            z +
          "px";
      }
    };
    handle.onlostpointercapture = () => {
      handle.onpointermove = null;
    };
  }
  const titleId = installation ? "install-title" : "dialog-title";
  return (
    <dialog
      className={installation ? "install-window" : ""}
      ref={ref}
      aria-labelledby={titleId}
      onCancel={(e) => {
        e.preventDefault();
        close();
      }}
      onClick={(e) => {
        if (!installation && e.target === ref.current) close();
      }}
    >
      <div className="dialog-body">
        <div className="between dialog-head" onPointerDown={(e) => drag(e)}>
          <h2 id={titleId}>{title}</h2>
          <button
            disabled={locked}
            className="square"
            onClick={close}
            aria-label={label}
          >
            <X />
          </button>
        </div>
        {children}
      </div>
      {installation && (
        <div className="grip" onPointerDown={(e) => drag(e, true)} />
      )}
    </dialog>
  );
}
function App() {
  const [lang, setLang] = useState<"pt" | "en">(
    read("lang") === "en" ? "en" : "pt",
  );
  const zoom = useZoom(lang === "pt");
  const [terminalLinks,setTerminalLinks]=useState(read("terminalLinks")==="on");
  const [shortcuts, setShortcuts] = useState(read("shortcuts") !== "off");
  const [light, setLight] = useState(read("theme") === "light");
  const [collapsed, setCollapsed] = useState(read("menu") === "small");
  const [locked, setLocked] = useState(false);
  const [page, setPage] = useState(3);
  const [modal, setModal] = useState<Modal | null>(null);
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("");
  const [entries, setEntries] = useState<Entry[]>([]);
  const [success, setSuccess] = useState<{
    version: string;
    existing: boolean;
  } | null>(null);
  const [direct, setDirect] = useState<{
    ids: string[];
    action: string;
  } | null>(null);
  const [remove, setRemove] = useState(false);
  const [editorBusy, setEditorBusy] = useState(false);
  const [reviewed, setReviewed] = useState(false);
  const [selected, select] = useState(0);

  const [custom, setCustom] = useState(() => restore(read("profiles")));
  const profiles = [
    ...plans.map((p) => custom.find((x) => x.id === p.id) ?? p),
    ...custom.filter((x) => x.id.startsWith("user-")),
  ];
  const profile = profiles[selected];
  const [style, setStyle] = useState(() => {
    const n = Number(read("style") ?? 6);
    if (n === 2 && !read("styleVersion")) return 6;
    return Number.isInteger(n) && styles[n] ? n : 6;
  });
  const [profileItems, setProfileItems] = useState(profiles[0].items);
  const [singleItems, setSingleItems] = useState<string[]>([]);
  const [standalone, setStandalone] = useState(false);
  const [profileExcluded, setProfileExcluded] = useState<string[]>([]);
  const [singleExcluded, setSingleExcluded] = useState<string[]>([]);
  const excluded = standalone ? singleExcluded : profileExcluded;
  const setExcluded = standalone ? setSingleExcluded : setProfileExcluded;
  const [draftExcluded, setDraftExcluded] = useState<string[]>([]);
  const items = standalone ? singleItems : profileItems;
  const setItems = standalone ? setSingleItems : setProfileItems;
  const views = [
    "compact",
    "medium",
    "large",
    "details",
    "smallIcons",
    "mediumIcons",
    "largeIcons",
    "cards",
  ];
  const orders = ["az", "za", "group", "status", "small", "big"];
  const [view, setView] = useState(
    () => views.find((v) => v === read("view")) ?? "compact",
  );
  const [order, setOrder] = useState(
    () => orders.find((v) => v === read("order")) ?? "az",
  );
  const [category, setCategory] = useState("");
  const [name, setName] = useState("");
  const [desc, setDesc] = useState("");
  const [editing, setEditing] = useState<Plan | null>(null);
  const [draft, setDraft] = useState<string[]>([]);
  const [query, setQuery] = useState("");
  const [only, setOnly] = useState(false);
  const picked = resolve(draft, draftExcluded);
  const factory = plans.find((p) => p.id === editing?.id);
  const temporary = modal === "selection";
  const modified =
    !standalone &&
    (excluded.length > 0 || items.length !== profile.items.length ||
      items.some((id) => !profile.items.includes(id)));

  const title = useRef<HTMLHeadingElement>(null);
  const t = copy[lang],
    tr = (pt: string, en: string) => (lang === "pt" ? pt : en);
  const editorOnly = items.length === 1 && items[0] === "code";
  const native = "__TAURI__" in window;
  const [summary, setSummary] = useState("");
  const [refreshingManager, setRefreshingManager] = useState(false);
  const [managerNote, setManagerNote] = useState("");

  const notice =
    "__TAURI__" in window
      ? tr(
          "Confira as dependências e autorize a instalação na revisão.",
          "Review dependencies and approve installation in the next step.",
        )
      : t.notice;
  const chosen = resolve(items, excluded);
  const [job, setJob] = useState<{
    ids: string[];
    excluded: string[];
    jobId: string;
    profile: string;
    terminalLinks: boolean;
    shortcuts: boolean;
    direct: boolean;
    action: string;
    remove: boolean;
  } | null>(null);
  const [background, setBackground] = useState(false),
    [ask, setAsk] = useState(false),
    [activity, setActivity] = useState(""),
    [ended, setEnded] = useState(""),
    [stopping, setStopping] = useState(false),
    [stopError, setStopError] = useState(false);
  const stop = useRef(false),
    away = useRef(false);
  function restoreWindow() {
    setBackground(false);
    away.current = false;
  }
  function closeJob() {
    setJob(null);
    setAsk(false);
    setStopping(false);
    setStopError(false);
    restoreWindow();
  }
  useLayoutEffect(() => {
    if (!native || modal !== "install") return;
    if (!job) {
      stop.current = false;
      setActivity("");
      setEnded("");
      const jobId = Array.from(
        crypto.getRandomValues(new Uint8Array(16)),
        (v) => v.toString(16).padStart(2, "0"),
      ).join("");
      setJob({
        jobId,
        terminalLinks, shortcuts,
        ids: direct?.ids ?? (remove ? (standalone ? chosen.filter(id => items.includes(id)) : resolve(profile.items)) : chosen),
        excluded: remove || direct ? [] : excluded.filter(id => chosen.some(k => index.get(k)?.dependencies.includes(id))),
        action:
          direct?.action === "remove"
            ? "install"
            : (direct?.action ?? "install"),
        direct: !!direct,
        remove,
        profile: direct || standalone ? "single" : profile.id,
      });
    }
    restoreWindow();
    setModal(null);
  }, [modal]);
  useEffect(() => {
    if (!editorBusy) {
      setAsk(false);
      if (stopping) {
        closeJob();
        setEnded(
          tr(
            "Operação encerrada. Confira o histórico.",
            "Operation stopped. Check history.",
          ),
        );
      }
    }
  }, [editorBusy, stopping]);
  const inventory = useInventory(lang, chosen);
  // Once per release/user. Failure never blocks the overview or marks onboarding complete.
  const [firstOpen, setFirstOpen] = useState(() => native && read("welcome.2.5") !== "seen");
  const startup = firstOpen && inventory.busy;
  useEffect(() => {
    if (!firstOpen || inventory.busy) return;
    setFirstOpen(false);
    if (!inventory.failed && inventory.data) {
      try { localStorage.setItem("devstation.welcome.2.5", "seen"); } catch { /* session still continues */ }
    }
  }, [firstOpen, inventory.busy, inventory.failed, inventory.data]);
  const scope = standalone
    ? tr("Seleção avulsa", "Individual selection")
    : profile[lang];
  const facts = new Map(inventory.entries.map((row) => [row.t.id, row]));
  const tools = chosen.map((id) => index.get(id)!);
  const deps = chosen.filter((id) => !items.includes(id)).length;
  const pool = [...new Set([...resolve(profile.items), ...chosen, ...excluded])].map((id) =>
    index.get(id)!,
  );
  function update(next: string[], omit: string[] = []) {
    setItems(next);
    setExcluded(omit);
    setReviewed(false);
  }
  const current = items;
  const satisfied=(id:string)=>!items.includes(id) && chosen.includes(id) && !inventory.demo && facts.get(id)?.t.presence==="Present";
  function toggle(id: string, editor = false) {
    const roots = editor ? draft : current;
    const omit = editor ? draftExcluded : excluded;
    const active = resolve(roots, omit);
    const change = (next: string[], exclusions: string[]) => {
      if (editor) { setDraft(next); setDraftExcluded(exclusions); }
      else update(next, exclusions);
    };
    if (!active.includes(id)) {
      change([...new Set([...roots, id])], omit.filter(x => x !== id));
      return;
    }
    // The saved-profile editor keeps its existing dependency-complete contract.
    if (editor && !temporary) {
      const next = roots.filter(x => !resolve([x]).includes(id));
      const removed = active.filter(x => x !== id && !resolve(next).includes(x));
      if (removed.length && !window.confirm(tr("Também sairão da seleção", "Also removed from selection") + " — " + removed.map(x => index.get(x)!.name).join(", ") + ".")) return;
      change(next, []);
      return;
    }
    const remaining = active.filter(x => x !== id);
    const consumers = remaining.filter(x => resolve([x]).includes(id));
    if (consumers.length && !window.confirm(
      tr("Sem esta ferramenta, os seguintes itens podem não funcionar corretamente: ", "Without this tool, the following items may not work correctly: ") +
      consumers.map(x => index.get(x)!.name).join(", ") + ".\n\n" +
      tr("O APT ainda poderá instalar dependências obrigatórias. Continuar sem esta ferramenta na seleção?", "APT may still install mandatory package dependencies. Continue without this item in the selection?")
    )) return;
    const next = roots.filter(x => x !== id);
    const exclusions = page === 2 || temporary || consumers.length ? [...new Set([...omit, id])] : omit.filter(x => x !== id);
    // Keep every other row in the review, even when a removed root introduced it.
    if (page === 2 || temporary) {
      const covered = resolve(next, exclusions);
      for (const other of remaining) if (!covered.includes(other)) next.push(other);
    }
    change(next, exclusions);
  }
  function edit(
    plan: Plan | null = null,
    initial: string[] = [],
    selectionOnly = false,
  ) {
    setEditing(plan);
    setName(plan?.[lang] ?? "");
    setDesc(plan ? tr(plan.description, plan.english) : "");
    setDraft(plan?.items ?? initial);
    setDraftExcluded(selectionOnly ? excluded : []);
    setQuery("");
    setOnly(false);
    setModal(selectionOnly ? "selection" : "save");
  }
  function persist() {
    const nameText = name.trim(),
      description = desc.trim();
    const originalName = editing && nameText === editing[lang];
    const originalDescription =
      editing && description === tr(editing.description, editing.english);
    const plan: Plan = {
      id: editing?.id ?? "user-" + Date.now(),
      pt: originalName ? editing.pt : nameText,
      en: originalName ? editing.en : nameText,
      description: originalDescription ? editing.description : description,
      english: originalDescription ? editing.english : description,
      items: draft,
    };
    const restored =
      factory &&
      factory.pt === plan.pt &&
      factory.en === plan.en &&
      factory.description === plan.description &&
      factory.english === plan.english &&
      JSON.stringify(factory.items) === JSON.stringify(plan.items);
    const next = restored
      ? custom.filter((x) => x.id !== plan.id)
      : custom.some((x) => x.id === plan.id)
        ? custom.map((x) => (x.id === plan.id ? plan : x))
        : [...custom, plan];
    try {
      localStorage.setItem("devstation.profiles", JSON.stringify(next));
    } catch {
      setLocked(true);
    }
    setCustom(next);
    select(
      editing
        ? profiles.findIndex((p) => p.id === editing.id)
        : profiles.length,
    );
    setProfileItems(draft);
    setProfileExcluded([]);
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

  const duplicate = [...profiles, ...plans].some(
    (p) =>
      editing?.id !== p.id &&
      [p.pt, p.en].some((n) => normalize(n) === normalize(name)),
  );
  const match = (term: string) =>
    catalog.filter((x) =>
      normalize(x.name + " " + x[lang] + " " + x.group).includes(
        normalize(term),
      ),
    );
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
  useEffect(() => {
    if (!success) return;
    const id = requestAnimationFrame(() => {
      const row = document.querySelector<HTMLElement>(
        '[data-tool="code"] summary',
      );
      row?.focus({ preventScroll: true });
      row?.scrollIntoView({ block: "center" });
    });
    return () => cancelAnimationFrame(id);
  }, [success, inventory.entries.length]);
  const visible =
    page === 2
      ? [...new Set([...resolve(items), ...excluded])].map(id => index.get(id)!)
      : match(filter).filter((x) =>
          category === "system"
            ? !x.project
            : category === "project"
              ? x.project
              : category === "observed"
                ? facts.has(x.id)
                : category === "related"
                  ? forProfile(x.group)
                  : category === "chosen"
                    ? chosen.includes(x.id)
                    : !category || x.group === category,
        );
  if (page === 1) {
    const cmp = new Intl.Collator(lang, { numeric: true, sensitivity: "base" });
    visible.sort((a, b) => {
      const name = cmp.compare(a.name, b.name),
        fa = facts.get(a.id),
        fb = facts.get(b.id);
      if (order === "group") return cmp.compare(a.group, b.group) || name;
      if (order === "status")
        return (fa?.state ?? 9) - (fb?.state ?? 9) || name;
      if (order === "small" || order === "big") {
        const x = fa?.t.download,
          y = fb?.t.download;
        if (x == null || y == null)
          return Number(x == null) - Number(y == null) || name;
        return (order === "small" ? x - y : y - x) || name;
      }
      return order === "za" ? -name : name;
    });
  }
  useLayoutEffect(() => {
    document.documentElement.className = startup ? "s0" : "s" + style;
  }, [style, startup]);
  useEffect(() => {
    document.documentElement.lang = lang === "pt" ? "pt-BR" : "en";
    document.title = t.pages[page] + " · Devstation (Beta 2.5)";
    document.documentElement.dataset.theme = light ? "light" : "dark";
    try {
      for (const [k, v] of Object.entries({
        lang,
        view,
        order,
        style: String(style),
        styleVersion: "1.3",
        terminalLinks: terminalLinks?"on":"off",
        shortcuts: shortcuts ? "on" : "off",
        theme: light ? "light" : "dark",
        menu: collapsed ? "small" : "large",
      }))
        localStorage.setItem("devstation." + k, v);
    } catch {
      setLocked(true);
    }
  }, [terminalLinks, shortcuts, lang, light, collapsed, page, t, style, view, order]);
  useEffect(() => {
    function key(e: KeyboardEvent) {
      if (!startup && (e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        if (!modal && (!job || background)) {
          setSearch("");
          setModal("search");
        }
      }
    }
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [modal, job, background, startup]);
  function go(next: number, value = "", separate = next === 1) {
    if (next === 0 || next === 1) {
      const target = next === 1 && separate;
      if (target !== standalone) setReviewed(false);
      setStandalone(target);
    }
    setSummary("");
    setSuccess(null);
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
      {[3, 0, 1, 2].map((i) => {
        const Icon = nav[i];
        return (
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
        );
      })}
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
  const simulation = modal === "install" && (
    <Roadmap
      journal={{
        entries,
        append: (entry) => setEntries((old) => [...old, entry].slice(-300)),
      }}
      tools={tools}
      icons={icons}
      tr={tr}
      back={() => go(0)}
    />
  );
  if (startup) return <Welcome lang={lang} stage={inventory.scanStage} />;
  return (
    <div className={"shell" + (collapsed ? " collapsed" : "")}>
      <a className="skip" href="#content">
        {t.skip}
      </a>
      <aside>
        <div className="brand">
          <img src={mark} alt="" />
          <strong>Devstation</strong>
        </div>
        <div className="nav-title">{t.station}</div>
        {links}
        {extra}
        <div className="version">
          <span>{native ? "Beta 2.5" : t.preview}</span>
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
          {zoom}
        </header>
        <main data-page={page} id="content" tabIndex={-1}>
          {locked && <p role="alert">{t.blocked}</p>}
          <div className={"hero" + (page ? " compact" : "")}>
            {!page && <img src={stack} alt="" />}
            <div>
              <div className="eyebrow" data-step={page === 3 ? 1 : page + 2}>
                <span />
                {native ? "Beta 2.5" : t.preview}
              </div>
              <h1 tabIndex={-1} ref={title}>
                {t.titles[page]}
              </h1>
              <p>
                {page === 3
                  ? tr(
                      "Inventário do ambiente de desenvolvimento",
                      "Development environment inventory",
                    )
                  : page === 1
                    ? tr(
                        "Escolha uma ou mais ferramentas. A seleção avulsa fica separada do perfil.",
                        "Select one or more tools. Individual selections are kept separate from your profile.",
                      )
                    : page === 2
                      ? native
                        ? tr(
                            "Confira as ferramentas. A verificação começa ao clicar em Instalar.",
                            "Review the tools. Checks start when you click Install.",
                          )
                        : tr(
                            "Confira os itens e requisitos antes de prosseguir. Esta prévia não executa instalações.",
                            "Check items and requirements. This preview does not install anything.",
                          )
                      : t.subtitle}
              </p>
            </div>
          </div>
          <div hidden={page !== 3}>
            {summary && (
              <div role="status" className="result-notice">
                {summary}{" "}
                <button
                  className="link"
                  onClick={() => {
                    const b = document.querySelector<HTMLButtonElement>(
                      ".local-history button",
                    );
                    b?.click();
                    b?.focus();
                    b?.scrollIntoView({ block: "center" });
                  }}
                >
                  {tr("Ver histórico", "View history")}
                </button>
              </div>
            )}
            {success && (
              <div className="result-notice" role="status">
                VS Code {success.version} ·{" "}
                {success.existing
                  ? tr(
                      "Verificado sem reinstalar",
                      "Verified without reinstalling",
                    )
                  : tr("Instalado e verificado", "Installed and verified")}{" "}
                <button
                  className="link"
                  onClick={() => {
                    const b = document.querySelector<HTMLButtonElement>(
                      ".local-history button",
                    );
                    b?.click();
                    b?.focus();
                    b?.scrollIntoView({ block: "center" });
                  }}
                >
                  {tr("Ver histórico", "View history")}
                </button>
              </div>
            )}
            <Overview
              inventory={inventory}
              manage={(ids, action) => {
                if (action === "install") {
                  setSingleItems(ids);
                  setSingleExcluded([]);
                  setStandalone(true);
                  setReviewed(false);
                  go(2);
                  return;
                }
                setDirect({ ids, action });
                setRemove(action === "remove");
                setModal("install");
              }}
              profile={scope}
              start={() => go(0)}
            />
          </div>
          {page !== 3 && (
            <>
              {page === 0 && (
                <fieldset>
                  <legend>{t.choose}</legend>
                  <div className="profiles">
                    {profiles.map((p, i) => (
                      <div className="profile-box" key={p.id}>
                        <label
                          className={
                            "profile p" +
                            i +
                            (i === selected ? " selected" : "")
                          }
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
                            {i === selected && (
                              <Check size={14} strokeWidth={3} />
                            )}
                          </span>
                          <strong>{p[lang]}</strong>
                          <span className="desc">
                            {tr(p.description, p.english)}
                          </span>
                          <span className="count">
                            <Package size={15} />
                            {resolve(p.items).length} {t.tools}
                          </span>
                        </label>
                        <button
                          className="edit-profile link"
                          aria-label={
                            tr("Editar perfil", "Edit profile") +
                            " · " +
                            p[lang]
                          }
                          onClick={() => edit(p)}
                        >
                          <Settings2 size={15} />
                          {tr("Editar perfil", "Edit profile")}
                        </button>
                      </div>
                    ))}
                  </div>
                  <div className="actions">
                    <button className="link" onClick={() => edit()}>
                      <Plus size={16} />
                      {tr("Adicionar perfil", "Add profile")}
                    </button>
                    <button
                      className="link"
                      onClick={() => update(profile.items)}
                    >
                      {tr("Restaurar seleção", "Reset selection")}
                    </button>
                    <button
                      className="link"
                      disabled={!items.length}
                      onClick={() => edit(null, items)}
                    >
                      {tr("Salvar como novo", "Save as new")}
                    </button>
                    {native && <button className="link profile-remove" onClick={() => {
                      setDirect(null); setRemove(true); setModal("install");
                    }}>{tr("Desinstalar perfil", "Uninstall profile")}</button>}
                    <button
                      className="primary review-top"
                      disabled={!items.length}
                      onClick={() => go(2)}
                    >
                      {t.next}
                      <ArrowRight size={18} />
                    </button>
                  </div>
                </fieldset>
              )}
              {page === 2 && (
                <section className="summary">
                  {excluded.length > 0 && <p role="alert" className="excluded-note">{tr("Itens desmarcados ficam fora deste plano. As ferramentas selecionadas podem não funcionar sem suas dependências. O APT ainda resolve requisitos obrigatórios de pacotes.", "Unchecked items are excluded from this plan. Selected tools may not work without dependencies. APT still resolves mandatory package requirements.")}</p>}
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
                  <p role="status">
                    {!native && (
                      <strong>
                        {tr("Somente simulação · ", "Simulation only · ")}
                      </strong>
                    )}
                    {native ? notice : reviewed ? t.saved : t.notice}
                  </p>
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
                  {items.length > 0 && !excluded.length && (
                    <details className="terminal-plan">
                      <summary>
                        {tr(
                          "Consultar roteiro no terminal",
                          "View roadmap in terminal",
                        )}
                      </summary>
                      <p>
                        {tr(
                          "Com o Devstation instalado, execute este comando no terminal Linux para conferir a ordem das etapas. Ele não altera o sistema.",
                          "With Devstation installed, run this command in your Linux terminal to check step order. It makes no system changes.",
                        )}
                      </p>
                      <textarea
                        readOnly
                        rows={3}
                        aria-label={tr(
                          "Comando de consulta",
                          "Read-only command",
                        )}
                        value={terminalPlan(items, lang)}
                        onFocus={(e) => e.currentTarget.select()}
                        onClick={(e) => e.currentTarget.select()}
                      />
                    </details>
                  )}
                </section>
              )}
              <section className="tools">
                <div className="prep">
                  <Settings />
                  <div>
                    <strong>
                      {tr("Preparação do sistema", "System preparation")} ·{" "}
                      {scope}
                    </strong>
                    <p>
                      {tr(
                        "Verificar compatibilidade, permissões e dependências antes de instalar. Apenas o necessário para a seleção.",
                        "Check compatibility, permissions and dependencies before installation. Only what your selection requires.",
                      )}
                    </p>
                    {modified && (
                      <p role="status">
                        {tr(
                          "Seleção personalizada para esta instalação. O perfil salvo permanece igual.",
                          "Custom selection for this installation. The saved profile is unchanged.",
                        )}
                      </p>
                    )}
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
                    {chosen.length > 0 && (
                      <Environment
                        key={scope}
                        tr={tr}
                        ids={chosen}
                        checks={inventory.data?.environment}
                      />
                    )}
                  </div>
                </div>

                <div className="between">
                  <h2>
                    {page === 1 ? tr("Seleção", "Selection") : t.includes}
                    <span className="badge">{tools.length}</span>
                  </h2>
                  {page === 0 ? (
                    <button className="link" onClick={() => go(1, "", false)}>
                      {tr("Catálogo", "Catalog")}
                      <ChevronRight size={16} />
                    </button>
                  ) : (
                    <button className="link" onClick={() => go(0)}>
                      {t.change}
                    </button>
                  )}
                </div>
                {page === 2 && modified && (
                  <div className="actions">
                    {modified && (
                      <button
                        className="link"
                        onClick={() => update(profile.items)}
                      >
                        {tr("Restaurar seleção", "Reset selection")}
                      </button>
                    )}
                  </div>
                )}
                {page === 1 && (
                  <>
                    <div className="mode">
                      {[true, false].map((m) => (
                        <button
                          type="button"
                          key={String(m)}
                          aria-pressed={standalone === m}
                          onClick={() => {
                            setStandalone(m);
                            setReviewed(false);
                            setCategory("");
                            setFilter("");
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
                          {tr(
                            "Com leitura de inventário",
                            "Inventory supported",
                          )}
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
                        onClick={() => edit(null, items)}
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
                              checked={chosen.includes(item.id) && !satisfied(item.id)} disabled={satisfied(item.id)} title={satisfied(item.id)?tr("Dependência já instalada. Será verificada sem reinstalar.","Installed dependency. Will check without reinstalling."):undefined}
                              onChange={() => toggle(item.id)}
                            />
                            <Icon size={17} className={item.id} />
                            {item.name}
                            {!inventory.demo && facts.has(item.id) && (
                              <small aria-hidden="true">
                                {" "}
                                ·{" "}
                                {facts.get(item.id)?.t.presence === "Present"
                                  ? satisfied(item.id)?tr("Dependência instalada · verificar","Installed dependency · check"):tr("Já instalada", "Already installed")
                                  : facts.get(item.id)?.t.presence ===
                                      "AbsentInScope"
                                    ? tr("Não encontrada", "Not found")
                                    : tr("A conferir", "Check needed")}
                              </small>
                            )}
                          </span>
                        </label>
                      );
                    })}
                  </div>
                ) : (
                  <>
                    {" "}
                    {page === 1 && (
                      <div className="display-options">
                        <label>
                          {tr("Exibir", "View")}{" "}
                          <select
                            value={view}
                            onChange={(e) => setView(e.target.value)}
                          >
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
                      </div>
                    )}
                    <div
                      data-view={view}
                      className={page === 1 ? "list tool-grid" : "list"}
                    >
                      {page === 1 && (
                        <div className="catalog-bar">
                          <div>
                            <strong>
                              {visible.length} / {catalog.length}{" "}
                              {tr("opções", "options")}
                            </strong>
                            <p>
                              {items.length} {tr("diretas", "direct")} · {deps}{" "}
                              {tr("dependências", "dependencies")}
                            </p>
                          </div>
                          {native && standalone && <button className="link catalog-remove" disabled={!items.some(id => chosen.includes(id))} onClick={() => {
                            setDirect({ids:items.filter(id => chosen.includes(id)), action:"remove"}); setRemove(true); setModal("install");
                          }}>{tr("Desinstalar selecionadas", "Uninstall selected")}</button>}
                          <button
                            className="primary"
                            disabled={!chosen.length}
                            onClick={() => go(2)}
                          >
                            {t.next} ({chosen.length})
                          </button>
                        </div>
                      )}
                      {page === 1 && (
                        <p className="catalog-hint">
                          {inventory.demo
                            ? tr(
                                "Versões ilustrativas. ",
                                "Illustrative versions. ",
                              )
                            : ""}
                          {tr(
                            "Selecione uma ferramenta para incluir seus requisitos. Confira a modalidade na revisão.",
                            "Select a tool to include its requirements. Check the method during review.",
                          )}
                        </p>
                      )}
                      {page === 1 && view === "details" && (
                        <div className="sort-head">
                          {[
                            ["az", "za", tr("Nome", "Name")],
                            ["group", "group", tr("Categoria", "Category")],
                            ["status", "status", tr("Situação", "Status")],
                            [
                              "small",
                              "big",
                              tr("Download APT", "APT download"),
                            ],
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
                        const Icon =
                          icons[item.id] ??
                          (item.group.includes("SQL")
                            ? Database
                            : item.group === "IDE"
                              ? Monitor
                              : item.group === "DevOps"
                                ? Server
                                : item.group === "API"
                                  ? Globe2
                                  : item.project
                                    ? Braces
                                    : Package);
                        const fact = facts.get(item.id);
                        const needed =
                          chosen.includes(item.id) && !items.includes(item.id);
                        const roots = needed
                          ? items
                              .filter((id) => resolve([id]).includes(item.id))
                              .map((id) => index.get(id)!.name)
                          : [];
                        if (page === 1)
                          return (
                            <label
                              className={
                                "tool card" +
                                (chosen.includes(item.id) ? " picked" : "")
                              }
                              key={item.id}
                            >
                              <div className="card-top">
                                <Icon size={20} />
                                <strong>{item.name}</strong>
                                <input
                                  type="checkbox"
                                  aria-label={item.name}
                                  checked={chosen.includes(item.id) && !satisfied(item.id)} disabled={satisfied(item.id)} title={satisfied(item.id)?tr("Dependência já instalada. Será verificada sem reinstalar.","Installed dependency. Will check without reinstalling."):undefined}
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
                                    className={
                                      "status-dot state" + (fact?.state ?? 3)
                                    }
                                  >
                                    {fact
                                      ? fact.t.presence === "Unknown"
                                        ? tr("Falha de leitura", "Read failed")
                                        : inventory.states[fact.state]
                                      : tr(
                                          "Aguardando leitura",
                                          "Waiting for scan",
                                        )}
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
                                      ? (fact.t.download / 1048576).toFixed(1) +
                                        " MiB"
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
                                    <span
                                      className={
                                        "status-dot state" + fact.state
                                      }
                                    >
                                      {inventory.states[fact.state]}
                                      <br />
                                      {tr("Local", "Local")}{" "}
                                      {fact.t.version ?? "—"} ·{" "}
                                      {tr("Canal", "Channel")}{" "}
                                      {fact.display ?? "—"}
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
                          );
                        return (
                          <div className={"tool" + (!chosen.includes(item.id) ? " excluded-tool" : "")} key={item.id}>
                            <input type="checkbox" aria-label={item.name} checked={chosen.includes(item.id)} onChange={() => toggle(item.id)} />
                            <Icon className={item.id} />
                            <div>
                              <strong>{item.name}</strong>
                              <p>
                                {item.group} · {item[lang]}
                                {needed
                                  ? " · " +
                                    tr("Incluída por ", "Included by ") +
                                    roots.join(", ")
                                  : ""}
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
                              {!chosen.includes(item.id) ? tr("Fora da seleção", "Excluded") : chosen.includes(item.id) &&
                              !items.includes(item.id)
                                ? satisfied(item.id)?tr("Já instalada · verificar","Installed · check"):t.dependency
                                : item.project
                                  ? tr("Projeto", "Project")
                                  : tr("Ambiente", "Environment")}
                            </small>
                          </div>
                        );
                      })}
                      {!visible.length && <p role="status">{t.none}</p>}
                    </div>
                  </>
                )}
              </section>
              <footer>
                {page === 2 && (
                  <button
                    className="link adjust"
                    onClick={() => edit(null, items, true)}
                  >
                    {tr("Editar seleção", "Edit selection")}
                  </button>
                )}
                {page === 0 ? (
                  <div>
                    <Info size={17} />
                    {notice}
                  </div>
                ) : (
                  <button
                    className="link"
                    onClick={() => go(page - 1, "", standalone)}
                  >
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
                ) : reviewed || native ? (
                  <>
                    {native && (!standalone || items.some(id => chosen.includes(id))) && (
                      <button
                        className="link remove-action"
                        onClick={() => {
                          setDirect(null);
                          setRemove(true);
                          setModal("install");
                        }}
                      >
                        {standalone
                          ? tr("Desinstalar", "Uninstall")
                          : tr("Desinstalar perfil", "Uninstall profile")}
                      </button>
                    )}
                    <button
                      className="primary start"
                      disabled={!chosen.length}
                      onClick={() => {
                        setDirect(null);
                        setRemove(false);
                        setModal("install");
                      }}
                    >
                      {native
                        ? tr("Instalar", "Install")
                        : tr("Abrir simulação", "Open simulation")}
                    </button>
                  </>
                ) : (
                  <button
                    className="primary"
                    disabled={!items.length}
                    onClick={() => {
                      setReviewed(true);
                      requestAnimationFrame(() =>
                        document
                          .querySelector<HTMLButtonElement>(".start")
                          ?.focus(),
                      );
                    }}
                  >
                    {native ? tr("Conferir plano", "Review plan") : t.confirm}
                    <Check size={18} />
                  </button>
                )}
              </footer>
            </>
          )}
        </main>
      </div>
      {job && (
        <Dialog
          installation
          hidden={background}

          title={
            job.remove
              ? tr("Desinstalação", "Uninstall")
              : job.action === "update"
                ? tr("Atualizar ferramentas", "Update tools")
                : job.action === "reinstall"
                  ? tr("Reinstalar ferramentas", "Reinstall tools")
                  : tr("Instalação", "Installation")
          }
          label={t.close}
          locked={stopping}
          close={() => {
            if (!stopping) {
              if (editorBusy) setAsk(!ask);
              else closeJob();
            }
          }}
        >
          {ask && (
            <div className="decision" role="alert">
              <strong>
                {tr(
                  "O que deseja fazer com a instalação?",
                  "What should happen to this operation?",
                )}
              </strong>
              <p>
                {tr(
                  "Ao parar, a ferramenta ou o lote APT em andamento será concluído. Os próximos itens não serão iniciados.",
                  "Stopping finishes the current tool or APT transaction and skips subsequent items.",
                )}
              </p>
              {stopError && (
                <p>
                  {tr(
                    "Falha ao solicitar a parada. Tente novamente.",
                    "Could not request stop. Retry.",
                  )}
                </p>
              )}
              <button
                autoFocus
                onClick={() => {
                  away.current = true;
                  setBackground(true);
                  setAsk(false);
                }}
              >
                {tr("Continuar em segundo plano", "Continue in background")}
              </button>
              <button
                onClick={async () => {
                  stop.current = true;
                  setStopping(true);
                  setAsk(false);
                  try {
                    await requestStop(job.jobId);
                  } catch {
                    stop.current = false;
                    setStopping(false);
                    setStopError(true);
                    setAsk(true);
                  }
                }}
              >
                {tr("Parar instalação", "Stop installation")}
              </button>
              <button onClick={() => setAsk(false)}>
                {tr("Voltar", "Back")}
              </button>
            </div>
          )}
          {stopping && (
            <p role="status">
              {tr(
                "Aguardando a etapa atual terminar…",
                "Waiting for the current step to finish…",
              )}
            </p>
          )}
          <div hidden={ask} className="job-body">
            <Batch
              {...job}
              tr={tr}
              busy={editorBusy}
              setBusy={setEditorBusy}
              refresh={inventory.refresh}
              activity={setActivity}
              stop={stop}
              close={closeJob}
              finish={(message) => {
                if (away.current) { setEnded(message); closeJob(); }
                else {
                  go(3);
                  setSummary(message);
                }
              }}
            />
          </div>
        </Dialog>
      )}
      {(background || ended) && (
        <button
          className="activity-strip"
          onClick={() => {
            if (job) restoreWindow();
            else {
              go(3);
              setSummary(ended);
              setEnded("");
            }
          }}
        >
          {ended || activity} ·{" "}
          {job
            ? tr("Mostrar janela", "Show window")
            : tr("Ver resumo", "View summary")}
        </button>
      )}
      {modal && !(native && modal === "install") && (
        <Dialog

          key={modal}
          title={
            temporary
              ? tr("Editar seleção", "Edit selection")
              : modal === "install"
                ? direct?.action === "update"
                  ? tr("Atualizar ferramentas", "Update tools")
                  : direct?.action === "reinstall"
                    ? tr("Reinstalar ferramentas", "Reinstall tools")
                    : remove
                      ? tr("Desinstalação", "Uninstall")
                      : native
                        ? tr("Instalação", "Installation")
                        : tr("Simulação da instalação", "Installation preview")
                : modal === "save"
                  ? editing
                    ? tr("Editar perfil", "Edit profile")
                    : tr("Adicionar perfil", "Add profile")
                  : modal === "menu"
                    ? "Devstation (Beta 2.5)"
                    : t[modal]
          }
          label={t.close}
          locked={editorBusy && !job}
          close={() => {
            if (!editorBusy || job) setModal(null);
          }}
        >
          {modal === "install" ? (
            <>
              {!native && editorOnly && (
                <Editor
                  tr={tr}
                  busy={editorBusy}
                  setBusy={setEditorBusy}
                  success={(version, existing) => {
                    go(3);
                    setSuccess({ version, existing });
                  }}
                  refresh={inventory.refresh}
                />
              )}
              {!native && simulation}
            </>
          ) : modal === "save" || temporary ? (
            <div className="editor">
              {temporary ? (
                <p>
                  {scope} ·{" "}
                  {tr(
                    "Ajuste apenas esta instalação. O perfil salvo não será alterado.",
                    "Change only this installation. The saved profile will stay the same.",
                  )}
                </p>
              ) : (
                <>
                  {factory && (
                    <div className="actions">
                      <button className="link" onClick={() => edit(factory)}>
                        {tr(
                          "Redefinir para o padrão de fábrica",
                          "Reset to factory defaults",
                        )}
                      </button>
                      {editing === factory &&
                        custom.some((x) => x.id === factory.id) && (
                          <p role="status">
                            {tr(
                              "Padrão de fábrica carregado. Salve para confirmar ou cancele para manter o perfil anterior.",
                              "Factory defaults loaded. Save to confirm or cancel to keep the previous profile.",
                            )}
                          </p>
                        )}
                    </div>
                  )}
                  <div className="fields">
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
                  </div>
                  {duplicate && (
                    <p role="alert">
                      {tr("Este nome já está em uso.", "This name is taken.")}
                    </p>
                  )}
                </>
              )}
              <div className="between">
                <input
                  type="search"
                  className="entry"
                  aria-label={t.filter}
                  placeholder={t.filter}
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                />
                <label>
                  <input
                    type="checkbox"
                    checked={only}
                    onChange={(e) => setOnly(e.target.checked)}
                  />{" "}
                  {tr("Só selecionadas", "Selected only")} ({picked.length})
                </label>
              </div>
              <div className="choices" key={query + only}>
                {match(query)
                  .filter((x) => !only || picked.includes(x.id))
                  .map((x) => (
                    <label key={x.id}>
                      <input
                        type="checkbox"
                        checked={picked.includes(x.id)}
                        aria-label={x.name}
                        onChange={() => toggle(x.id, true)}
                      />
                      <span>{x.name}</span>
                      <small>
                        {x.group}
                        {picked.includes(x.id) && !draft.includes(x.id)
                          ? " · " + t.dependency
                          : ""}
                      </small>
                    </label>
                  ))}
                {!match(query).some((x) => !only || picked.includes(x.id)) && (
                  <p>{t.none}</p>
                )}
              </div>
              <div className="between editor-actions">
                <button className="link" onClick={() => setModal(null)}>
                  {tr("Cancelar", "Cancel")}
                </button>
                <button
                  className="primary"
                  disabled={
                    !draft.length ||
                    (!temporary && (!name.trim() || !desc.trim() || duplicate))
                  }
                  onClick={
                    temporary
                      ? () => {
                          update(draft, draftExcluded);
                          setModal(null);
                        }
                      : persist
                  }
                >
                  {temporary
                    ? tr("Aplicar seleção", "Apply selection")
                    : tr("Salvar", "Save")}
                </button>
              </div>
            </div>
          ) : modal === "menu" ? (
            <>
              {links}
              {extra}
            </>
          ) : modal === "help" ? (
            <>
              <p>{t.guide}</p>
              <p>{t.keys}</p>
              <p>
                {tr(
                  "Abra Devstation (Beta 2.5) pelo menu Desenvolvimento. Se quiser um atalho na área de trabalho, use Adicionar à área de trabalho no menu do Mint. O pacote não cria atalhos pessoais automaticamente.",
                  "Open Devstation (Beta 2.5) from the Development menu. To create a desktop shortcut, use Add to desktop in Mint's menu. The package does not create personal shortcuts automatically.",
                )}
              </p>
              <p>{notice}</p>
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
                        {lang === "en"
                          ? [
                              "Original",
                              "Precision",
                              "Terminal",
                              "Editorial",
                              "Industrial",
                              "Studio",
                              "Windows 98",
                            ][i]
                          : n}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
              <div className="setting">
                <label>
                  <input
                    type="checkbox"
                    checked={shortcuts}
                    onChange={(e) => setShortcuts(e.target.checked)}
                  />{" "}
                  {tr(
                    "Criar atalhos para aplicativos gráficos",
                    "Create shortcuts for graphical applications",
                  )}
                </label>
              </div>
              <div className="setting"><label><input type="checkbox" disabled={!shortcuts} checked={terminalLinks} onChange={e=>setTerminalLinks(e.target.checked)}/> {tr("Incluir também comandos de terminal compatíveis","Include supported terminal commands")}</label></div>
              {native && <div className="setting">
                <p>{tr("Desinstalar Devstation (Beta 2.5): feche o aplicativo e remova o pacote devstation-beta-2-5 no Gerenciador de Aplicativos ou no Synaptic. Pelo terminal:","Uninstall Devstation (Beta 2.5): close the app and remove devstation-beta-2-5 in Software Manager or Synaptic. In a terminal:")} <code>sudo apt remove devstation-beta-2-5</code>. {tr("Os projetos, as ferramentas instaladas e o histórico serão preservados.","Projects, installed tools and history will be preserved.")}</p>
                <button disabled={!!job} onClick={async()=>{
                  try { await (window as any).__TAURI__.core.invoke("native_remove",{}); }
                  catch { alert(tr("Conclua as operações antes de desinstalar.","Finish active operations before uninstalling.")); }
                }}>{tr("Desinstalar Devstation (Beta 2.5)…","Uninstall Devstation (Beta 2.5)…")}</button>
                <button disabled={!!job || refreshingManager} onClick={async()=>{
                  setRefreshingManager(true); setManagerNote(tr("Atualizando catálogo do Mint…","Refreshing Mint catalogue…"));
                  try { const ok=await (window as any).__TAURI__.core.invoke("native_refresh",{});
                    setManagerNote(ok ? tr("Catálogo atualizado. Feche e reabra o Gerenciador de Aplicativos.","Catalogue refreshed. Close and reopen Software Manager.") : tr("Atualização indisponível ou não concluída. Confira pelo Synaptic.","Refresh unavailable or incomplete. Check Synaptic.")); }
                  catch { setManagerNote(tr("Não foi possível atualizar o catálogo.","Could not refresh catalogue.")); }
                  finally { setRefreshingManager(false); }
                }}>{tr("Atualizar catálogo do Mint","Refresh Mint catalogue")}</button>
                {managerNote && <p role="status">{managerNote}</p>}
                <button disabled={!!job} onClick={()=>{
                  if(!confirm(tr("Restaurar preferências de aparência e atalhos? Os perfis serão mantidos.","Reset appearance and shortcut preferences? Profiles will be preserved.")))return;
                  for(const key of ["lang","view","order","style","styleVersion","shortcuts","terminalLinks","theme","menu","zoom"])localStorage.removeItem("devstation."+key);
                  location.reload()
                }}>{tr("Restaurar preferências","Reset preferences")}</button>
              </div>}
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
