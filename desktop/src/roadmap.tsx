import { useState, useEffect, useRef } from "react";
import {
  ShieldCheck,
  Package,
  Check,
  FolderCode,
  UserRound,
  ClipboardCheck,
  type LucideIcon,
} from "lucide-react";
import { index, type Tool } from "./plans";
import "./roadmap.css";

type Translate = (pt: string, en: string) => string;
type Step = { name: string; detail: string; icon: LucideIcon; prompt?: string };

function sequence(
  tools: Tool[],
  icons: Record<string, LucideIcon>,
  tr: Translate,
) {
  const queue: Step[] = [
    {
      name: tr("Preparação do sistema", "System preparation"),
      detail: tr(
        "Conferir compatibilidade, espaço e permissões",
        "Check compatibility, storage and permissions",
      ),
      icon: ShieldCheck,
    },
  ];
  const seen = new Set<string>();
  let project = false;
  function add(t: Tool) {
    if (seen.has(t.id)) return;
    seen.add(t.id);
    t.dependencies.forEach((id) => add(index.get(id)!));
    if (t.project && !project) {
      project = true;
      queue.push({
        name: tr("Destino do projeto", "Project destination"),
        detail: tr(
          "Confirmar a pasta que receberia os pacotes locais",
          "Confirm the target directory for local packages",
        ),
        icon: FolderCode,
        prompt: tr("Simular escolha da pasta", "Simulate folder selection"),
      });
    }
    queue.push({
      name: t.name,
      detail: t.project
        ? tr("Configurar e testar no projeto", "Configure and test in project")
        : tr(
            "Preparar e verificar no ambiente",
            "Set up and verify in environment",
          ),
      icon: icons[t.id] ?? Package,
    });
  }
  tools.forEach(add);
  for (const [id, name] of [
    ["gh", "GitHub"],
    ["openclaw", "OpenClaw"],
  ]) {
    if (seen.has(id))
      queue.push({
        name,
        icon: UserRound,
        detail: tr(
          "O login seria feito no aplicativo oficial. Não informe credenciais aqui.",
          "Sign in through the official app only. Never enter credentials here.",
        ),
        prompt: tr("Simular login", "Simulate sign-in"),
      });
  }
  queue.push({
    name: tr("Verificação final", "Final checks"),
    detail: tr(
      "Conferir os resultados de cada componente",
      "Review each component result",
    ),
    icon: ClipboardCheck,
  });
  return queue;
}

export function Roadmap({
  tools,
  icons,
  tr,
  back,
}: {
  tools: Tool[];
  icons: Record<string, LucideIcon>;
  tr: Translate;
  back: () => void;
}) {
  const steps = sequence(tools, icons, tr);
  const [auto, setAuto] = useState(false);
  const [running, setRunning] = useState(false);
  const [position, setPosition] = useState(0);
  const active = steps[position];
  const busy = !!active && !active.prompt && auto && running;
  const list = useRef<HTMLOListElement>(null);
  useEffect(() => {
    if (!busy) return;
    const timer = window.setTimeout(() => setPosition((p) => p + 1), 1600);
    return () => window.clearTimeout(timer);
  }, [busy, position]);
  useEffect(() => {
    const el = list.current;
    const row = el?.querySelector<HTMLElement>('[aria-current="step"]');
    if (el)
      el.scrollTop = row
        ? row.offsetTop - el.clientHeight / 3
        : el.scrollHeight;
  }, [position]);
  const state = active?.prompt
    ? tr("Intervenção necessária", "Action required")
    : busy
      ? tr("Em andamento", "In progress")
      : auto
        ? tr("Aguardando início ou retomada", "Ready to start or resume")
        : tr("Passo manual", "Manual step");
  return (
    <section className="road">
      <p>
        {tr(
          "Prévia sem alterações no computador. Fechar encerra a simulação.",
          "Preview only. No changes to this computer. Closing ends the simulation.",
        )}
      </p>
      <div
        className="mode"
        role="group"
        aria-label={tr("Modo do roteiro", "Run mode")}
      >
        {[false, true].map((m) => (
          <button
            key={String(m)}
            disabled={!active}
            aria-pressed={auto === m}
            onClick={() => {
              if (m !== auto) {
                setAuto(m);
                setRunning(false);
              }
            }}
          >
            {m ? tr("Automático", "Automatic") : "Manual"}
          </button>
        ))}
      </div>
      <div className="road-focus">
        <div className="between">
          <strong>{tr("Etapas concluídas", "Completed steps")}</strong>
          <span>
            {position} / {steps.length}
          </span>
        </div>
        <progress
          aria-label={tr("Progresso geral", "Overall progress")}
          value={position}
          max={steps.length}
        />
        <div role="status" aria-atomic="true">
          {active ? (
            <>
              <small>{state}</small>
              <h3>{active.name}</h3>
              <p>{active.detail}</p>
            </>
          ) : (
            <h3>
              {tr(
                "Simulação concluída. Nenhuma alteração foi aplicada.",
                "Simulation complete. No changes were made.",
              )}
            </h3>
          )}
        </div>
        {busy && (
          <progress
            className="working"
            aria-label={tr("Duração desconhecida", "Unknown duration")}
          />
        )}
        {active ? (
          <button
            className="primary"
            onClick={() => {
              if (active.prompt || !auto) setPosition((p) => p + 1);
              else setRunning(!running);
            }}
          >
            {active.prompt ??
              (auto
                ? running
                  ? tr("Pausar", "Pause")
                  : position
                    ? tr("Retomar", "Resume")
                    : tr("Iniciar simulação", "Start simulation")
                : tr("Simular etapa", "Simulate step"))}
          </button>
        ) : (
          <button
            className="primary"
            onClick={() => {
              setRunning(false);
              setPosition(0);
            }}
          >
            {tr("Simular novamente", "Run again")}
          </button>
        )}
      </div>
      <ol
        ref={list}
        tabIndex={0}
        aria-label={tr("Roteiro de preparação", "Setup roadmap")}
      >
        {steps.map(({ name, icon: Icon, prompt }, i) => (
          <li key={i} aria-current={i === position ? "step" : undefined}>
            <Icon size={18} aria-hidden />
            <span>{name}</span>
            <small>
              {i < position ? (
                <>
                  <Check size={14} aria-hidden />
                  {tr("Concluída", "Done")}
                </>
              ) : i === position ? (
                tr("Atual", "Current")
              ) : prompt ? (
                tr("Intervenção", "Action")
              ) : (
                tr("Na fila", "Queued")
              )}
            </small>
          </li>
        ))}
      </ol>
      <button className="link" onClick={back}>
        {tr("Voltar aos perfis", "Return to profiles")}
      </button>
    </section>
  );
}
