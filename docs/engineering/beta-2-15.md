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

## Fase 8 · Separação dos projetos e das pastas técnicas

28/12/2026 · Continuação da [fase 7](https://github.com/oliveiraariel/ai-devstation/pull/73).

### Como iniciar um projeto

Em **Visão geral → OpenClaw → Projetos**, selecione uma pasta de `~/Projetos`. Use **Nova sessão** ou **Retomar última sessão**. A seção recolhida **Pastas técnicas dos agentes** serve para consulta. A detecção confere a existência das pastas padrão sem seguir links simbólicos. Ela não atesta o funcionamento de cada agente.

| Pasta em ~/.openclaw | Papel |
|---|---|
| workspace | Orquestrador principal |
| workspace-executor | Execução delegada |
| workspace-reviewer | Revisão independente |

Uma pasta pessoal chamada `~/Projetos/workspace` continua disponível. O DevStation preserva o conteúdo, os nomes, os vínculos de sessão e as políticas dos agentes.

### Recuperação e compatibilidade

- O inventário de backup local separa as pastas reservadas ao Adaptive Orchestrator, ao Control Room e às skills. A identificação usa os nomes de instalação definidos em REPOS, sem distinguir maiúsculas.
- Na recuperação, a seleção em lote contempla projetos pessoais. Para recuperar uma revisão técnica, abra **Repositórios técnicos** e solicite o download individual. Destinos ocupados continuam protegidos.
- A separação ocorre na leitura e mantém os índices originais. Nenhuma conversão de backups é necessária. Os workspaces internos permanecem no backup do OpenClaw.
- No OpenClaw 2026.12.16, listProjectRegistry inclui um registro de origem workspace por agente. O seletor nativo continua mostrando essas pastas. O DevStation oferece a seleção pessoal sem alterar a distribuição do OpenClaw.

### Verificação da fase 8

Passaram 229 testes Python, 128 Rust e 99 Playwright. Repetidos os três cenários de interface de projetos e backup com as novas verificações. Prévia compilada e cargo check nativo aprovado. O ensaio isolado com Gateway e Chromium repetiu a abertura e a retomada da mesma sessão, com as substituições descritas na fase 7. Homologação no Mint e operação com contas reais continuam pendentes.
