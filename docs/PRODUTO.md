# Guia do produto

[Estado documental da Beta 2.9](engineering/auditoria-2-9.md) · O roteiro e as decisões iniciais permanecem como referência. Há 12 fases aceitas. Os guias de entrega e operação são provisórios. A homologação continua aberta.

[Início](../README.md) · [Estado](../STATUS.md) · [Etapas](ETAPAS.md)

Este guia conserva as escolhas da conversa de origem. Serve de entrada para a engenharia. Requisitos formais, modelos e arquitetura serão elaborados apenas em suas etapas autorizadas.

## Decisões de produto

| ID | Diretriz |
|---|---|
| D01 | AI DevStation, repositório público ai-devstation, licença MIT. Orientação inicial em português brasileiro, inglês como segundo idioma. Tema escuro inicial e opção clara. |
| D02 | Público de desenvolvimento de software. Incluir programação convencional e com IA. Excluir catálogo genérico de escritório, entretenimento e multimídia. |
| D03 | Funcionamento independente do OpenClaw. Oferecer OpenClaw e Adaptive como perfis opcionais. A falta de acesso a integrações privadas não deve bloquear a instalação avulsa. |
| D04 | Interface gráfica responsiva com navegação lateral, pesquisa, ícones, cartões compactos e evolução visual. Compartilhar a lógica com uma interface de terminal para máquinas sem desktop. |
| D05 | Suportar instalação individual, seleção múltipla e preparação por perfil. O usuário deve poder optar entre execução manual guiada e automática. |
| D06 | Oferecer instalação preservando componentes compatíveis e instalação limpa. Na limpeza, separar reinstalação de programas e remoção opcional de configurações, com confirmação por item. |
| D07 | Priorizar Linux Mint e Ubuntu com Cinnamon e GNOME. Preparar adaptação a outras famílias e ambientes conforme custo e testes. Declarar compatibilidade somente com evidência. |
| D08 | Desenvolver o produto completo em entregas pequenas, verificáveis e autorizadas individualmente. O responsável controla o início de cada etapa. |

## Como deverá funcionar

**Ao abrir.** Detectar distribuição, versão, arquitetura, desktop, ferramentas presentes, origem dos pacotes, dependências, serviços e configuração relevante para o perfil. Distinguir ausente, incompatível, desatualizado, pronto e desconhecido. Sem rede, mostrar o momento da última consulta. Não instalar nada ao diagnosticar.

**Catálogo.** Oferecer pesquisa, categorias, favoritos, filtros de estado e seleção múltipla. Cada cartão identifica a ferramenta, ícone com licença adequada, finalidade, fonte, versão local, candidata compatível, dependências, ações e resultado do último teste. Usar identificadores de pacotes e fontes confiáveis. Quando uma fonte não informar tamanho ou versão, exibir a limitação.

**Instalação avulsa.** Permitir instalar somente VS Code ou um conjunto selecionado. Apresentar dependências inevitáveis e efeitos adicionais antes da confirmação. Não acionar preparação global, ajustes ou autenticações sem relação com o pedido.

**Manual guiado.** Mostrar o que falta, motivo, instruções copiáveis, dependências e como verificar. Permitir execução externa, nova detecção ou delegação de um passo. Recalcular o restante sem repetir trabalho validado.

**Automático.** Apresentar o plano antes de aplicar mudanças. Após consentimento, executar na ordem das dependências, pausar para intervenção necessária e verificar cada resultado. Uma falha bloqueia apenas os passos dependentes quando for seguro continuar. Oferecer tentativas limitadas, diagnóstico, retomada após reinício e relatório final.

**Instalação limpa.** Delimitar a operação aos componentes escolhidos. Preservar Python da distribuição, projetos, dados pessoais, credenciais e trabalho Git pendente. Inventariar vínculos de serviços e runtimes. Mostrar a previsão de remoções, cópia e reversão. A exclusão opcional de configurações exige consentimento específico. Não prometer reversão quando tecnicamente indisponível.

