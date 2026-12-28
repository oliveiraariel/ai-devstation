# DevStation Beta 2.15

## Fase 7 · Orquestrador central e projetos

28/12/2026 · Continuação da [etapa 6](https://github.com/oliveiraariel/ai-devstation/pull/72). O empacotamento final da 2.14 foi pulado. A identificação instalada continua na Beta 2.13 até a próxima entrega autorizada.

### Fluxo

1. Em **Visão geral → OpenClaw → Projetos**, escolha uma pasta direta de `~/Projetos` ou crie uma vazia. Para um repositório do backup, primeiro use **Recuperar ambiente → Consultar projetos externos** e atualize a lista.
2. **Nova sessão** cria uma conversa do Orquestrador na pasta escolhida. **Retomar última sessão** procura a conversa mais recente compatível entre até 100 sessões do agente principal. Se ela estiver fora da consulta, procure no histórico do OpenClaw. A retomada nunca cria outra sessão automaticamente.
3. Confira o projeto no navegador antes de dar instruções. Se necessário, autentique o navegador com **Abrir ambiente** e retome a sessão. Em caso de resposta perdida, confira o histórico antes de repetir a criação.

### Contrato e limites

O catálogo lê as pastas locais sem executar Git nem criar agentes. Exclui links simbólicos, pastas ocultas e os três repositórios técnicos de REPOS. Aceita até 120 caracteres, começando com letra, número ou sublinhado, incluindo espaços internos, pontos, parênteses e hífens. Não substitui pastas existentes. A pasta define o contexto de trabalho e não oferece isolamento de permissões.

O adaptador usa o Gateway local gerenciado, com destino esperado em loopback. Envia apenas agentId=main e cwd absoluto a sessions.create, sem mensagem. Confere a raiz retornada, runStarted e chave de sessão de painel. Para sessions.list exige correspondência de spawnedCwd e workspaceDir. Somente o identificador validado compõe a rota local do navegador. O painel do DevStation recebe nomes e estados, sem transcrições ou credenciais.

A política instalada continua responsável por encaminhar trabalho autorizado à Bridge com --project-root e o perfil ativo. A seleção não inicia o Adaptive. A fase não altera o seletor interno do OpenClaw nem inclui execução remota ou VPS.

### Validação

Passaram 228 testes Python, 128 Rust e 99 Playwright. Prévia compilada e cargo check do aplicativo nativo concluído. Em ambiente temporário com OpenClaw 2026.12.16, a criação e a retomada apontaram para a mesma sessão e o Chromium exibiu a pasta do projeto. O teste usou autenticação temporária, com verificação do serviço e abertura do navegador substituídas no adaptador. Ficam pendentes o teste no Mint instalado e a delegação com modelo real.
