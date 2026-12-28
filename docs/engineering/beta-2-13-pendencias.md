# Beta 2.13 · Pendências para a próxima versão

27/12/2026 · Diretriz para o planejamento da Beta 2.14. A [Beta 2.13](beta-2-13.md) permanece em homologação. Este registro documenta requisitos e decisões a avaliar, sem iniciar implementação, migração ou publicação.

## Adaptive e executores na nuvem

**Decisão do responsável.** O Orquestrador principal, o Adaptive e os executores devem continuar operando com o computador pessoal e a VM Linux Mint desligados. O DevStation deve configurar o acesso e apresentar o andamento. A implantação será gradual. Primeiro, aproveitar a franquia da assinatura existente. Depois, permitir que o usuário conecte uma VPS econômica de sua escolha pelo DevStation. Não contratar infraestrutura ou ativar cobrança adicional automaticamente.

### Configuração pelo DevStation em duas etapas

**Caminho proposto na interface** · Visão geral → OpenClaw Workspace → Ambiente de execução. Essa tela ainda não existe na Beta 2.13.

Separar **Onde roda o Adaptive** (neste computador ou na minha VPS) de **Onde executar cada tarefa** (na máquina do Adaptive ou em um serviço de IA compatível). A seleção do modelo e a autorização de cobrança continuam independentes. Mudar de máquina não deve trocar o plano de IA.

| Momento | Onde roda o Adaptive | Onde rodam as tarefas | Com o PC desligado |
| --- | --- | --- | --- |
| Agora, somente assinatura | Máquina ou VM atual | Recursos incluídos e compatíveis. Priorizar piloto de tarefas remotas pelo Codex Cloud, se habilitado | Uma tarefa remota aceita pode continuar. A coordenação local e novos despachos aguardam a retomada do computador. |
| Após conectar a VPS | Servidor Linux escolhido pelo usuário | No próprio servidor ou em ambientes remotos homologados | O servidor deve acompanhar, delegar, revisar e manter os registros sem o PC, dentro dos limites autorizados. |

- [ ] **Usar somente minha assinatura** como preferência inicial. Verificar sessão, elegibilidade, integração suportada e eventual cobrança por créditos. Se não for possível garantir o modo solicitado, bloquear o envio automático e orientar a verificação. Não comprar créditos, cadastrar chave de API, usar cobrança por consumo nem trocar de provedor implicitamente. Quando faltar franquia, salvar a situação e aguardar disponibilidade ou decisão. [Condições do Codex](https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan).
- [ ] **Conectar minha VPS** sem exigir reinstalação do DevStation. Aceitar endereço, porta, usuário e referência de chave SSH local. Validar a identidade do servidor. Manter segredos fora do histórico, dos logs e dos arquivos de projeto.
- [ ] **Testar conexão e capacidade** sem instalar ou alterar o servidor. Conferir arquitetura, distribuição, espaço, memória, serviços, rede, ferramentas e compatibilidade. Mostrar o plano de instalação e pedir autorização antes de aplicá-lo. Medir um executor antes de sugerir paralelismo maior. Permitir limitar tarefas simultâneas para reduzir a necessidade de hardware.
- [ ] **Preparar VPS** com versões fixadas, armazenamento persistente e acesso privado. Revalidar usuários, GitHub e provedores na máquina de destino, sem assumir que a autorização no PC é transferível. Permitir configurar a VPS e deixá-la inativa até a migração.
- [ ] **Migrar e ativar** após pausar admissões locais, concluir ou reconciliar tarefas em andamento, verificar o backup e restaurar os vínculos. Confirmar a saúde do ambiente em projeto descartável. Garantir um único controlador autorizado por projeto antes de liberar novos despachos. Evitar repetir tarefas ou agendamentos após uma falha.
- [ ] **Voltar ao modo local** após reconciliar o estado mais recente e desativar o controle remoto. Uma falha de conexão não deve ativar automaticamente um segundo controlador. Informar que desconectar o DevStation não cancela a VPS nem sua cobrança.

