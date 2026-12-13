import data from "./profiles.json";
export const styles = [
  "Original",
  "Precisão",
  "Terminal",
  "Editorial",
  "Industrial",
  "Estúdio",
];
export type Tool = {
  id: string;
  name: string;
  pt: string;
  en: string;
  dependencies: string[];
  group: string;
  project: boolean;
  origin: string | null;
};
export type Plan = {
  id: string;
  pt: string;
  en: string;
  description: string;
  english: string;
  items: string[];
};
export const catalog: Tool[] = data.choices;
export const index = new Map(catalog.map((t) => [t.id, t]));
export function resolve(ids: string[]) {
  const set = new Set<string>();
  function add(id: string) {
    if (!index.has(id) || set.has(id)) return;
    set.add(id);
    index.get(id)!.dependencies.forEach(add);
  }
  ids.forEach(add);
  return [...set];
}
const base = ["git", "venv", "curl", "ca-certificates", "unzip"];
export const plans: Plan[] = [
  {
    id: "essential",
    pt: "Essencial",
    en: "Essential",
    description:
      "Prepare o Linux para baixar ferramentas, versionar código e isolar ambientes Python.",
    english:
      "Prepare Linux for downloads, version control and isolated Python environments.",
    items: base,
  },
  {
    id: "adaptive",
    pt: "OpenClaw + Multiagentes",
    en: "OpenClaw + Agents",
    description:
      "Coordene agentes com Adaptive Orchestrator, skills e Control Room.",
    english:
      "Coordinate agents with Adaptive Orchestrator, skills and Control Room.",
    items: [...base, "gh", "control-room", "skills"],
  },
  {
    id: "back",
    pt: "Back-end",
    en: "Back-end",
    description:
      "Crie APIs e trabalhe com dados. Comece com Python, FastAPI e SQLite ou troque de linguagem.",
    english: "Build APIs with Python, FastAPI and SQLite or switch stacks.",
    items: [...base, "FastAPI", "SQLite", "pytest", "Bruno"],
  },
  {
    id: "front",
    pt: "Front-end",
    en: "Front-end",
    description:
      "Construa interfaces com React, TypeScript e Vite. Escolha outras opções no catálogo.",
    english:
      "Build interfaces with React, TypeScript and Vite. Explore alternatives in Tools.",
    items: [
      ...base,
      "React",
      "TypeScript",
      "Vite",
      "ESLint",
      "Prettier",
      "Vitest",
      "Chromium",
    ],
  },
];
export function restore(value: string | null): Plan[] {
  try {
    const raw = JSON.parse(value || "[]");
    if (Array.isArray(raw))
      return raw.filter(
        (p) =>
          p &&
          typeof p.id === "string" &&
          (p.id.startsWith("user-") || plans.some((x) => x.id === p.id)) &&
          ["pt", "en", "description", "english"].every(
            (k) => typeof p[k] === "string",
          ) &&
          Array.isArray(p.items) &&
          p.items.length &&
          p.items.every((id: string) => index.has(id)),
      );
  } catch {
    /* Ignore corrupted preferences. */
  }
  return [];
}
