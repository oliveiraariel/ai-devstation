import { useState } from "react";
import { Monitor, ShieldCheck } from "lucide-react";

type Offer = {
  version: string;
  existing: boolean;
  size: number;
  digest: string;
  revision: string;
};
type Result = { installed: boolean; verified: boolean; error: string | null };
type Channel = { onmessage: (message: string) => void };
const core = (
  window as Window & {
    __TAURI__?: {
      core: {
        Channel: new () => Channel;
        invoke: (cmd: string, args: object) => Promise<unknown>;
      };
    };
  }
).__TAURI__?.core;
type Tr = (pt: string, en: string) => string;

function reason(error: unknown, tr: Tr) {
  switch (error) {
    case "platform":
      return tr(
        "Instalação restrita a Mint 22.3 Cinnamon ou Ubuntu 24.04 GNOME, x86-64. A simulação permanece disponível.",
        "Installation requires Mint 22.3 Cinnamon or Ubuntu 24.04 GNOME, x86-64. Simulation remains available.",
      );
    case "busy":
    case "storage":
      return tr(
        "Confira o histórico local e as permissões antes de repetir.",
        "Check local history and permissions before retrying.",
      );
    case "conflict":
      return tr(
        "Instalação externa ou destino ocupado. Confira o VS Code existente antes de continuar.",
        "External installation or occupied destination. Check your existing VS Code first.",
      );
    case "network":
      return tr(
        "Fonte indisponível. Confira a conexão com a Microsoft.",
        "Source unavailable. Check connectivity to Microsoft.",
      );
    case "changed":
    case "stale":
    case "integrity":
      return tr(
        "Origem, versão ou integridade não confirmada. Consulte novamente antes de instalar.",
        "Source, version or integrity unconfirmed. Review again before installing.",
      );
    case "space":
      return tr(
        "Libere espaço na pasta pessoal e repita a consulta.",
        "Free space in your home folder and retry.",
      );
    case "version":
      return tr(
        "A versão local não corresponde à esperada.",
        "Local version does not match the expected version.",
      );
    case "timeout":
    case "open":
      return tr(
        "A gravação do arquivo de teste não foi confirmada. Confira a sessão gráfica e repita só o teste.",
        "Test file save was not confirmed. Check your graphical session and retry the test only.",
      );
    default:
      return tr(
        "Operação não confirmada. Confira o inventário, o Python 3.11+, o GnuPG, o curl e o dpkg-deb.",
        "Operation not confirmed. Check inventory, Python 3.11+, GnuPG, curl and dpkg-deb.",
      );
  }
}

export function Editor({
  tr,
  busy,
  setBusy,
  refresh,
  success,
}: {
  tr: Tr;
  busy: boolean;
  setBusy: (v: boolean) => void;
  success: (v: string, existing: boolean) => void;
  refresh: () => void;
}) {
  const [offer, setOffer] = useState<Offer | null>(null);
  const [status, setStatus] = useState("");
  async function request(plan: Offer | null) {
    if (!core || busy) return;
    setOffer(null);
    setBusy(true);
    setStatus(
      plan
        ? tr(
            "Conferindo a revisão e preparando o editor…",
            "Checking the revision and preparing the editor…",
          )
        : tr("Consultando versão e origem…", "Checking version and source…"),
    );
    try {
      const progress = new core.Channel();
      progress.onmessage = () =>
        setStatus(
          tr(
            "Verificação automática em janela isolada. Aguarde o fechamento da janela de teste.",
            "Automatic check in an isolated window. Wait for it to close.",
          ),
        );
      const response = await core.invoke("editor", {
        revision: plan?.revision ?? null,
        progress,
      });
      if (!plan) {
        const next = response as Offer;
        if (
          !/^[a-f0-9]{64}$/.test(next.revision) ||
          !/^[a-f0-9]{64}$/.test(next.digest) ||
          !/^\d+\.\d+\.\d+$/.test(next.version) ||
          typeof next.existing !== "boolean" ||
          !Number.isSafeInteger(next.size)
        )
          throw Error();
        setOffer(next);
        setStatus("");
      } else {
        const result = response as Result;
        if (
          result.installed === true &&
          result.verified === true &&
          !result.error
        ) {
          success(plan.version, plan.existing);
          return;
        }
        setStatus(
          result.installed && result.verified
            ? tr(
                "VS Code verificado. O arquivo de teste foi aberto e salvo.",
                "VS Code verified. Test file opened and saved.",
              )
            : (result.installed
                ? tr(
                    "Editor presente. Verificação incompleta. ",
                    "Editor present. Verification incomplete. ",
                  )
                : "") + reason(result.error, tr),
        );
      }
    } catch (e) {
      setStatus(reason(e, tr));
    } finally {
      setBusy(false);
      if (plan) refresh();
    }
  }
  return (
    <section className="real-code">
      <strong>
        <Monitor size={18} />{" "}
        {tr("VS Code · operação real", "VS Code · live operation")}
      </strong>
      {!core ? (
        <p>
          {tr(
            "Disponível no aplicativo Linux. Este HTML permite apenas a simulação.",
            "Available in the Linux app. This HTML preview only simulates changes.",
          )}
        </p>
      ) : (
        <>
          <p>
            {tr(
              "Somente para seu usuário. A consulta preserva instalações existentes. Se necessário, consulta a Microsoft e verifica a assinatura do repositório.",
              "For your user only. Existing installations are preserved. If needed, checks Microsoft and verifies the repository signature.",
            )}
          </p>
          {offer ? (
            <>
              <h3>
                {offer.version} ·{" "}
                {offer.existing
                  ? tr("Preservar e testar", "Keep and test")
                  : Math.ceil(offer.size / 1048576) + " MiB"}
              </h3>
              {!offer.existing && (
                <p>
                  {tr(
                    "Instalar em ~/.local/share/ai-devstation/vscode, criar ~/.local/bin/code e um atalho no menu. Sem sudo ou alterações no APT.",
                    "Install under ~/.local/share/ai-devstation/vscode, create ~/.local/bin/code and a menu entry. No sudo or APT changes.",
                  )}
                </p>
              )}
              <small>SHA-256 · {offer.digest}</small>
              <p>
                {tr(
                  "Verificação automática em janela isolada. Aguarde o fechamento da janela de teste.",
                  "Automatic check in an isolated window. Wait for it to close.",
                )}
              </p>
              <div className="mode">
                <button className="primary" onClick={() => request(offer)}>
                  <ShieldCheck size={17} />
                  {offer.existing
                    ? tr("Testar sem reinstalar", "Test without reinstalling")
                    : tr(
                        "Confirmar instalação e teste",
                        "Confirm install and test",
                      )}
                </button>
                <button onClick={() => setOffer(null)}>
                  {tr("Cancelar", "Cancel")}
                </button>
              </div>
            </>
          ) : (
            !busy && (
              <button className="primary" onClick={() => request(null)}>
                {tr("Consultar instalação real", "Check real installation")}
              </button>
            )
          )}
          {busy && <progress aria-label={tr("Em andamento", "In progress")} />}
          <div role="status">{status}</div>
        </>
      )}
    </section>
  );
}
