import { isTechnical } from "./projects";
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

type RecoveryProps = {
  technicalNames?: string[];

  projects: Project[];
  unavailable: (string | null)[];
  results: Record<number, string>;
  recover: (items: Project[]) => void;
  tr: (pt: string, en: string) => string;
};
export function RecoveryProjects(props: RecoveryProps) {
  const technical = (p: Project) => isTechnical(p.folder, props.technicalNames);
  const { projects, unavailable, tr, technicalNames } = props;
  const tools = projects.filter(technical);
  const missing = unavailable.filter((n) => isTechnical(n, technicalNames));
  return (
    <>
      <ProjectGroup
        {...props}
        projects={projects.filter((p) => !technical(p))}
        unavailable={unavailable.filter((n) => !isTechnical(n, technicalNames))}
      />
      {!!(tools.length + missing.length) && (
        <details>
          <summary>
            {tr("Repositórios técnicos", "Technical repositories")} ·{" "}
            {tools.length + missing.length}
          </summary>
          <p>
            {tr(
              "O perfil instala esses componentes. Baixe uma revisão separadamente se precisar consultá-la.",
              "The profile installs these components. Download an individual revision if you need to inspect it.",
            )}
          </p>
          <ProjectGroup
            {...props}
            projects={tools}
            unavailable={missing}
            internal
          />
        </details>
      )}
    </>
  );
}
function ProjectGroup({
  internal,
  projects,
  unavailable,
  results,
  recover,
  tr,
}: RecoveryProps & { internal?: boolean }) {
  const [picked, setPicked] = useState<number[]>([]);
  const pending = projects.filter(
    (p) => !p.occupied && results[p.index] !== "ok",
  );
  const chosen = pending.filter((p) => picked.includes(p.index));
  return (
    <div className="recovery-projects">
      {!internal && (
        <>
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
        </>
      )}
      {projects.map((item) => {
        const done = results[item.index] === "ok";
        const locked = done || item.occupied;
        return (
          <div key={item.index} className="recovery-project">
            <label>
              {!internal && (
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
              )}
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
      {!internal && (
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
      )}
    </div>
  );
}
