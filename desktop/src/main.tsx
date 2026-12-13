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
import data from "./profiles.json";
import stack from "./stack.svg";
import mark from "./mark.svg";
import "./style.css";

import { copy } from "./copy";
const variants = ["essential", "openclaw", "adaptive"];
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
type Modal = "help" | "settings" | "search" | "menu";
type Profile = (typeof data.profiles)[number];
function read(key: string) {
  try {
    return localStorage.getItem("devstation." + key);
  } catch {
    return null;
  }
}
function ProfileIcon({ index }: { index: number }) {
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
  const [profiles, setProfiles] = useState<Profile[] | null>(null);
  const [failed, setFailed] = useState(false);
  const title = useRef<HTMLHeadingElement>(null);
  const t = copy[lang],
    profile = profiles?.[selected];
  const tools = profile?.tools ?? [];
  const deps = tools.filter((x) => x.dependency).length;
  const normalize = (s: string) =>
    s
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase()
      .trim();
  const match = (term: string) =>
    tools.filter((x) =>
      normalize(x.name + " " + x[lang]).includes(normalize(term)),
    );
  function load() {
    setFailed(false);
    setProfiles(null);
    requestAnimationFrame(() => {
      if (
        !Array.isArray(data.profiles) ||
        data.profiles.some(
          (p) =>
            !variants.includes(p.id) ||
            !Array.isArray(p.tools) ||
            !p.tools.length ||
            !p.pt ||
            !p.en,
        )
      ) {
        setFailed(true);
        return;
      }
      setProfiles(data.profiles);
    });
  }
  useEffect(load, []);
  useEffect(() => {
    document.documentElement.lang = lang === "pt" ? "pt-BR" : "en";
    document.title = t.pages[page] + " · AI DevStation";
    document.documentElement.dataset.theme = light ? "light" : "dark";
    try {
      for (const [k, v] of Object.entries({
        lang,
        theme: light ? "light" : "dark",
        menu: collapsed ? "small" : "large",
      }))
        localStorage.setItem("devstation." + k, v);
    } catch {
      setLocked(true);
    }
  }, [lang, light, collapsed, page, t]);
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
              <p>{page ? profile?.[lang] : t.subtitle}</p>
            </div>
          </div>
          {!profile ? (
            <div className="empty" role="status">
              {failed ? t.error : profiles ? t.empty : t.loading}
              {(failed || profiles) && (
                <button onClick={load}>{t.retry}</button>
              )}
            </div>
          ) : (
            <>
              {page === 0 && (
                <fieldset>
                  <legend>{t.choose}</legend>
                  <div className="profiles">
                    {profiles!.map((p, i) => (
                      <label
                        className={
                          "profile p" +
                          variants.indexOf(p.id) +
                          (i === selected ? " selected" : "")
                        }
                        key={p.id}
                      >
                        <input
                          type="radio"
                          name="profile"
                          checked={i === selected}
                          onChange={() => {
                            select(i);
                            setReviewed(false);
                          }}
                        />
                        <span className="profile-icon">
                          <ProfileIcon index={variants.indexOf(p.id)} />
                        </span>
                        <span className="radio">
                          {i === selected && (
                            <Check size={14} strokeWidth={3} />
                          )}
                        </span>
                        <strong>{p[lang]}</strong>
                        <span className="desc">
                          {t.descriptions[variants.indexOf(p.id)]}
                        </span>
                        <span className="count">
                          <Package size={15} />
                          {p.tools.length} {t.tools}
                        </span>
                      </label>
                    ))}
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
                <div className="between">
                  <h2>
                    {t.includes}
                    <span className="badge">{tools.length}</span>
                  </h2>
                  {page === 0 ? (
                    <button className="link" onClick={() => go(1)}>
                      {t.all}
                      <ChevronRight size={16} />
                    </button>
                  ) : (
                    <button className="link" onClick={() => go(0)}>
                      {t.change}
                    </button>
                  )}
                </div>
                {page === 1 && (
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
                )}
                {page === 0 ? (
                  <div className="chips" aria-live="polite">
                    {tools.map((item) => {
                      const Icon = icons[item.id] ?? Box;
                      return (
                        <span key={item.id}>
                          <Icon size={17} className={item.id} />
                          {item.name}
                        </span>
                      );
                    })}
                  </div>
                ) : (
                  <div className="list">
                    {match(filter).map((item) => {
                      const Icon = icons[item.id] ?? Box;
                      return (
                        <div className="tool" key={item.id}>
                          <Icon className={item.id} />
                          <div>
                            <strong>{item.name}</strong>
                            <p>{item[lang]}</p>
                          </div>
                          <small>
                            {item.dependency ? t.dependency : t.direct}
                          </small>
                        </div>
                      );
                    })}
                    {!match(filter).length && <p role="status">{t.none}</p>}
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
                  <button className="primary" onClick={() => go(2)}>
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
            </>
          )}
        </main>
      </div>
      {modal && (
        <Dialog
          key={modal}
          title={modal === "menu" ? "AI DevStation" : t[modal]}
          label={t.close}
          close={() => setModal(null)}
        >
          {modal === "menu" ? (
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