**Progresso gráfico.** Exibir indicador circular geral, barras por categoria e linha de etapas com ícones. Diferenciar aguardando, consultando, baixando, instalando, testando, validado, atualizado, aguardando usuário, falhou, bloqueado e ignorado. Oferecer detalhe expansível, texto além da cor e navegação por teclado. Usar indicador indeterminado quando faltar medição real. Um pacote instalado com serviço quebrado ainda requer atenção.

## Áreas e catálogo pretendidos

- Visão geral, preparação, catálogo, linguagens e frameworks, IA, roteiro de instalação, ajustes, atualizações, contas, diagnóstico, reparação, backup, histórico e preferências.
- Perfis essenciais, web, frontend, backend, full stack, Java, Python, PHP, JavaScript/TypeScript, C/C++, Rust, bancos, mobile, DevOps, desenvolvimento remoto, IA local, OpenClaw e Adaptive completo. Salvar, importar e exportar perfis personalizados sem segredos.
- Exemplos de ferramentas incluem Git, GitHub CLI, VS Code, Docker, Podman, JDK, Maven, Gradle, Composer, Node.js, Python, PostgreSQL, MariaDB, DBeaver e Playwright. A lista orienta a investigação de fontes, sem garantia antecipada de disponibilidade.
- Ajustes de desenvolvimento, caminhos, variáveis, portas, serviços, recursos e preferências do desktop. Explicar efeitos, compatibilidade, necessidade de reinício e possibilidade de desfazer cada ajuste.
- Distribuição desejada por pacote instalável integrado ao menu e comando curto verificável. Atualizar catálogo e programa de forma independente, verificando origem e integridade de ambos.

## Perfil opcional Adaptive

Considerar os componentes [orquestrador](https://github.com/oliveiraariel/adaptive-ai-orchestrator), [skills](https://github.com/oliveiraariel/ariel-agent-skills) e [Control Room](https://github.com/oliveiraariel/adaptive-control-room). Detectar permissões e disponibilidade sem presumir visibilidade pública. O produto deve funcionar mesmo sem esses repositórios.

O roteiro desse perfil deverá prever ferramentas Linux, Git, autenticação GitHub quando necessária, Python isolado, Node compatível, OpenClaw, Gateway, catálogo de skills, ponte, Control Room, serviços de projetos, Git Sync opcional e testes. Verificar se terminal e serviços utilizam runtimes compatíveis. Diferenciar funcionamento local de confirmação remota. Não autorizar publicação automática em nome do usuário.

Autenticar somente quando a dependência exigir. Exemplo de sequência é GitHub antes de recursos privados e provedor de IA depois do OpenClaw. Usar os fluxos oficiais. Não recolher senhas pessoais nem gravar tokens em logs, perfis ou Git. Separar testes locais dos que consomem cota ou geram custo.

## Direção técnica para avaliar na fase 09

Rust no núcleo, Tauri, React e TypeScript no desktop, SQLite para estado recuperável e JSON com contratos validados para o catálogo. Avaliar Polkit com executor privilegiado restrito. A interface deve operar como usuário comum. Um catálogo baixado não pode autorizar comandos administrativos arbitrários. O aplicativo empacotado deve iniciar sem exigir a instalação prévia de ferramentas de compilação.

Planejar adaptadores APT, DNF, Pacman, Zypper e Flatpak. Avaliar Snap onde habilitado, pacotes oficiais, GitHub Releases, npm, ambientes Python e Git. Para KDE Plasma, XFCE, MATE e LXQt, distinguir instalação de programas da compatibilidade dos ajustes gráficos. Planejar DEB primeiro, RPM e outros formatos após validação.

## Pontos reservados às próximas fases

- V e P devem definir o resultado mínimo da primeira versão e a prioridade dos perfis.
- 02 e 03 devem identificar casos de conflito, operação sem rede, política de dados e critérios de sucesso, incluindo intervenções humanas.
- 08 e 09 devem justificar privilégios, persistência, versões suportadas, procedência de pacotes e recuperação.
- 12 e 13 devem distinguir distribuição detectada de distribuição homologada e autorização para publicar de aceite técnico.
