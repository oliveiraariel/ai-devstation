import { useState } from "react";
import { AlertTriangle, History, ShieldCheck } from "lucide-react";
type Tr = (pt: string, en: string) => string;
export type Fault = "offline" | "receipt" | "unknown";
const labels = {
  start: ["Simulação iniciada", "Simulation started"],
  done: ["Etapa concluída", "Step completed"],
  finish: ["Simulação concluída", "Simulation complete"],
  offline: ["Rede indisponível", "Network unavailable"],
  receipt: ["Interrupção após confirmação", "Interrupted after confirmation"],
  unknown: ["Resultado incerto", "Uncertain outcome"],
  retry: ["Conexão restabelecida", "Connection restored"],
  verify: [
    "Verificação aprovada sem reinstalar",
    "Verified without reinstalling",
  ],
  blocked: ["Retomada bloqueada", "Resume blocked"],
  restored: [
    "Histórico recuperado em separado",
    "History recovered separately",
  ],
  invalid: ["Cópia inválida recusada", "Invalid backup rejected"],
} as const;
export type EventCode = keyof typeof labels;
export type Entry = {
  code: EventCode;
  time: number;
  step: number;
  total: number;
  tool?: string;
};
export type Journal = { entries: Entry[]; append: (entry: Entry) => void };
function label(code: EventCode, tr: Tr) {
  const [pt, en] = labels[code];
  return tr(pt, en);
}

export function Diagnosis({
  fault,
  tr,
  resolve,
  choose,
  cancel,
  component,
}: {
  fault: Fault | "choose";
  tr: Tr;
  resolve: () => void;
  choose: (x: Fault) => void;
  cancel: () => void;
  component: boolean;
}) {
  if (fault === "choose")
    return (
      <div className="repair">
        <strong>
          {tr("Escolha um cenário de falha", "Choose a failure scenario")}
        </strong>
        <div className="mode">
          {(["offline", "receipt", "unknown"] as Fault[])
            .filter((x) => component || x === "offline")
            .map((x) => (
              <button key={x} onClick={() => choose(x)}>
                {label(x, tr)}
              </button>
            ))}
        </div>
        <button className="link" onClick={cancel}>
          {tr("Cancelar", "Cancel")}
        </button>
      </div>
    );
  return (
    <div className="repair">
      <strong role="alert">
        <AlertTriangle size={18} />
        {label(fault, tr)}
      </strong>
      <p>
        {fault === "offline"
          ? tr(
              "A conexão caiu antes da operação. Nenhuma mudança nesta etapa. Confira a rede e teste novamente antes de continuar.",
              "The connection failed before this step made changes. Check the network and test again before continuing.",
            )
          : fault === "receipt"
            ? tr(
                "O recibo confirma a operação, mas o teste final foi interrompido. Verifique o componente sem repetir a instalação.",
                "The receipt confirms the operation, but the final check was interrupted. Verify without reinstalling.",
              )
            : tr(
                "Falta um recibo conclusivo. O componente pode ter sido alterado. Confira o inventário e os registros antes de revisar o plano. A retomada está bloqueada.",
                "No conclusive receipt. The component may have changed. Inspect inventory and records before reviewing the plan. Resume is blocked.",
              )}
      </p>
      {fault !== "unknown" && (
        <button className="primary" onClick={resolve}>
          {fault === "offline"
            ? tr("Simular reconexão e testar", "Simulate reconnection and test")
            : tr("Verificar novamente", "Verify again")}
        </button>
      )}
    </div>
  );
}

export function LogPanel({
  entries,
  tr,
  record,
}: {
  entries: Entry[];
  tr: Tr;
  record: (code: EventCode) => void;
}) {
  const [copy, setCopy] = useState<Entry[] | null>(null);
  const [isolated, setIsolated] = useState<Entry[] | null>(null);
  const [status, setStatus] = useState<
    "confirm" | "invalid" | "restored" | null
  >(null);
  function rows(data: Entry[]) {
    return (
      <ul tabIndex={0}>
        {data
          .slice()
          .reverse()
          .map(({ code, tool, time, step, total }, i) => (
            <li key={i}>
              <time>
                {new Date(time).toLocaleTimeString(tr("pt-BR", "en"))}
              </time>{" "}
              {label(code, tr)} · {step}/{total} {tool}
            </li>
          ))}
      </ul>
    );
  }
  return (
    <div className="log-panel">
      <strong>
        <History size={17} />
        {tr("Histórico de simulações", "Simulation history")}
      </strong>
      <p>
        {tr(
          "Até 300 eventos nesta janela, do mais recente ao mais antigo. Recarregar apaga a lista. Consulte Visão geral para conferir a máquina.",
          "Up to 300 events in this window, newest first. Reload clears the list. Use Overview to check the computer.",
        )}
      </p>
      {rows(entries)}
      <strong>
        <ShieldCheck size={17} />
        {tr("Cópia do histórico", "History backup")}
      </strong>
      <p>
        {tr(
          "Exercício em memória. A restauração abre uma cópia separada, preservando a lista atual, os pacotes e as contas.",
          "In-memory exercise. Restore opens a separate copy and leaves current history, packages and accounts unchanged.",
        )}
      </p>
      <div className="mode">
        {status === "confirm" && copy ? (
          <>
            <button
              onClick={() => {
                setIsolated(copy);
                setStatus("restored");
                record("restored");
              }}
            >
              {tr("Confirmar restauração", "Confirm restore")} ({copy.length})
            </button>
            <button onClick={() => setStatus(null)}>
              {tr("Cancelar", "Cancel")}
            </button>
          </>
        ) : (
          <>
            <button
              onClick={() => {
                setCopy(entries.slice());
                setStatus(null);
              }}
            >
              {tr("Criar cópia", "Create backup")}
            </button>
            <button disabled={!copy} onClick={() => setStatus("confirm")}>
              {tr("Restaurar cópia", "Restore backup")}
            </button>
            <button
              onClick={() => {
                setStatus("invalid");
                record("invalid");
              }}
            >
              {tr("Testar cópia corrompida", "Test corrupt backup")}
            </button>
          </>
        )}
      </div>
      <div role="status">
        {status === "invalid"
          ? label("invalid", tr)
          : status === "restored"
            ? label("restored", tr)
            : copy
              ? tr("Cópia disponível", "Backup available") + " · " + copy.length
              : null}
      </div>
      {isolated && (
        <details>
          <summary>
            {tr("Histórico restaurado", "Restored history")} ({isolated.length})
          </summary>
          {rows(isolated)}
        </details>
      )}
    </div>
  );
}
