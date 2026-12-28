import { useState } from "react";

export type Project = {
  github: string;
  commit: string;
  partial: boolean;
  index: number;
  folder: string;
  occupied: boolean;
  branch?: string;
};

export function RecoveryProjects({
  projects,
  unavailable,
  results,
  recover,
  tr,
}: {
  projects: Project[];
  unavailable: (string | null)[];
  results: Record<number, string>;
  recover: (items: Project[]) => void;
  tr: (pt: string, en: string) => string;
}) {
  const [picked, setPicked] = useState<number[]>([]);
  const pending = projects.filter(
    (p) => !p.occupied && results[p.index] !== "ok",
  );
  const chosen = pending.filter((p) => picked.includes(p.index));
  return (
    <div className="recovery-projects">
      <h3>
        {tr("Projetos externos", "External projects")} ·{" "}
        {projects.length + unavailable.length}
      </h3>
      <p>
        {tr(
          "Baixar quando precisar é o padrão. Volte a esta cópia para recuperar projetos depois.",
          "Download on demand is the default. Return to this backup later to recover projects.",
        )}
      </p>
      {projects.map((item) => {
        const done = results[item.index] === "ok";
        const locked = done || item.occupied;
        return (
          <div key={item.index} className="recovery-project">
            <label>
              <input
                type="checkbox"
                disabled={locked}
                checked={!locked && picked.includes(item.index)}
                onChange={(e) =>
                  setPicked(
                    e.target.checked
                      ? [...picked, item.index]
                      : picked.filter((i) => i !== item.index),
                  )
                }
              />
              {item.github} · {item.branch ? item.branch + " · " : ""}
              {item.commit.slice(0, 12)}
            </label>
            <div>
              ~/Projetos/{item.folder} ·{" "}
              {done
                ? tr("Baixado", "Downloaded")
                : item.occupied
                  ? tr(
                      "Destino ocupado. Pasta preservada.",
                      "Destination occupied. Folder preserved.",
                    )
                  : results[item.index] || tr("Pendente", "Pending")}
            </div>
            {item.partial && (
              <div>
                {tr(
                  "Pode haver alterações ou commits não publicados.",
                  "Unpublished changes or commits may exist.",
                )}
              </div>
            )}
            {!locked && (
              <button type="button" onClick={() => recover([item])}>
                {tr("Baixar", "Download")} {item.github}
              </button>
            )}
          </div>
        );
      })}
      {unavailable.map((name, i) => (
        <p key={i}>
          {name || tr("Pasta externa", "External folder")} ·{" "}
          {tr(
            "Sem repositório GitHub ou commit válido. Requer outra cópia.",
            "Missing GitHub repository or valid commit. Another copy is needed.",
          )}
        </p>
      ))}
      <div className="ds-workspace-actions">
        <button
          type="button"
          disabled={!chosen.length}
          onClick={() => recover(chosen)}
        >
          {tr("Restaurar selecionados", "Restore selected")} ({chosen.length})
        </button>
        <button
          type="button"
          disabled={!pending.length}
          onClick={() => recover(pending)}
        >
          {tr("Restaurar todos os disponíveis", "Restore all available")} (
          {pending.length})
        </button>
      </div>
    </div>
  );
}
