# 11.1 · Perfis, catálogo e aparência

Revisão de 13/12/2026. Atualiza o fluxo da [primeira prévia](11.md). A CLI mantém o catálogo Rust original. A [prévia](../../desktop/src/plans.ts) usa as dependências exportadas pelo Rust para OpenClaw e sugestões locais para o catálogo adicional. Os 137 itens representam escolhas de planejamento. O inventário real e a execução pela interface continuam pendentes.

## Decisões de uso

1. **Preparação** oferece Editar perfil em cada cartão. Salvar grava localmente a definição, inclusive nos quatro perfis iniciais. As caixas de seleção da tela principal continuam temporárias. Restaurar seleção recupera a definição salva. Adicionar perfil começa vazio e Salvar como novo copia a seleção. Cancelar, Esc e fechar descartam o rascunho e preservam a seleção anterior.
2. **Ferramentas** permite buscar no catálogo inteiro, filtrar pela área do perfil, conferir os selecionados e escolher itens avulsos. Para começar vazio, use Limpar seleção ou Adicionar perfil. Salvar como perfil pede nome único e descrição. A seleção vazia não pode ser salva ou confirmada.
3. **Plano de instalação** separa itens diretos e dependências. Concluir revisão libera Iniciar instalação e configuração do ambiente. O HTML mostra uma simulação com os itens do plano, sem executar comandos. Ao retirar uma dependência, a interface pede confirmação antes de remover os itens afetados.
4. **Preparação do sistema** identifica o que verificar antes de instalar. Na integração futura, verificar distribuição, permissões, compatibilidade, origens, versões e conflitos. Exibir as mudanças propostas e pedir autorização antes de aplicá-las. Instalar drivers, alterar PATH, habilitar serviços ou elevar privilégios requer uma justificativa específica. Instalar somente um editor não deve trazer todo o perfil Essencial.
5. **Preferências** guarda localmente Original, Precisão, Terminal (padrão), Editorial, Industrial ou Estúdio. O tema claro ou escuro é independente. Perfis pessoais e preferências dependem do armazenamento local da aplicação ou navegador. Mover o HTML ou limpar dados pode impedir sua recuperação.

## Perfis iniciais

**Essencial** · Prepare o Linux para baixar ferramentas, versionar código e isolar ambientes Python.

Git, Python venv, Python 3, curl, ca-certificates, unzip.

**OpenClaw + Multiagentes** · Coordene agentes com Adaptive Orchestrator, skills e Control Room.

Git, Python venv, Python 3, curl, ca-certificates, unzip, GitHub CLI, Adaptive Control Room, Adaptive Bridge, Adaptive Orchestrator, OpenClaw Gateway, OpenClaw, npm, Node.js, ariel-agent-skills.

**Back-end** · Crie APIs e trabalhe com dados. Comece com Python, FastAPI e SQLite ou troque de linguagem.

Git, Python venv, Python 3, curl, ca-certificates, unzip, FastAPI, SQLite, pytest, Bruno.

**Front-end** · Construa interfaces com React, TypeScript e Vite. Escolha outras opções no catálogo.

Git, Python venv, Python 3, curl, ca-certificates, unzip, React, npm, Node.js, TypeScript, Vite, ESLint, Prettier, Vitest, Chromium.

## Catálogo por área