### Arquitetura para o piloto com VPS

- Hospedar OpenClaw Gateway, Bridge, Adaptive, skills e Control Room em um ambiente Linux persistente na nuvem. O computador pessoal é cliente opcional. A execução parte do servidor e a fila deve sobreviver ao encerramento do navegador ou do terminal.
- Disponibilizar as ferramentas de projeto, o Executor e o Revisor na nuvem. Começar com o adaptador OpenClaw no mesmo servidor, sem dependência de dispositivos do usuário. Validar também o despacho a ambientes gerenciados dos provedores conforme a seção 6. Diferenciar na tela a máquina de execução, o provedor do modelo e a modalidade de cobrança.
- Manter a comunicação interna do Gateway e do painel em loopback. O [Adaptive gerenciado](https://github.com/oliveiraariel/adaptive-ai-orchestrator/blob/2c1bf5b2d078ff06e6cedb155ca92b3372a2e477/src/adaptive_orchestrator/local_gateway.py) recusa um endereço diferente do Gateway local. Com os serviços juntos no servidor, essa proteção continua válida. Para o acesso do cliente, seguir o [guia de acesso remoto do OpenClaw](https://docs.openclaw.ai/pt-BR/gateway/remote) com canal privado autenticado, sem expor diretamente as portas do Gateway ou do Control Room.
- Manter projetos, fila, bloqueios, configurações, histórico e checkpoints em armazenamento persistente. Fazer cópias criptografadas em destino independente. Nenhum arquivo essencial deve existir apenas na VM pessoal ou no ambiente temporário de um provedor.
- Preparar instalação sem desktop no servidor, inicialização após reinício sem login interativo, supervisão das execuções, reconciliação de tarefas pendentes e limites configuráveis de concorrência e gasto. Preservar autorização por projeto, escopos de escrita, revisão independente e pontos de aprovação. Se houver bloqueio, registrar a causa e aguardar sem repetir ações nem trocar automaticamente para uma API paga.

### Teste decisivo antes da homologação

1. Em repositório descartável, autorizar uma execução com duas tarefas em sequência, uma dependente da outra, e revisão independente. Confirmar que o servidor registrou o pedido e iniciou a primeira tarefa.
2. Desligar o PC cliente e sua VM antes do fim da primeira tarefa. Comprovar por eventos do servidor que a segunda tarefa começou depois da desconexão, que a revisão ocorreu e que os resultados foram registrados sem participação do cliente.
3. Reconectar de outro dispositivo e conferir histórico, revisão do código, evidências e estado final no Control Room. Nenhum merge ou cobrança adicional sem autorização.
4. Em ensaio separado, reiniciar o servidor durante uma execução. Verificar a retomada pelo mesmo identificador ou a interrupção segura em caso de ambiguidade, sem duplicar trabalho. Restaurar em outro servidor a partir do backup e repetir a conferência.

**Situação.** Planejamento documental. A instalação da Beta 2.13 continua local. Os testes de Gateway gerenciado, CLI multiagente, pausa, retomada e checkpoints passaram em ambiente isolado (19 testes). Os ensaios de desligamento, implantação e recuperação na nuvem permanecem pendentes.

## Projetos sob demanda, recuperação e sincronização individual

**Objetivo.** Trocar de computador e reencontrar os projetos, as conversas e o progresso sem baixar todos os repositórios. Para desenvolver, preparar os arquivos onde os agentes executam o trabalho. Para edição manual, oferecer uma cópia local quando solicitada. Preservar também o trabalho que ainda não chegou ao GitHub.

### O que existe hoje

- O [DevStation](../../desktop/src-tauri/src/workspace.py) instala o ambiente gerenciado na máquina Linux. A [Bridge](https://github.com/oliveiraariel/ariel-agent-skills/blob/d7d8a589879baccbd4aecbfa266b6e2f6a0b6303/adaptive-orchestrator-bridge/scripts/invoke.py#L1004-L1021) exige uma pasta de projeto existente para orquestrar, continuar ou retomar o trabalho. O Adaptive usa [registros de progresso](https://github.com/oliveiraariel/adaptive-ai-orchestrator/blob/2c1bf5b2d078ff06e6cedb155ca92b3372a2e477/src/infrastructure/project_orchestration_checkpoint.py) em `.adaptive/orchestrations`. A [recuperação](https://github.com/oliveiraariel/adaptive-ai-orchestrator/blob/2c1bf5b2d078ff06e6cedb155ca92b3372a2e477/src/infrastructure/openclaw_gateway_client.py#L235-L238) pode recusar um diretório divergente.
- O [inventário](../../desktop/src-tauri/src/local_backup.py) examina pastas imediatamente abaixo de `~/Projetos`. A [recuperação externa](../../desktop/src-tauri/src/cloud_backup_bridge.py) depende do commit disponível no GitHub e o abre com HEAD destacado. O [arquivo de nuvem](../../desktop/src-tauri/src/cloud_backup_archive.py) inclui o arquivo nativo do OpenClaw e o inventário. Isso deixa lacunas para alterações externas sem commit, commits não enviados e estado do Adaptive fora do arquivo nativo.
- Uma integração com o GitHub pode consultar ou alterar arquivos pela API. Ela não fornece, por si só, uma máquina persistente para os agentes executarem comandos, compilar, testar e manter seus registros.

### 1 · Um só Orquestrador e um catálogo de projetos

- [ ] Manter o Orquestrador como ponto de entrada dos projetos autorizados. Distinguir na interface os diretórios técnicos do Orquestrador, Executor e Revisor. Confirmar que a política principal acompanha a sessão quando a pasta muda.
- [ ] Inventariar projetos registrados no OpenClaw, clones gerenciados, registros do Adaptive e pastas escolhidas, inclusive fora de `~/Projetos` e sem Git. Evitar duplicações e mostrar o que ficou fora da proteção.
- [ ] Identificar projeto e cópia de trabalho separadamente. Vincular sessões, workspace, execuções, máquina, caminho, ID do repositório, remoto sem credenciais, branch, upstream e commit completo. Diferenciar homônimos, forks e cópias em computadores distintos.
- [ ] No primeiro acesso após reinstalação, localizar backups locais e remotos autorizados. Restaurar configurações, catálogo, sessões e vínculos. Oferecer **Baixar quando precisar**, **Restaurar selecionados** e **Restaurar tudo**. Manter visíveis os projetos ainda sem arquivos. Distinguir falta de permissão, rede indisponível e ausência de backup.

### 2 · Onde o trabalho acontece

| Uso | Comportamento proposto |
| --- | --- |
| Perguntas gerais ou consulta de histórico | Abrir a sessão sem exigir cópia do código. |
| Consulta ao GitHub | Ler os dados autorizados pela API quando bastarem para a pergunta. |
| Agentes na VM Linux Mint | Modo local da Beta 2.13. Preservar para compatibilidade e testes, sem exigir a VM no fluxo em nuvem. |
| Agentes em servidor remoto | Alvo prioritário. Preparar o projeto no ambiente de execução remoto, mantendo o PC como cliente opcional. |
| Edição manual ou uso offline | Oferecer **Baixar para este computador**. Quando já existir uma cópia compatível, oferecer **Abrir pasta**. Alertar se houver trabalho concorrente em outra máquina. |

- [ ] Priorizar o modo sob demanda na nuvem. Validar custos, armazenamento, credenciais, disponibilidade e proteção dos dados antes de contratar ou provisionar recursos. Não presumir que uma sessão de chat fornece essa infraestrutura.
- [ ] Antes de delegar, confirmar a identidade do projeto, preparar a revisão escolhida e passar o caminho absoluto existente no ambiente de execução como `--project-root`. Confirmar que cada executor e revisor recebeu o projeto correto. Bloquear ambiguidades. Não usar silenciosamente um diretório técnico.
- [ ] Manter alterações na branch de trabalho. Diferenciar commit e envio ao remoto. Sugerir branch de desenvolvimento e PR em rascunho para marcos autorizados. Nenhum envio de código ou integração na branch principal como efeito de um backup.

### 3 · Proteger o último estado recuperável

- [ ] Oferecer **Proteger projeto**, **Fazer backup agora** e **Preparar troca de computador**. Agendar cópias dos projetos alterados em intervalos configuráveis e ao concluir etapas. Aguardar um ponto consistente sem arquivos em gravação. Mostrar horário da última cópia local, último envio verificado, pendências e exclusões. Avisar antes de apagar uma cópia com alterações ainda não protegidas.
- [ ] Associar o backup do OpenClaw às versões correspondentes dos projetos. Reutilizar dados inalterados e reter as dependências de cada versão restaurável. Falhas parciais preservam a última cópia íntegra. Evitar duplicar dados já presentes no arquivo nativo.
- [ ] Distinguir **Recuperável pelo GitHub**, dependente do remoto, de **Backup independente**, recomendado para projetos ativos ou com estado exclusivo. Este deve recuperar histórico, referências e commits locais mesmo sem acesso ao repositório de código. Proteger também índice, edições posteriores, arquivos novos autorizados, exclusões, checkpoints, resultados, evidências e perfis necessários ao Adaptive. Um [git bundle](https://git-scm.com/docs/git-bundle) sozinho não preserva todo esse estado.
- [ ] Informar a cobertura de stashes, submódulos, LFS, worktrees, repositórios rasos, conflitos, bancos e arquivos externos. Sinalizar cópia parcial quando necessário. Excluir caches e dependências reproduzíveis. Proteger segredos, separar credenciais e revisar arquivos ignorados. Criptografar antes do envio e garantir que a chave possa ser recuperada em outro computador.
- [ ] Reutilizar o destino privado de backup da 2.13 para cópias pequenas, respeitando o limite atual inferior a 2 GiB por arquivo. Avaliar [restic](https://restic.readthedocs.io/en/stable/040_backup.html) com [rclone e Google Drive](https://rclone.org/drive/) para backups incrementais maiores. Manter o destino do backup separado dos repositórios de desenvolvimento.

### 4 · Restaurar primeiro, comparar depois

- [ ] Para um projeto com trabalho pendente, restaurar a cópia protegida antes de incorporar novidades do GitHub. Verificar em área temporária a integridade, a branch, os arquivos e o progresso. Não executar hooks importados automaticamente, sobrescrever pastas ocupadas ou apagar a única cópia. Prever reversão.
- [ ] Reconectar sessões, workspaces e registros por identificador estável, inclusive quando mudam usuário e caminho. Validar versões, referências e autorizações antes de retomar. Preservar conversas e verificações do Adaptive. Quando a execução não for portátil, oferecer continuação vinculada à última etapa aceita. Não repetir ações automaticamente.
- [ ] Permitir recuperar projetos individualmente em backups anteriores. Se existir só o inventário, explicar as limitações e tentar recuperar o commit registrado. A ausência de um projeto não bloqueia os demais.
- [ ] Oferecer **Verificar GitHub** ao abrir o projeto e **Sincronizar este projeto** após mostrar as diferenças. Confirmar conta, remoto e branch. Usar [git fetch](https://git-scm.com/docs/git-fetch) sem alterar arquivos em edição. Exibir separadamente histórico e alterações sem commit. Rever o estado imediatamente antes da ação, com cópia preventiva e confirmação.

| Comparação | Ação sugerida |
| --- | --- |
| Históricos iguais | Continuar e informar eventuais edições locais. |
| Somente o GitHub avançou | Com pasta limpa e tarefas paradas, oferecer [avanço direto](https://git-scm.com/docs/git-merge). |
| Somente a cópia de trabalho avançou | Mostrar commits e oferecer envio autorizado. |
| Ambos avançaram | Preservar ambos, comparar e oferecer conciliação em outra branch. |
| Edições locais pendentes | Preservar edições e adiar integração até revisão. |
| Sem acesso ou sem remoto confirmado | Manter trabalho local disponível e oferecer reconexão ou associação manual. |

### 5 · Evidência preliminar e critérios de aceite

Em um ensaio descartável com Git local, histórico empacotado, diferenças do índice e da pasta de trabalho, arquivo novo e checkpoint sintético gravado pelo Adaptive foram criptografados com o componente GnuPG da 2.13 e copiados entre pastas via rclone. Foram recuperados a branch, o commit não enviado, duas versões do mesmo arquivo, o arquivo novo e o checkpoint. Um arquivo de teste `.env` ficou de fora. A comparação encontrou um commit exclusivo em cada lado sem alterar o trabalho recuperado. O ensaio não usou nuvem real nem retomou uma execução real.

- [ ] Em duas VMs com usuários diferentes, recuperar o catálogo sem baixar todos os repositórios. Abrir um projeto sem alterar os demais. Confirmar pastas homônimas, projeto sem Git, branch, índice, arquivos, sessões e retomada pelo Orquestrador.
- [ ] Simular remoto ausente, transferência interrompida, falta de espaço, senha incorreta, destino ocupado e arquivo danificado. Testar reversão e compatibilidade com a 2.13.
- [ ] Verificar cada situação da tabela com repositórios descartáveis. Medir tempo, tráfego e espaço. Testar separadamente a execução remota antes de oferecê-la.

### 6 · Execução multiagente em ambientes dos provedores

**Parecer de viabilidade.** Manter um Orquestrador principal e o Adaptive como responsável por planejamento, dependências, limites, revisão e retomada. Selecionar separadamente o modelo, o mecanismo de execução, a conta e a máquina que hospeda os arquivos. Se todo o ambiente atual for instalado em outra máquina Linux compatível, a raiz do projeto pode ficar lá. Para distribuir tarefas entre serviços gerenciados independentes, adaptar a integração.

**Diagnóstico da revisão [2c1bf5b](https://github.com/oliveiraariel/adaptive-ai-orchestrator/tree/2c1bf5b2d078ff06e6cedb155ca92b3372a2e477).** O [contrato AgentRuntime](https://github.com/oliveiraariel/adaptive-ai-orchestrator/blob/2c1bf5b2d078ff06e6cedb155ca92b3372a2e477/src/application/agent_runtime.py#L34) já prevê submissão, recuperação, consulta, resultado e cancelamento. A [CLI](https://github.com/oliveiraariel/adaptive-ai-orchestrator/blob/2c1bf5b2d078ff06e6cedb155ca92b3372a2e477/src/adaptive_orchestrator/cli.py#L2618-L2645) exige uma pasta existente e cria um adaptador OpenClaw com armazenamento em arquivos. Em teste isolado, uma pasta inexistente foi recusada. Uma pasta vazia, sem Git, permitiu construir o adaptador e salvar e reler um checkpoint sintético. Isso comprova apenas a inicialização e a persistência básica. As operações que precisam do código ainda exigem acesso à árvore do projeto.

**Piloto com a assinatura, antes da VPS.** Testar primeiro a elegibilidade e o envio de uma tarefa remota sem custo extra. Manter no controlador um diretório privado por projeto para estado e evidências, sem exigir o clone do código na máquina do usuário. Verificar antes quais etapas leem arquivos de engenharia, Git ou o código. Obter os arquivos necessários da revisão autorizada ou executar essas etapas no ambiente de trabalho remoto. Iniciar com uma tarefa de leitura, uma alteração em branch descartável e uma revisão independente. Só depois testar três executores.

| Opção | Capacidade a validar |
| --- | --- |
| [Codex Cloud](https://learn.chatgpt.com/docs/changelog) | Primeiro candidato externo para o piloto com a assinatura, inclusive antes da VPS. Conferir disponibilidade de `codex exec --cloud`, saída JSON, retomada, ambiente autorizado, acesso à revisão, entrega da alteração e limites da conta. A CLI 0.172.0-alpha.2 do ensaio não anunciou a opção em `codex exec --help`. |
| [OpenAI Agents API](https://developers.openai.com/api/docs/guides/agents-api/environments/openai-hosted) | Ambiente hospedado com arquivos e skills por API. Cobrança separada. O [plugin agentsapi do OpenClaw](https://docs.openclaw.ai/plugins/agentsapi) tem restrições de autenticação, cópia de arquivos, skills e delegação. Não assumir que mantém as funcionalidades do perfil existente. |
| [Claude Code em nuvem](https://code.claude.com/docs/en/claude-code-on-the-web) | A opção de terminal usa o repositório atual. Avaliar [Claude Managed Agents](https://platform.claude.com/docs/en/managed-agents/github) para iniciar sessões com repositório e skills sem checkout no PC. Validar acesso e cobrança antes de usar. |
| [Google Antigravity](https://antigravity.google/docs/remote-agents/) | Projetos remotos, GitHub e skills do repositório. Modo remoto sem suporte a `--print` na documentação consultada. Manter como opção assistida até comprovar uma interface automatizável para o ciclo completo. |
| [GitHub Actions](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow) | Alternativa para testes e validações isolados por revisão. Prever permissões mínimas, custos, limites de duração e persistência externa. |

**Requisitos de integração**

- [ ] Criar seleção de adaptador por função, preservando o modo local. Consultar capacidades reais de autenticação, modelo, esforço, repositório, cancelamento, evidências e custo. Recusar opções incompatíveis antes de enviar dados. Não trocar de provedor, modelo ou cobrança sem autorização.
- [ ] Vincular cada tarefa a projeto, commit de base, escopo de arquivos, revisão das skills, critérios, identificador remoto e tentativa. Transmitir apenas dados autorizados. Substituir referências a caminhos inacessíveis por conteúdo ou artefatos recuperáveis. Manter o limite de concorrência e impedir delegação recursiva.
- [ ] Disponibilizar as skills necessárias com versão fixa e testar scripts e dependências. Verificar o que realmente foi carregado. Não depender de credenciais pessoais copiadas, permissões herdadas ou caminhos da máquina anterior.
- [ ] Recolher alteração, comprovantes de execução, arquivos afetados e testes. Conferir revisão, modelo quando exigido, limites de escrita e resultado. Rejeitar evidência insuficiente. Validar o conjunto integrado com testes e revisão somente leitura antes de aprovar. Nenhum merge automático.
- [ ] Registrar progresso, falhas e resultados no Adaptive e no Control Room por um canal autenticado. Após desconexão, localizar a execução anterior antes de repetir o trabalho. Se o controlador estiver desligado, a continuidade de uma tarefa remota não garante o despacho da próxima. Para operação contínua, hospedar também o controlador em ambiente persistente.
- [ ] Testar desligamento do cliente, perda da sessão remota, indisponibilidade de modelo, expiração de autorização, concorrência, custo limite e retomada sem duplicações. Comprovar que o projeto permanece recuperável após o descarte do ambiente remoto.

**Limites do diagnóstico.** Passaram 97 testes direcionados do Adaptive, 56 da Bridge e 81 do Control Room. Não houve chamada de inferência, envio de repositórios a serviços de IA, contratação de infraestrutura ou validação com contas reais. As capacidades dos provedores devem ser reconfirmadas na implementação.
