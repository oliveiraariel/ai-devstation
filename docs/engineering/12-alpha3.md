# Alpha 3 · Ensaio de instalação e preparação

Versão 0.1.0-alpha.3 para VM descartável. A Beta depende de validação no Linux Mint 22.3 Cinnamon e Ubuntu 24.04 GNOME em x86-64. A distribuição é experimental. O [SHA-256](../../packaging/alpha3/SHA256SUMS) e a assinatura com chave temporária permitem conferir o pacote contra o manifesto desta revisão. A chave ainda não possui uma cadeia de confiança de produção.

## Teste no Mint

1. Salve um snapshot, feche o DevStation, extraia o ZIP em uma pasta nova e abra **Instalar AI DevStation** com **Executar**. Confira a marca e a versão antes de instalar. O instalador utiliza Python 3 e GTK 3, valida os arquivos e executa a consulta de versão.
2. Confira o menu e a área de trabalho. O atalho depende da pasta configurada pelo ambiente e de um nome livre. O programa fica em `~/.local/opt/ai-devstation`. Verifique se os seus perfis anteriores continuam disponíveis.
3. Escolha Git em Ferramentas. Confira as dependências e versões. Cancele a autorização e confira a indicação de falha. Repita autorizando e confira a nova leitura e o histórico. A autorização do Linux é necessária para o APT. Um plano com remoções, atualização de pacotes instalados ou resolução incompleta bloqueia o grupo APT.
4. Teste o VS Code já existente e o perfil Essencial. Confira o resultado individual de cada item. O inventário inicial acompanha sete ferramentas. Operações independentes podem continuar após uma falha. O lote não possui reversão integral.
5. Em Estudos, revise as opções de programação, algoritmos e SQL. Reserve pelo menos 15 GiB livres para testar o Oracle em separado. A configuração local utiliza Podman, volume persistente, porta 1521 local e confirmação adicional. Proteja o arquivo de credenciais em `~/.local/share/ai-devstation/oracle-hr.txt`. Evite compartilhar capturas com senhas. Restaure o snapshot da VM ao fim do ensaio.

## Alcance e pendências

As bibliotecas de projeto usam uma pasta nova em `~/DevStation-Projeto-*`. Alguns gerenciadores exigem ferramentas prévias. Pacotes npm sem scripts de instalação podem exigir etapas adicionais. As rotas de repositório obtêm código e preservam configurações externas. Contas, serviços, variáveis específicas de cada projeto e execução de todas as ferramentas ainda precisam de validação.

Foram executados 119 testes Rust, 35 Python e 48 de interface. O teste gráfico em Debian isolado cobriu a instalação e a abertura. Os testes com dependências simuladas não validam downloads reais, autorização no Mint ou uso do Oracle. Há 130 rotas programadas com escopos distintos e 12 orientações externas.

## Catálogo por mecanismo

### .NET · 3

ASP.NET Core, Blazor, Entity Framework Core

### APT · 41

.NET SDK, Apache HTTP Server, build-essential, ca-certificates, Caddy, CMake, Composer, curl, Docker Compose, Docker Engine, Elixir, gh, git, Go, Gradle, Helm, HTTPie, Kotlin, kubectl, MariaDB, Maven, MySQL, Neovim, Nginx, OpenJDK, PHP, pip, pkg-config, Podman, Poetry, PostgreSQL, python3, Redis, Ruby, Rust + Cargo, SQLite, unzip, Valkey, venv, wget, zip

### Cargo · 2

Actix Web, Axum

### Composer · 4

Laravel, PHPUnit, Slim, Symfony

### Flatpak · 16

Android Studio, Bruno, Chromium, DBeaver, Eclipse, Firefox, Google Chrome, Insomnia, IntelliJ IDEA, MySQL Workbench, pgAdmin, PhpStorm, Postman, PyCharm, VSCodium, WebStorm

### GitHub · 3

adaptive, control-room, skills

### Go · 3

Echo, Fiber, Gin

### Guide · 12

bridge, Dart, Flutter SDK, gateway, JUnit, Ktor, Micronaut, MongoDB, Phoenix, Quarkus, Spring Boot, SQLcl

### Node.js · 2

node, npm

### Oracle · 2

Oracle AI Database Free, Oracle HR

### Python · 7

Django, Django REST Framework, FastAPI, Flask, PySide6, pytest, SQLAlchemy

### Ruby · 2

Rails, Sinatra

### VS Code · 2

code, Oracle SQL Developer for VS Code

### npm · 37

Angular, Astro, Bootstrap, Cypress, Electron, ESLint, Express, Fastify, Hono, Jest, Koa, Lit, NestJS, Next.js, Nuxt, Pinia, Playwright, PostCSS, Preact, Prettier, Prisma, React, React Native, React Router, Sass, SolidJS, Storybook, Svelte, SvelteKit, Tailwind CSS, Tauri, Testing Library, TypeORM, TypeScript, Vite, Vitest, Vue

### npm-user · 5

Bun, Deno, openclaw, pnpm, Yarn

### pip-user · 1

uv
