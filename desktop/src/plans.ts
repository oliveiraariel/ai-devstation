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
};
export type Plan = {
  id: string;
  pt: string;
  en: string;
  description: string;
  english: string;
  items: string[];
};
export const catalog: Tool[] = data.profiles
  .find((p) => p.id === "adaptive")!
  .tools.map((t) => ({
    ...t,
    group: ["git", "python3", "venv"].includes(t.id)
      ? "Base"
      : ["node", "npm"].includes(t.id)
        ? "Node.js"
        : "OpenClaw",
    project: false,
  }));
function group(
  category: string,
  pt: string,
  en: string,
  names: string,
  requires = "",
  project = false,
) {
  for (const name of names.split("|")) {
    const id = name === "VS Code" ? "code" : name;
    catalog.push({
      id,
      name,
      pt,
      en,
      group: category,
      dependencies: requires ? requires.split("|") : [],
      project,
    });
  }
}
group("Base", "Transferir arquivos", "Transfer files", "curl|wget");
group(
  "Base",
  "Compilar módulos nativos",
  "Build native modules",
  "build-essential|CMake|pkg-config",
);
group("Base", "Gerenciar arquivos compactados", "Manage archives", "zip|unzip");
group(
  "Base",
  "Validar certificados HTTPS",
  "Validate HTTPS certificates",
  "ca-certificates",
);
group(
  "IDE",
  "Editar e depurar código",
  "Edit and debug code",
  "VS Code|VSCodium|Neovim|IntelliJ IDEA|PyCharm|WebStorm|PhpStorm|Eclipse|Android Studio",
);
group("Node.js", "Gerenciar pacotes", "Manage packages", "pnpm|Yarn", "node");
group(
  "JavaScript",
  "Executar JavaScript e TypeScript",
  "Run JavaScript and TypeScript",
  "Deno|Bun",
);
group(
  "Python",
  "Gerenciar ambientes Python",
  "Manage Python environments",
  "uv|Poetry|pip",
  "python3",
);
group("PHP", "Executar aplicações PHP", "Run PHP apps", "PHP");
group("PHP", "Gerenciar pacotes PHP", "Manage PHP packages", "Composer", "PHP");
group("JVM", "Compilar e executar Java", "Build and run Java", "OpenJDK");
group(
  "JVM",
  "Construir projetos JVM",
  "Build JVM projects",
  "Maven|Gradle|Kotlin",
  "OpenJDK",
);
group(
  "SDK",
  "Desenvolver aplicações",
  "Build apps",
  "Go|.NET SDK|Ruby|Elixir|Rust + Cargo|Dart",
);
group(
  "SDK",
  "Desenvolver interfaces multiplataforma",
  "Build cross-platform interfaces",
  "Flutter SDK",
);
group(
  "SQL",
  "Banco relacional",
  "Relational database",
  "PostgreSQL|MariaDB|MySQL|SQLite",
);
group(
  "SQL",
  "Consultar bancos de dados",
  "Query databases",
  "DBeaver|pgAdmin|MySQL Workbench",
);
group("NoSQL", "Armazenar documentos", "Store documents", "MongoDB");
group("NoSQL", "Cache de dados", "Data cache", "Redis|Valkey");
group(
  "API",
  "Testar requisições HTTP",
  "Test HTTP requests",
  "Postman|Insomnia|Bruno|HTTPie",
);
group(
  "DevOps",
  "Executar contêineres",
  "Run containers",
  "Docker Engine|Podman",
);
group(
  "DevOps",
  "Orquestrar serviços locais",
  "Orchestrate local services",
  "Docker Compose",
  "Docker Engine",
);
group(
  "DevOps",
  "Servir aplicações web",
  "Serve web apps",
  "Nginx|Apache HTTP Server|Caddy",
);
group("DevOps", "Gerenciar clusters", "Manage clusters", "kubectl|Helm");
group(
  "Web",
  "Testar interfaces web",
  "Test web interfaces",
  "Firefox|Chromium",
);
function project(category: string, dep: string, names: string) {
  group(category, "No projeto", "In project", names, dep, true);
}
project(
  "Back-end · Node.js",
  "npm",
  "Express|Fastify|NestJS|Koa|Hono|Prisma|TypeORM",
);
project(
  "Back-end · Python",
  "venv",
  "FastAPI|Django|Flask|Django REST Framework|SQLAlchemy|pytest",
);
project("Back-end · PHP", "Composer", "Laravel|Symfony|Slim|PHPUnit");
project("Back-end · JVM", "OpenJDK", "Spring Boot|Quarkus|Micronaut|JUnit");
project("Back-end · Kotlin", "Kotlin", "Ktor");
project("Back-end · C#", ".NET SDK", "ASP.NET Core|Entity Framework Core");
project("Back-end · Go", "Go", "Gin|Fiber|Echo");
project("Back-end · Ruby", "Ruby", "Rails|Sinatra");
project("Back-end · Rust", "Rust + Cargo", "Axum|Actix Web");
project("Back-end · Elixir", "Elixir", "Phoenix");
project(
  "Front-end · Web",
  "npm",
  "TypeScript|Vite|React|Vue|Angular|Svelte|SolidJS|Astro|Preact|Lit",
);
project("Front-end · React", "React", "Next.js|React Router|React Native");
project("Front-end · Vue", "Vue", "Nuxt|Pinia");
project("Front-end · Svelte", "Svelte", "SvelteKit");
project("Front-end · CSS", "npm", "Tailwind CSS|Bootstrap|Sass|PostCSS");
project(
  "Front-end · QA",
  "npm",
  "ESLint|Prettier|Vitest|Jest|Playwright|Cypress|Storybook|Testing Library",
);
project("Front-end · C#", ".NET SDK", "Blazor");
project("Desktop", "npm", "Electron");
project("Desktop", "Rust + Cargo", "Tauri");
project("Desktop", "venv", "PySide6");
for (const [id, extra] of [
  ["Django REST Framework", "Django"],
  ["Angular", "TypeScript"],
  ["Tauri", "npm"],
])
  catalog.find((t) => t.id === id)!.dependencies.push(extra);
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
