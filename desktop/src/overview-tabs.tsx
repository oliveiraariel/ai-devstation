import { Activity, Boxes, LayoutDashboard, Workflow } from "lucide-react";
import { useRef } from "react";

const tabs = [
  ["summary", "Resumo", "Summary", LayoutDashboard],
  ["openclaw", "OpenClaw", "OpenClaw", Workflow],
  ["inventory", "Inventário", "Inventory", Boxes],
  ["diagnostics", "Diagnóstico", "Diagnostics", Activity],
] as const;

export type OverviewTab = (typeof tabs)[number][0];

export function OverviewTabs({
  active,
  select,
  tr,
}: {
  active: OverviewTab;
  select: (tab: OverviewTab) => void;
  tr: (pt: string, en: string) => string;
}) {
  const buttons = useRef<(HTMLButtonElement | null)[]>([]);
  return (
    <div
      className="ov-tabs"
      role="tablist"
      aria-label={tr("Visão geral", "Overview")}
    >
      {tabs.map(([id, pt, en, Icon], i) => (
        <button
          key={id}
          ref={(node) => {
            buttons.current[i] = node;
          }}
          id={"tab-" + id}
          role="tab"
          aria-selected={active === id}
          aria-controls={"panel-" + id}
          tabIndex={active === id ? 0 : -1}
          onClick={() => select(id)}
          onKeyDown={(event) => {
            let next: number;
            switch (event.key) {
              case "ArrowLeft":
                next = (i + tabs.length - 1) % tabs.length;
                break;
              case "ArrowRight":
                next = (i + 1) % tabs.length;
                break;
              case "Home":
                next = 0;
                break;
              case "End":
                next = tabs.length - 1;
                break;
              default:
                return;
            }
            event.preventDefault();
            select(tabs[next][0]);
            buttons.current[next]?.focus();
          }}
        >
          <Icon size={16} aria-hidden="true" />
          {tr(pt, en)}
        </button>
      ))}
    </div>
  );
}

export function panelProps(id: OverviewTab, active: OverviewTab) {
  return {
    role: "tabpanel",
    id: "panel-" + id,
    "aria-labelledby": "tab-" + id,
    hidden: active !== id,
  };
}