| Área | Opções |
|---|---|
| API | Postman, Insomnia, Bruno, HTTPie |
| Back-end · C# | ASP.NET Core, Entity Framework Core |
| Back-end · Elixir | Phoenix |
| Back-end · Go | Gin, Fiber, Echo |
| Back-end · JVM | Spring Boot, Quarkus, Micronaut, JUnit |
| Back-end · Kotlin | Ktor |
| Back-end · Node.js | Express, Fastify, NestJS, Koa, Hono, Prisma, TypeORM |
| Back-end · PHP | Laravel, Symfony, Slim, PHPUnit |
| Back-end · Python | FastAPI, Django, Flask, Django REST Framework, SQLAlchemy, pytest |
| Back-end · Ruby | Rails, Sinatra |
| Back-end · Rust | Axum, Actix Web |
| Base | Git, Python 3, Python venv, curl, wget, build-essential, CMake, pkg-config, zip, unzip, ca-certificates |
| Desktop | Electron, Tauri, PySide6 |
| DevOps | Docker Engine, Podman, Docker Compose, Nginx, Apache HTTP Server, Caddy, kubectl, Helm |
| Front-end · C# | Blazor |
| Front-end · CSS | Tailwind CSS, Bootstrap, Sass, PostCSS |
| Front-end · QA | ESLint, Prettier, Vitest, Jest, Playwright, Cypress, Storybook, Testing Library |
| Front-end · React | Next.js, React Router, React Native |
| Front-end · Svelte | SvelteKit |
| Front-end · Vue | Nuxt, Pinia |
| Front-end · Web | TypeScript, Vite, React, Vue, Angular, Svelte, SolidJS, Astro, Preact, Lit |
| IDE | VS Code, VSCodium, Neovim, IntelliJ IDEA, PyCharm, WebStorm, PhpStorm, Eclipse, Android Studio |
| JVM | OpenJDK, Maven, Gradle, Kotlin |
| JavaScript | Deno, Bun |
| NoSQL | MongoDB, Redis, Valkey |
| Node.js | Node.js, npm, pnpm, Yarn |
| OpenClaw | GitHub CLI, OpenClaw, ariel-agent-skills, OpenClaw Gateway, Adaptive Orchestrator, Adaptive Bridge, Adaptive Control Room |
| PHP | PHP, Composer |
| Python | uv, Poetry, pip |
| SDK | Go, .NET SDK, Ruby, Elixir, Rust + Cargo, Dart, Flutter SDK |
| SQL | PostgreSQL, MariaDB, MySQL, SQLite, DBeaver, pgAdmin, MySQL Workbench |
| Web | Firefox, Chromium |

## Critérios para integrar ao instalador

- Oferecer alternativas por linguagem. Não instalar simultaneamente todos os frameworks e servidores. Os requisitos da prévia representam uma rota sugerida, como npm para React. Validar gerenciador, arquivo de bloqueio, versão e diretório antes da execução.
- Separar SDKs e ferramentas da máquina de bibliotecas do projeto. Isolar Python em ambiente virtual. Distinguir criação de projeto de atualização de um existente. Verificar alvos e SDKs extras para dispositivos móveis e desktop.
- Para cada nova integração definir origem confiável, detecção, dependências, conflitos, procedimento de instalação e verificação posterior em Mint e Ubuntu. A lista visual não concede permissão ao executor. A autenticação das contas permanece manual.
- Validar pelo menos seleção avulsa, remoção de dependência, restauração, persistência, teclado, ausência de rede e os seis estilos. Executar npm test em desktop conforme [guia](../../desktop/README.md).

## Referências para a seleção

[Stack Overflow Developer Survey](https://survey.stackoverflow.co/2026/technology/data/web-framework) · [Spring Boot](https://docs.spring.io/spring-boot/installing.html) · [FastAPI](https://fastapi.tiangolo.com/virtual-environments/) · [Laravel](https://laravel.com/docs/installation) · [Vue](https://vuejs.org/guide/scaling-up/tooling.html) · [React](https://react.dev/learn/creating-a-react-app) · [Blazor](https://learn.microsoft.com/aspnet/core/blazor)

## Perfil salvo e seleção da instalação

O título de preparação acompanha o nome do perfil ativo, inclusive quando o usuário o renomeia. A lista de ferramentas usa a seleção atual. Se a lista divergir do perfil, a prévia indica a personalização.

- **Editar perfil** altera o modelo local ao salvar. Os quatro modelos de fábrica têm a ação **Redefinir para o padrão de fábrica**, que recupera nome, descrição e ferramentas no rascunho. Salvar confirma a restauração. Cancelar descarta o rascunho. Os nomes originais ficam reservados para permitir essa restauração.
- **Editar seleção** no plano abre o catálogo com os itens atuais. Aplicar seleção mantém o usuário no plano, atualiza as dependências e exige nova revisão. Cancelar preserva os itens e a revisão anterior.
- **Restaurar seleção** descarta os ajustes temporários e volta ao perfil salvo, com suas personalizações. Trocar de perfil também encerra os ajustes da seleção anterior.
