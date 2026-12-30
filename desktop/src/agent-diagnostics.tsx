import { useEffect, useRef, useState } from "react";
import { WorkspaceDialog } from "./workspace-dialog";

type Route = {
  role: string;
  agent: string;
  model: string;
  thinking: string;
  native?: string;
  available: boolean | null;
  testable: boolean;
};
type Evidence = {
  completed: boolean;
  requested?: string;
  effective?: string;
  effort?: string;
  rerouted?: boolean;
};
type Service = { configured: boolean; running: boolean };
export type Diagnostic = {
  versions: Record<string, string | null>;
  services: Record<"gateway" | "room", Service>;
  profile?: { name: string; stamp: string; routes: Route[] };
  github?: boolean;
};
type Props = {
  tr: (pt: string, en: string) => string;
  close: () => void;
  state: {
    gateway: boolean;
    room: boolean;
    adaptive: boolean;
    bridge: boolean;
    skills: boolean;
    account: boolean;
    teamIssues?: string[];
  };
  report: Diagnostic;
  probe: (data: object) => Promise<unknown>;
};

export function AgentDiagnostics({ tr, close, state, report, probe }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [running, setRunning] = useState(false);
  const [selected, select] = useState(0);
  const [consent, approve] = useState(false);
  const [tests, record] = useState<Record<string, Evidence>>({});
  const [error, message] = useState("");
  useEffect(() => {
    dialog.current?.showModal();
  }, []);
  const profile = report.profile;
  const route = profile?.routes[selected];
  const actual = route && tests[route.role];
  const unknown = tr("Sem evidência", "No evidence");
  const labels: Record<string, string> = {
    planner: tr("Orquestrador", "Orchestrator"),
    worker1: tr("Subagente 1", "Subagent 1"),
    worker2: tr("Subagente 2", "Subagent 2"),
    worker3: tr("Subagente 3", "Subagent 3"),
    reviewer: tr("Revisão", "Review"),
    direct: tr("Execução direta", "Direct"),
    specialist: tr("Especialista", "Specialist"),
  };
  const ready = !!(
    state.gateway &&
    state.adaptive &&
    state.skills &&
    state.bridge &&
    state.teamIssues?.length === 0 &&
    profile &&
    profile.routes.every((r) => r.available === true)
  );
  const canTest = !!(
    route?.testable &&
    route.native &&
    state.gateway &&
    state.bridge &&
    state.adaptive &&
    state.teamIssues?.length === 0
  );
  async function run() {
    if (!profile || !route || !consent || running || !canTest) return;
    setRunning(true);
    approve(false);
    message("");
    record((old) => {
      const copy = { ...old };
      delete copy[route.role];
      return copy;
    });
    try {
      const result = (await probe({
        stamp: profile.stamp,
        role: route.role,
        thinking: route.thinking,
        native: route.native,
        authorized: true,
      })) as Evidence;
      if (!result?.completed) throw Error();
      record((old) => ({ ...old, [route.role]: result }));
    } catch (e) {
      message(
        String(e) === "profile_model"
          ? tr(
              "Modelo ou esforço indisponível. Confira o OpenClaw.",
              "Unavailable model or effort. Check OpenClaw.",
            )
          : tr(
              "Teste não confirmado. Verifique novamente antes de repetir. Pode ter havido consumo.",
              "Unconfirmed test. Check again before retrying. Usage may have occurred.",
            ),
      );
    } finally {
      setRunning(false);
    }
  }
  return (
    <WorkspaceDialog
      dialog={dialog}
      title={tr("Diagnóstico do OpenClaw", "OpenClaw diagnostics")}
      className="ds-roles"
      tr={tr}
      locked={running}
      onClose={close}
      status={
        <span role="status">
          {running
            ? tr("Aguardando resposta do agente…", "Waiting for agent…")
            : error}
        </span>
      }
    >
      <p>
        {tr(
          "Verificação sem inferência. Apenas o teste opcional abaixo envia uma mensagem ao modelo.",
          "No inference during checks. Only the optional test below sends a model request.",
        )}
      </p>
      <p>
        OpenClaw ·{" "}
        {report.versions.OpenClaw
          ? tr("Instalado", "Installed")
          : tr("Instalação não confirmada", "Installation unconfirmed")}{" "}
        · Adaptive ·{" "}
        {state.adaptive
          ? tr("Executável verificado", "Executable verified")
          : tr(
              "Confira a instalação e use Reparar",
              "Check installation and use Repair",
            )}
      </p>
      <details>
        <summary>
          {tr("Instalação e versões", "Installation and versions")}
        </summary>
        {Object.entries(report.versions).map(([name, v]) => (
          <p key={name}>
            {name} · {v || tr("Versão não confirmada", "Version unconfirmed")}
          </p>
        ))}
      </details>
      {(["gateway", "room"] as const).map((k) => {
        const svc = report.services[k];
        return (
          <p key={k}>
            <strong>{k === "room" ? "Control Room" : "Gateway"}</strong> ·{" "}
            {svc.configured
              ? tr("Configurado", "Configured")
              : tr(
                  "Configuração não confirmada",
                  "Configuration unconfirmed",
                )}{" "}
            ·{" "}
            {svc.running
              ? tr("Em execução", "Running")
              : tr("Serviço não confirmado", "Service unconfirmed")}{" "}
            ·{" "}
            {state[k]
              ? tr("Acessível", "Reachable")
              : tr(
                  "Confira o serviço e use Reiniciar serviços.",
                  "Check service and use Restart services.",
                )}
          </p>
        );
      })}
      <p>
        GitHub ·{" "}
        {report.github
          ? tr("Conta verificada", "Verified account")
          : tr(
              "Acesso não confirmado. Verifique a conta em GitHub.",
              "Access unconfirmed. Check your GitHub account.",
            )}
      </p>
      <p>
        Adaptive Bridge ·{" "}
        {state.bridge
          ? tr("Autenticada", "Authenticated")
          : tr(
              "Confira Gateway e use Reparar.",
              "Check Gateway and use Repair.",
            )}
      </p>
      <p>
        {ready
          ? tr(
              "Agentes, Bridge e modelos disponíveis no catálogo. Delegação de projeto não testada.",
              "Agents, Bridge and model catalog verified. No project dispatched.",
            )
          : tr(
              "Delegação não confirmada. Confira o perfil e os modelos. Para falhas de integração, use Reparar.",
              "Delegation unconfirmed. Check installation and use Repair.",
            )}{" "}
        {state.teamIssues?.join(", ")}
      </p>
      {!state.account && (
        <p>
          {tr(
            "Perfil de IA pendente. Confira os modelos e os provedores.",
            "AI profile pending. Check models and providers.",
          )}
        </p>
      )}
      {profile && route ? (
        <>
          <strong>
            {tr("Perfil do Adaptive", "Adaptive profile")} · {profile.name}
          </strong>
          <label>
            {tr("Função a conferir", "Role to check")}
            <select
              disabled={running}
              value={selected}
              onChange={(e) => {
                select(Number(e.target.value));
                approve(false);
                message("");
              }}
            >
              {profile.routes.map((r, i) => (
                <option value={i} key={r.role}>
                  {labels[r.role]} ·{" "}
                  {r.available === null
                    ? unknown
                    : r.available
                      ? tr("No catálogo", "Listed")
                      : tr("Indisponível", "Unavailable")}
                </option>
              ))}
            </select>
          </label>
          <p>
            Adaptive · {route.model} · {route.thinking}
          </p>
          <p>
            OpenClaw · {route.agent} · {route.native || unknown}
          </p>
          {route.native !== route.model && (
            <p role="alert">
              {tr(
                "O padrão do agente difere do perfil. O teste usa o padrão do OpenClaw.",
                "Agent default differs from the profile. Test uses the OpenClaw default.",
              )}
            </p>
          )}
          {!route.testable && (
            <p>
              {tr(
                "Teste indisponível. Confira o modelo padrão e os níveis de esforço do agente no OpenClaw.",
                "Test unavailable. Check the agent default model and effort levels in OpenClaw.",
              )}
            </p>
          )}
          <details open={!!actual || undefined}>
            <summary>
              {tr("Teste opcional com consumo", "Optional metered test")}
            </summary>
            <p>
              {tr(
                "Uma solicitação isolada para responder OK, sem ferramentas. Pode consumir franquia ou gerar cobrança de API. O provedor pode usar um modelo alternativo.",
                "One isolated request to reply OK, without tools. May use quota or incur API charges. Provider fallback may apply.",
              )}
            </p>
            <label>
              <input
                type="checkbox"
                checked={consent}
                disabled={running || !canTest}
                onChange={(e) => approve(e.target.checked)}
              />
              {tr("Autorizo este teste", "I authorize this test")} ·{" "}
              {route.native} · {route.thinking}
            </label>
            <button
              disabled={!consent || running || !canTest}
              onClick={() => void run()}
            >
              {tr("Testar agente", "Test agent")}
            </button>
            {actual && (
              <>
                <p>
                  {tr("Solicitado ao Gateway", "Requested from Gateway")} ·{" "}
                  {actual.requested || unknown} · {route.thinking}
                </p>
                <p>
                  {tr("Modelo efetivo", "Effective model")} ·{" "}
                  {actual.effective || unknown}
                </p>
                <p>
                  {tr("Esforço efetivo", "Effective effort")} ·{" "}
                  {actual.effort || unknown}
                </p>
                {(actual.rerouted ||
                  (actual.effective && actual.effective !== route.model) ||
                  (actual.effort && actual.effort !== route.thinking)) && (
                  <p role="alert">
                    {tr(
                      "Resultado divergente do perfil. Confira o roteamento no Adaptive e no OpenClaw.",
                      "Result differs from profile. Check Adaptive and OpenClaw routing.",
                    )}
                  </p>
                )}
              </>
            )}
          </details>
        </>
      ) : (
        <p>
          {tr(
            "Perfil não confirmado. Verifique o Gateway e atualize o catálogo em Perfis de execução.",
            "Profile unconfirmed. Check Gateway and refresh execution profiles.",
          )}
        </p>
      )}
    </WorkspaceDialog>
  );
}
