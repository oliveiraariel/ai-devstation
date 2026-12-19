import data from "./profiles.json";
export const styles = [
  "Original",
  "Precisão",
  "Terminal",
  "Editorial",
  "Industrial",
  "Estúdio",
  "Windows 98",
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
export function resolve(ids: string[], excluded: string[] = []) {
  const set = new Set<string>();
  function add(id: string) {
    if (!index.has(id) || set.has(id)) return;
    set.add(id);
    index.get(id)!.dependencies.forEach(add);
  }
  ids.forEach(add);
  return [...set].filter(id => !excluded.includes(id));
}
export const plans: Plan[] = data.presets;
export function restore(value: string | null): Plan[] {
  try {
    const raw = JSON.parse(value || "[]");
    if (Array.isArray(raw)) {
      const valid: Plan[] = raw.filter(
        (p) =>
          p &&
          typeof p.id === "string" &&
          (p.id.startsWith("user-") ||
            ["beginner", "studies"].includes(p.id) ||
            plans.some((x) => x.id === p.id)) &&
          ["pt", "en", "description", "english"].every(
            (k) => typeof p[k] === "string",
          ) &&
          Array.isArray(p.items) &&
          p.items.length &&
          p.items.every((id: string) => index.has(id)),
      );
      const old = valid.filter(
        (p) => p.id === "beginner" || p.id === "studies",
      );
      const current = valid.filter((p) => !old.includes(p));
      if (old.length && !current.some((p) => p.id === "education")) {
        const base = old.find((p) => p.id === "beginner")?.items ?? [
          "code",
          "python3",
          "venv",
          "SQLite",
          "git",
        ];
        const oracle = old.find((p) => p.id === "studies")?.items ?? [
          "code",
          "Oracle SQL Developer for VS Code",
          "Oracle HR",
        ];
        current.push({
          ...plans.find((p) => p.id === "education")!,
          items: [...new Set([...base, ...oracle])],
        });
      }
      return current;
    }
  } catch {
    /* Ignore corrupted preferences. */
  }
  return [];
}

// Only catalog identifiers are allowed in the read-only Linux command.
// Always pass the current direct items, including temporary profile edits.
export function terminalPlan(items: string[], lang: "pt" | "en") {
  if (!items.length || items.some((id) => !index.has(id))) return "";
  const quote = (id: string) => "'" + id.replaceAll("'", "'\\''") + "'";
  return [
    "devstation-beta-1-10 roadmap --lang",
    lang === "pt" ? "pt-BR" : "en",
    ...items.map((id) => "--item " + quote(id)),
  ].join(" ");
}
