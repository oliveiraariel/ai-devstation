# DevStation Beta 2.15

## Fase 7 · Orquestrador central e projetos

28/12/2026 · Continuação da [etapa 6](https://github.com/oliveiraariel/ai-devstation/pull/72). O empacotamento final da 2.14 foi pulado. Até a fase 11, o pacote manteve a identificação Beta 2.13.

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

## Fase 9 · Adaptive e executores remotos

28/12/2026 · Continuação da [fase 8](https://github.com/oliveiraariel/ai-devstation/pull/74).

**Visão geral → OpenClaw → Execução remota** envia uma solicitação a um servidor Linux previamente preparado com o [receptor do Adaptive](https://github.com/oliveiraariel/adaptive-ai-orchestrator/blob/feat/cloud-projects-9/docs/cloud-runner.md). A opção é experimental. Não provisiona infraestrutura nem transfere contas, tokens ou perfis do cliente.

1. No host configurado como `devstation-cloud`, autorize o repositório e configure o Gateway, o GitHub CLI quando necessário e o perfil de execução. Confirme a identidade SSH antes do primeiro envio.
2. Informe dono/repositório, os 40 caracteres do commit e o objetivo sem segredos. Confira o destino e a possível cobrança antes de confirmar. O trabalho começa na revisão publicada. Arquivos locais não enviados ao GitHub ficam de fora.
3. Guarde o identificador para conferir o estado. O painel lembra o último identificador. Após uma interrupção, reenviar os mesmos dados recupera a reserva. Alterar o objetivo ou a revisão cria outra solicitação.
4. Consulte o Control Room e a pasta da execução no servidor para revisar os resultados. A entrega não automatiza a publicação de alterações. Um estado incerto requer inspeção no servidor.

A conexão usa um comando SSH fixo, sem terminal interativo, agente encaminhado ou aceitação automática de chaves. O JSON segue pela entrada padrão. O cliente valida a resposta e exibe somente o identificador e um estado reconhecido. O servidor conserva os arquivos e checkpoints por execução. A continuidade após fechar o PC requer que o serviço do usuário permaneça ativo no servidor.

O perfil remoto controla as escolhas de modelos. Integrações com assinaturas e a preparação assistida de VPS continuam pendentes nas fases 10 e 11. Nenhuma alteração no instalador.

### Verificação da fase 9

[Adaptive PR #100](https://github.com/oliveiraariel/adaptive-ai-orchestrator/pull/100) com 780 testes aprovados. No DevStation passaram 231 testes Python, 128 Rust e 100 Playwright, além da compilação da prévia e do cargo check nativo. A autenticação da Bridge, a presença do catálogo de skills e a criação de sessão main foram confirmadas em Gateway real isolado. Os testes usaram Git temporário, transporte controlado e simulação da fila, do SSH e dos executores. Ainda é necessária homologação ponta a ponta com um servidor externo e contas reais.

## Fase 10 · Assinaturas e cobrança

28/12/2026 · Continuação da [fase 9](https://github.com/oliveiraariel/ai-devstation/pull/75).

**Provedores e modelos** exibe o plano local informado pelo Gateway quando reconhecido. Para ChatGPT, use a conexão pela conta OpenAI. Para Claude, use o login do Claude CLI na máquina que executará as tarefas e confira a rota claude-cli. O painel distingue assinatura, API e origem desconhecida. A autenticação OAuth sozinha não comprova o plano.

**Execução remota → Verificar assinaturas no servidor** consulta o perfil remoto sem solicitar inferência. O cliente não envia senhas, chaves de API ou tokens dos provedores. A consulta indica ChatGPT, Claude CLI, ambos ou ausência de confirmação. O servidor pode ter contas diferentes das locais. Atualize o [receptor do Adaptive](https://github.com/oliveiraariel/adaptive-ai-orchestrator/blob/feat/subscriptions-10/docs/cloud-runner.md) junto com o cliente.

Por padrão, o servidor verifica os três agentes antes do checkout. Se houver recusa, corrija as contas, as rotas ou os modelos alternativos e reenvie os mesmos dados. Permitir API é uma escolha explícita para uma execução. O cliente pede confirmação e desmarca a opção após o envio confirmado. A mudança de modalidade cria uma reserva distinta. A política de admissão remota não altera conversas locais, testes manuais ou o faturamento do provedor.

A verificação não consulta a franquia restante nem garante custo zero. Confira limites e créditos extras no provedor. Assinatura não fornece hospedagem persistente do Adaptive. O cliente ainda requer um servidor configurado para a execução remota.

Referências consultadas em 28/12/2026 · [OpenAI](https://openai.com/index/devday-2026-recap/) · [OAuth no OpenClaw](https://docs.openclaw.ai/oauth) · [Claude CLI no OpenClaw](https://docs.openclaw.ai/anthropic).

### Verificação da fase 10

[Adaptive PR #101](https://github.com/oliveiraariel/adaptive-ai-orchestrator/pull/101) com 791 testes aprovados. No DevStation passaram 233 testes Python, 128 Rust e 100 Playwright. Prévia compilada e cargo check nativo aprovado. Em ambiente isolado, o Gateway e a CLI do OpenClaw sem contas responderam às consultas de autenticação e o receptor recusou a confirmação de plano. O ensaio não executou inferência. Planos ativos e transporte SSH foram simulados. A validação com contas reais em servidor externo permanece pendente.

## Fase 11 · VPS opcional

Em **Visão geral → OpenClaw → Execução remota → Configurar VPS**, use um [servidor previamente preparado](https://github.com/oliveiraariel/adaptive-ai-orchestrator/blob/feat/vps-11/docs/cloud-runner.md). O uso local permanece disponível.

1. Informe DNS ou IPv4, porta, usuário Linux sem acesso direto como root e o nome do arquivo de identidade em ~/.ssh. A chave deve pertencer ao usuário e ter permissões privadas.
2. Cole somente a chave pública ED25519 do servidor, conferida no console do provedor. Clique em **Testar VPS**. Verifique ferramentas, repositórios, serviços, Gateway e continuidade após desconexão.
3. **Ativar VPS** repete os testes e grava o destino em ~/.config/devstation/vps.json com permissão 0600. O arquivo contém o nome da identidade e a chave pública do servidor. Nenhuma chave privada é copiada.
4. Para remover a configuração local, desative a execução remota ou volte ao alias devstation-cloud. Tarefas existentes continuam no servidor.

A verificação isolada cobriu troca de destino, desativação, permissões, respostas incompletas e caminhos inválidos. O ensaio SSH local usou chaves temporárias e resposta simulada do receptor. A VPS externa permanece sem homologação.

## Fase 12 · Homologação automatizada e instalador

28/12/2026 · Extraia o ZIP e abra **Instalar Devstation Beta 2.15** ou use o DEB diretamente. Feche a versão antiga antes de iniciar a nova. As versões compartilham dados do usuário.

Passaram 236 testes Python, 128 Rust, 100 da interface e 793 do Adaptive. Em ambientes isolados com sistemas de arquivos do Mint 22.3 e Ubuntu 24.04.3, foram verificados instalação limpa, reinstalação, coexistência e transição da 2.13, remoção, integridade dos pacotes e preservação dos dados de teste. A janela instalada foi aberta no Mint com tela virtual de 1280 × 800. O instalador extraído passou em `--verify`.

Ainda falta validar em uma VM completa com as contas reais e, para operação remota persistente, em VPS preparada com o receptor do [Adaptive #102](https://github.com/oliveiraariel/adaptive-ai-orchestrator/pull/102). O teste SSH usou receptor simulado.

### SHA-256 da entrega

```text
16e8c8a991ca72a08d670df782499232128dd03fc61ada55ce5dde8e6209e227  Devstation-Beta-2.15.deb
c89de597f77af7f282cffed493824b5005c0ff69b14621025b83967dd1496dd1  Devstation-Beta-2.15.run
cc92da402963f0f043ec6823895f427c1b49667dd1de4591a9942b0a9e18292f  Devstation-Beta-2.15.zip

```
