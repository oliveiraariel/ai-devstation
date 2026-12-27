# DevStation Beta 2.13 em desenvolvimento

## Integração e instalador candidato

Etapa 8 · 27/12/2026 · Versão interna `2.13.0-beta.1` · Pacote amd64 `devstation-beta-2-13` versão `2.13.0~beta.1`. O candidato foi compilado e entregue em caráter privado. A homologação final continua aberta. Os registros abaixo desta seção descrevem os resultados de cada etapa na época dos testes.

### O que mudou

O assistente agora identifica também as Betas 2.9 a 2.12. A lista de versões anteriores ganha rolagem quando necessário. Todas começam desmarcadas. Para remover uma versão antiga, o assistente exige seleção, confere se há executáveis em uso e espera a instalação da nova versão terminar com sucesso. Só limpa o atalho antigo se identificar o destino do link ou a marca da versão no arquivo do usuário. As versões compartilham dados. Feche uma antes de abrir outra.

### Validação do candidato

| Verificação | Resultado e limites |
| --- | --- |
| DevStation | 219 testes Python, 128 Rust do núcleo e CLI, 2 Rust do desktop e 88 Playwright na prévia com integração nativa simulada. Total de 437. |
| Componentes integrados | 770 testes Adaptive, 56 Bridge e 81 Control Room. Total geral de 1.344 testes aprovados. |
| Instalador | AppStream, lançadores, manifesto, versão e ciclo dpkg em raiz temporária aprovados. A janela GTK real fechou pelo botão OK no sucesso e ofereceu nova tentativa ou fechamento na falha. As operações privilegiadas desse ensaio gráfico foram simuladas. |
| Pacotes | APT real com repositório local em duas raízes descartáveis. Instalação limpa, reinstalação, remoção, nova instalação e purge. A 2.13 também funcionou ao lado da 2.12 recompilada de `22593d6` e após a remoção desta. As somas dos arquivos sintéticos de configuração, projeto e histórico permaneceram iguais. CLI, `dpkg -V`, `ldd -r`, `apt-get check` e `dpkg --audit` passaram. |
| Atualização do workspace | Com cópias locais das revisões fixadas nas duas versões, a função de atualização preservou os diretórios anteriores do Adaptive e das Skills. Os três resumos de conteúdo coincidiram com as revisões esperadas (Adaptive `2c1bf5b2`, Skills `d7d8a589` e Control Room `38991c34`). A preparação do ambiente Python e a consulta de tarefas ativas foram simuladas. |
| Desktop instalado | O binário Tauri de cada raiz abriu a Visão geral em Xvfb a 1280 × 800 como usuário comum. O inventário identificou a distribuição e a arquitetura. A compatibilidade ficou indeterminada pela ausência da sessão de desktop. |
| Recuperação | OpenClaw 2026.12.16 e GnuPG reais em dois diretórios pessoais temporários. Um arquivo e um banco SQLite de projeto foram recuperados na área de preparação. O teste verificou a configuração e as instruções do perfil Equilíbrio no destino, sem ativar as rotas personalizadas da origem. Sem envio ao GitHub ou substituição do ambiente ativo. |
| Provedores | Dois provedores simulados localmente, sem custo. Inventário sem inferência e respostas 200, 401, 429 e 503. Em outro ensaio, o Gateway real distribuiu três tarefas simultâneas entre três provedores simulados. Após reiniciar o Gateway, permaneceram disponíveis o perfil, o catálogo com as rotas, os três provedores configurados, o arquivo do projeto e as três sessões do executor. O ensaio simulou a supervisão de serviços e a disponibilidade da Bridge. |

A primeira raiz usa Ubuntu Base 24.04.3. A segunda usa a mesma base com os pacotes oficiais `base-files` e `mint-info-cinnamon` do Linux Mint 22.3. O ambiente tem apenas um UID e um GID mapeados. Na preparação das dependências, foram necessários usuários de serviço locais, ajustes de propriedade simulados e inclusão da documentação do pacote no dpkg. O APT foi limitado aos arquivos locais. As raízes não executam um sistema completo com systemd, Polkit, cofre, GNOME ou Cinnamon. Os testes de pacotes não substituem a homologação nas VMs.

### Conferência dos arquivos privados

O ZIP contém somente **Instalar Devstation Beta 2.13**, idêntico ao `.run`. O pacote incorporado é idêntico ao DEB avulso. O verificador rejeitou uma cópia truncada antes de instalar. Extraia e execute esse arquivo para usar o assistente. Em caso de bloqueio, abra as propriedades do arquivo extraído e permita a execução. O `.deb` é a alternativa para instalação direta pelo gerenciador de pacotes. Escolha um único método.

```text
54c52d52eba5622272f2921ac868dd09ba303ad38f71ef837a547aa85db19d28  Devstation-Beta-2.13.deb
f297f092ca6d1078222a272e2d432c61eb7a417b8a6b4e871960f9a775afeaea  Devstation-Beta-2.13.run
7562a649dabbc31314f63d4718536a07e431b939a16f6dbaf2c11c33623d678a  Devstation-Beta-2.13.zip
```

Essas somas se aplicam somente a esta compilação. Para conferir um arquivo individual, execute `sha256sum Devstation-Beta-2.13.zip` com o nome correspondente. Com os quatro arquivos juntos, use `sha256sum -c Devstation-Beta-2.13.sha256`. O comando `bash Devstation-Beta-2.13.run --verify` verifica a identidade e o conteúdo incorporado sem instalar. Não há assinatura de distribuição.

### Roteiro para encerrar a homologação

1. Em VMs descartáveis do Mint 22.3 Cinnamon e Ubuntu 24.04 GNOME, testar primeiro em instalação limpa e depois com a Beta 2.12 anterior e dados de teste. Conferir o pedido de senha, fechamento da janela, atalho, menu, versão, reinstalação e remoção seletiva. No Mint, fechar e reabrir o Gerenciador de Aplicativos para atualizar a lista. Procurar também por `devstation-beta-2-13`.
2. Instalar o perfil OpenClaw + Subagentes ou reparar o ambiente gerenciado da 2.12. Conferir serviços de usuário, Bridge e Control Room após sair da sessão e reiniciar a VM. Verificar a preservação de alterações locais e a reversão em caso de falha.
3. Com contas de teste autorizadas, conferir cofre, login pelo navegador, troca e revogação do GitHub. Validar backup privado criptografado, agendamento e restauração em uma segunda VM. Conferir projetos, sessões, histórico, arquivos externos e cópia preventiva.
4. Reautenticar os provedores permitidos. Conferir as oito funções, restrições de cobrança, retomada de um projeto e registros de modelos após reinício. Só testar inferência comercial com autorização. Registrar evidências sem credenciais.
5. Revisar a cadeia de PRs [#58](https://github.com/oliveiraariel/ai-devstation/pull/58) a [#64](https://github.com/oliveiraariel/ai-devstation/pull/64), esta etapa e a [Adaptive #99](https://github.com/oliveiraariel/adaptive-ai-orchestrator/pull/99). Na conferência inicial das oito PRs anteriores, as bases estavam alinhadas e o GitHub indicava ausência de conflitos. Revalidar as revisões fixadas no momento da integração. A publicação depende da aprovação do responsável.

## Perfis de execução

Etapa 7 · 27/12/2026 · [DevStation #64](https://github.com/oliveiraariel/ai-devstation/pull/64) sobre a [etapa 6](https://github.com/oliveiraariel/ai-devstation/pull/63) · [Adaptive #99](https://github.com/oliveiraariel/adaptive-ai-orchestrator/pull/99) em revisão.

### Configuração

1. Em **Visão geral → OpenClaw Workspace**, use **Reparar** se o Adaptive gerenciado ainda for o da Beta 2.12. A atualização compara a árvore de fontes com a revisão conhecida, prepara o novo ambiente Python e conserva o anterior em `adaptive-2.12.saved`. Se houver edições locais nas fontes, a troca é bloqueada. O ambiente legado 2.9 fica fora da migração.
2. Conecte as contas em **Provedores e modelos**. Abra **Perfis de execução** ao final da instalação ou na Visão geral. Crie um perfil ou duplique **Equilíbrio**. Informe nome e finalidade. O perfil original e o ativo ficam protegidos contra edição e exclusão. Os demais podem ser editados ou excluídos.
3. Cada linha combina provedor, modelo e nível de raciocínio. O seletor consulta `models.list` no Gateway local e filtra opções indisponíveis ou sem nível confirmado. Substitua manualmente as opções marcadas com alerta. Atualizar o catálogo não executa inferência.
4. Salve, confira as oito escolhas e ative. Para perfis personalizados, a autorização abrange possíveis cobranças de API e uso de franquia pelas contas configuradas para esses modelos. Não há seleção de uma conta individual dentro do mesmo provedor. Para voltar ao Equilíbrio, selecione-o e ative com uma única conta OAuth OpenAI válida.
5. Abra uma nova conversa ou projeto. Sessões existentes podem ter uma escolha própria. Em **Últimas execuções verificadas**, confira até 12 registros recentes do Adaptive, com hora, função e modelo. A lista não inclui mensagens ou credenciais. O chat comum usa o padrão do Gateway e não entra nesse histórico de execuções do Adaptive.
6. **Exportar** exibe JSON para copiar. **Importar** recebe o JSON de um perfil com nome exclusivo. Os campos aceitos são versão, nome, finalidade e as oito rotas com modelo e nível. O arquivo não inclui autorização, credenciais ou histórico. Não coloque segredos nos nomes. Uma escolha ausente no destino precisa ser substituída antes de ativar.

### Execução e recuperação

| Função | Agente e regra |
|---|---|
| Conversa | Padrão de novas sessões do agente principal |
| Planejamento | Sessão própria do planejador |
| Executores 1, 2 e 3 | Sessões isoladas do executor. A próxima tarefa ocupa uma vaga livre |
| Especialista | Recuperação dentro do limite de três vagas por orquestração |
| Execução direta | O responsável assume a unidade de trabalho conforme as regras do Equilíbrio |
| Revisão independente | Agente revisor com acesso de leitura e sem delegação |

A [revisão 2c1bf5b do Adaptive](https://github.com/oliveiraariel/adaptive-ai-orchestrator/commit/2c1bf5b2d078ff06e6cedb155ca92b3372a2e477) implementa o [contrato v1](https://github.com/oliveiraariel/adaptive-ai-orchestrator/blob/2c1bf5b2d078ff06e6cedb155ca92b3372a2e477/docs/devstation-routes.md). A Bridge conserva o perfil de agendamento Equilíbrio e os agentes originais. A configuração personalizada sobrepõe as escolhas de modelo e nível. Cada tarefa verifica a sessão antes do envio e o comprovante do Gateway no retorno. Se o comprovante faltar na recuperação, o Adaptive exige metadados da resposta na mesma sessão. Uma divergência interrompe o fluxo. As rotas personalizadas não permitem fallback automático para outro modelo.

O diretório local `~/.config/adaptive-ai-orchestrator/routes-v1` mantém os perfis, a seleção ativa e as revisões já autorizadas. O checkpoint guarda a referência SHA-256. Trocar o perfil ativo ou excluir uma definição antiga conserva as revisões necessárias à retomada. Uma referência ausente ou alterada impede a retomada. A restauração do OpenClaw conserva o perfil autorizado na máquina de destino. Exportar o JSON de um perfil não migra a autorização de um projeto antigo.

A ativação aguarda o catálogo e a manutenção inicial do Gateway por tempo limitado. Se houver tarefas em andamento, a operação é recusada. O serviço gerenciado reinicia, a Bridge é verificada e o catálogo é conferido por agente. Em caso de falha durante a aplicação, o adaptador tenta restaurar os arquivos anteriores e o serviço. Uma falha de recuperação é informada separadamente.

### Evidências e limites da etapa 7

- Passaram 218 testes Python, 128 Rust do núcleo, 2 Rust do desktop e 88 Playwright do DevStation. Os 770 testes do Adaptive e os 56 da Bridge também passaram. Total de 1.262 testes. O desktop compilou em desenvolvimento com o protocolo nativo. A interface automatizada usa uma simulação do IPC.
- Para repetir o ensaio em Linux descartável, use o OpenClaw 2026.12.16 no PATH, o Adaptive da revisão indicada com dependências Gateway no Python e a porta 18789 livre. Na raiz do DevStation, execute `python3 tools/check_role_profiles.py`. O teste usa dados temporários e três provedores HTTP locais. Ativou o perfil, reiniciou o Gateway, verificou os catálogos dos agentes e comparou as rotas persistidas com as lidas pelo Adaptive. Cada uma das três vagas recebeu o modelo esperado e enviou uma requisição ao destino previsto. O ensaio controla o processo do Gateway diretamente e simula as verificações de instalação, systemd e Bridge.
- O primeiro ensaio revelou que a saúde do Gateway pode ficar disponível antes do catálogo e do fim da manutenção. A implementação agora aguarda essas fases. A verificação da revisão independente também passou a manter o identificador da tarefa separado da chave de sessão. Um teste de regressão cobre sua retomada.
- A atualização das árvores reais de fontes foi ensaiada em diretório temporário com preparação do ambiente Python simulada. Testes isolados cobrem edição local, bloqueio por trabalho ativo, recusa de cobrança não autorizada, dados de importação inválidos, níveis incompatíveis, revisão ausente ou adulterada, falha de ativação e preservação da configuração do destino na restauração.
- A validação com contas comerciais, a execução completa de um projeto pela interface, a recuperação entre máquinas e a instalação em Mint e Ubuntu continuam na etapa 8. Sem publicação de instalador.

## Provedores e modelos

Etapa 6 · 27/12/2026 · Implementação em revisão na [PR #63](https://github.com/oliveiraariel/ai-devstation/pull/63)

### Conectar ou recuperar contas

1. Na conclusão da instalação ou em **Visão geral → OpenClaw Workspace**, abra **Provedores e modelos**. Depois de restaurar um backup, consulte as contas nesse mesmo painel. A data exibida indica quando o DevStation consultou o OpenClaw. O catálogo pode vir do cache.
2. Selecione um provedor. O painel reúne os perfis do agente `main`, os métodos declarados pelo Gateway local e os modelos da instalação. Mostra a situação de cada credencial sem exibir e-mail, identificador de perfil, token ou chave. A numeração das contas vale para a consulta atual. Uma credencial configurada pode ter expirado ou ter sido revogada. Confira as indicações de expiração, recusa ou espera antes de refazer o login.
3. Use **Conectar pelo navegador**, **Reautenticar no navegador** ou **Gerenciar contas no navegador**. Confira o agente `main` na página oficial do OpenClaw. Escolha o método nessa página. Só informe segredos ao fluxo oficial. O DevStation não solicita colagem de tokens. Para adicionar outras contas, volte e selecione outro provedor. O painel tenta atualizar a lista ao recuperar o foco. Use **Atualizar contas e modelos** se necessário.
4. Para o perfil gerenciado anterior, **Vincular ao Equilíbrio** confirma o vínculo com uma única conta OAuth OpenAI válida, verifica o modelo dos três agentes e pode reiniciar o Gateway. As demais contas ficam disponíveis para configuração no OpenClaw. Para escolher os modelos por função, abra **Perfis de execução**.
5. Se o Gateway estiver parado ou não anunciar métodos gráficos, o catálogo local ainda pode ser consultado. Nenhum terminal é aberto. Confira o serviço em **Verificar** e tente novamente. O gerenciador depende do Gateway gerenciado em loopback na porta 18789, do navegador padrão e da Control UI local.

### Credenciais, cobrança e inferência

- A consulta normal lê `models status` e `models list --all` do agente principal e as capacidades de `models.authStatus`. Não solicita inferência. Uma chave de API pode ser cobrada por uso. OAuth sozinho não identifica uma assinatura. A interface só indica assinatura quando recebe evidência de plano reconhecida. Na ausência de dados suficientes, a cobrança fica desconhecida.
- Um modelo listado pode não estar disponível. A indicação de disponibilidade vem do OpenClaw e não comprova uso. O botão **Testar inferência** pede confirmação antes de chamar `models status --probe --probe-provider`. O OpenClaw escolhe os modelos, podendo testar várias credenciais do provedor. O limite solicitado é de 16 tokens por resposta, sem garantia de custo. O resultado identifica o modelo efetivamente testado e a hora. Trocar de provedor ou atualizar o painel limpa a verificação anterior.
- Na Control UI oficial, a opção de testar e usar também pode consumir franquia e selecionar um modelo. Para apenas autenticar, use o fluxo de conexão. A seleção no painel do DevStation não altera os modelos.
- A abertura no navegador usa o acesso temporário emitido por `dashboard --json --browser-only`. O adaptador valida o destino local e passa o endereço ao lançador do sistema pela entrada padrão. O endereço de acesso temporário não retorna à interface Tauri.

### Evidências e limites da etapa 6

- Ambiente isolado com OpenClaw 2026.12.16 e Gateway real. O Chromium de teste abriu as páginas de conexão da OpenAI e Anthropic. O Gateway também anunciou OAuth e chave de API para Google e código de dispositivo para MiniMax Portal. Não anunciou login gráfico para Moonshot/Kimi. As opções podem variar por instalação. O teste usou o Chromium automatizado no lugar do navegador padrão do desktop.
- Com o OpenClaw no PATH, rode `python3 tools/check_model_providers.py` na raiz. O ensaio usa duas rotas locais compatíveis com a API de chat, respostas sintéticas e chaves descartáveis. Confere o inventário sem pedidos de inferência, o destino e a credencial selecionados, sucesso e respostas HTTP 401, 429 e 503. O OpenClaw pode classificar 503 como limite. Quando há código HTTP explícito, o painel indica indisponibilidade. A suíte cobre expiração e reautenticação com dados simulados.
- Passaram 206 testes Python, 128 testes Rust do núcleo e CLI, 1 teste nativo do desktop e 87 testes Playwright na prévia com integração simulada. O desktop Tauri foi compilado em desenvolvimento com GTK e WebKitGTK. A homologação na etapa 8 inclui sessão gráfica do Mint e Ubuntu, navegador padrão, login e renovação com contas autorizadas, validação de planos, franquias e teste opcional com serviços comerciais. Nenhum segredo pessoal ou saldo de API foi usado. Sem instalador nesta etapa.

Referências consultadas em 27/12/2026 · [Modelos e comandos](https://docs.openclaw.ai/cli/models) · [Autenticação](https://docs.openclaw.ai/concepts/oauth) · [Painel local](https://docs.openclaw.ai/cli/dashboard).

## Backup criptografado em nuvem

Etapa 5 · 26/12/2026 · Implementação em revisão na [PR #62](https://github.com/oliveiraariel/ai-devstation/pull/62) · [Plano de oito etapas](beta-2-13-plano.md)

### Criar e conferir uma cópia

1. Instale o perfil gerenciado do OpenClaw e conecte o GitHub. Em **Visão geral → OpenClaw Workspace → Backup em nuvem**, confira a conta. O painel procura o destino da agenda ou `<conta>/devstation-backups`. Para outro destino, informe `dono/nome` e use **Localizar destino**. A lista mostra até 100 versões publicadas.
2. Para iniciar um destino pessoal, use **Criar repositório privado** e confirme. O DevStation confere o nome antes de criar e grava um marcador vinculado ao ID numérico do repositório. Um erro 401 exige autenticação, 403 ou 429 indica restrição ou limite e 404 pode significar ausência ou falta de acesso. O programa não converte um repositório existente. Uma interrupção na criação pode deixar um repositório privado sem marcador.
3. Use **Criar e enviar** ou escolha uma cópia local já existente. Defina e confirme uma senha forte de no mínimo 12 caracteres. Guarde-a separadamente, inclusive fora deste computador. **Sem a senha não há recuperação.** O arquivo local em `~/DevStation-Backups` continua legível e pode conter mensagens, aprovações e credenciais. Mantenha a pasta privada.
4. A cópia e o inventário são empacotados e criptografados localmente pelo GnuPG com AES-256. A senha passa pela entrada padrão. O envio exige um arquivo menor que 2 GiB. O adaptador confere identidade do destino, marcador, visibilidade privada, disponibilidade e permissões. Cria um rascunho de release no destino, baixa o anexo e compara o SHA-256 antes de publicar a versão do backup. O nome aleatório e a data da release ficam visíveis a quem tem acesso. Uma falha pode deixar um rascunho. O marcador identifica o formato. Mudanças simultâneas de permissão e visibilidade ainda são possíveis.

### Recuperar em outro computador

1. Prepare um perfil Equilíbrio gerenciado com a mesma versão do OpenClaw. Conecte a conta autorizada e selecione a versão remota. **Baixar para backup local** descriptografa em uma pasta privada, verifica integridade, inventário e formato nativo e importa sem sobrescrever uma cópia com o mesmo ID. Interrupção abrupta pode deixar dados temporários no disco.
2. **Baixar e restaurar** pede uma segunda confirmação antes da ativação. Cancelar nessa pergunta preserva a cópia baixada. Para retomá-la, escolha a cópia local e abra **Recuperação → Restaurar no usuário atual**. A migração aceita outro usuário e diretório pessoal. Adapta caminhos gerenciados no arquivo de configuração em área separada. Versão incompatível, ativos externos ao estado padrão ou caminhos de origem não reconhecidos podem impedir a ativação. O fluxo de backup local original mantém as restrições de usuário e caminho.
3. A ativação segue a verificação de tarefas, cópia preventiva e tentativa de reversão da etapa 3. Substitui o estado inteiro. Confira conexões, aprovações e caminhos externos depois da troca. Use apenas arquivos próprios e confiáveis.
4. Em **Consultar projetos externos**, selecione um projeto por vez. O inventário reconhece origens GitHub em HTTPS ou SSH e registra a revisão completa. A recuperação usa Git por HTTPS e exige o commit disponível no remoto. A cópia aparece em `~/Projetos/<nome>` com HEAD destacado. Um destino ocupado bloqueia a operação. Alterações sem commit, commits indisponíveis, submódulos e arquivos externos não são recuperados por esse fluxo.

### Agendamento e retenção

A agenda é opcional. Exige o desktop instalado, o systemd do usuário, `libsecret-tools` e cofre desbloqueado. O painel permite frequência diária ou semanal, mostra o último resultado e pede confirmação para guardar a senha no cofre. O timer persistente aciona o desktop com `--cloud-due`. O estado da agenda guarda um identificador do cofre, a conta, o destino, o histórico de envios e resultados. Troca de conta, cofre indisponível ou falta de acesso impedem o envio. Desative a agenda para remover a entrada do cofre e reconfigurar. Conserve a senha anterior para cópias antigas.

Por padrão todas as versões são mantidas. Pode-se manter 3, 7 ou 30 cópias automáticas da agenda atual. Antes da remoção, o aplicativo confere novamente a versão mais recente e a candidata à remoção, inclusive o conteúdo baixado. Remove somente a release identificada. Tags Git, cópias manuais, locais e de outras agendas são preservadas. Revise o espaço local periodicamente.

### Verificação e homologação

- 199 testes Python, 128 testes Rust do núcleo e CLI, 1 teste Rust do desktop e 86 testes Playwright em Chromium. Cobertura de senha errada, truncamento, envio interrompido, divergência remota, cancelamento, retenção, conta alterada, falha de ativação da agenda e recuperação Git sem sobrescrita.
- O desktop Tauri foi compilado em desenvolvimento com `custom-protocol`, GLib, GTK e WebKitGTK 4.1. O binário executou sem interface gráfica com agenda ausente e recusou destino inválido. As duas unidades de calendário passaram pelo systemd-analyze em ambiente de teste com o caminho do binário local.
- Com OpenClaw 2026.12.16 no PATH e GnuPG instalado, execute `python3 tools/check_cloud_migration.py` na raiz. O ensaio cria dois diretórios pessoais temporários, gera uma cópia sintética, criptografa, importa no segundo perfil e verifica arquivo e configuração na área de restauração. O estado ativo permanece intacto.
- A prévia usa respostas Tauri simuladas. O transporte GitHub, o cofre e o controle de serviços foram simulados. O ambiente de teste restringe sockets Unix de sessão gráfica e não possui sessão systemd de usuário. Na etapa 8, validar em Mint e Ubuntu o desktop nativo, autenticação e envio a um destino privado de teste, recuperação em máquina limpa, cofre, disparo e desativação reais da agenda, ativação com Gateway em repouso e reversão. Revisão independente de segurança pendente. Sem geração ou publicação de instalador.

### Reproduzir a validação em Linux

Use Rust estável, Node.js 24, Git, Python 3.11 ou superior, GnuPG e OpenClaw. A compilação nativa precisa de pkg-config e bibliotecas de desenvolvimento GLib, GTK 3, WebKitGTK 4.1, Ayatana AppIndicator e librsvg. Confira o Chromium do Playwright ou informe o executável em `CHROMIUM_PATH`. Execute sem privilégios na raiz. A prévia gera o ícone, o catálogo e o HTML usados nos testes. Se a partição temporária tiver menos de 3 GiB livres, aponte `TMPDIR` para uma pasta privada em um volume com espaço para os testes de instalação.

```sh
npm ci --prefix desktop
npm run preview --prefix desktop
cargo build --locked --bin ai-devstation
cargo test --locked
python3 -m unittest discover -s tests -p 'test_*.py'
cargo build --locked --manifest-path desktop/src-tauri/Cargo.toml --features custom-protocol
cargo test --locked --manifest-path desktop/src-tauri/Cargo.toml --features custom-protocol
python3 tools/check_cloud_migration.py
cd desktop
npx playwright test
```

## Consultar sessões

Na Visão geral, no painel OpenClaw Workspace, use **Consultar sessões**. A leitura local funciona inclusive com o Gateway indisponível. O painel conta registros por agente, incluindo arquivados. Os totais de arquivamento e vínculo com projetos podem se sobrepor. São contagens de sessões, não de mensagens ou projetos distintos. A consulta considera o diretório padrão do usuário Linux e os bancos SQLite de agentes presentes no disco, inclusive agentes fora da seleção atual. Ela não abre transcrições, move dados nem altera filtros.

Se houver registros, abra Sessões no OpenClaw, selecione Todas, retire filtros, alterne o agente e verifique Projetos. Se o banco estiver vazio ou ausente, confira se o Gateway roda no mesmo computador, com o mesmo usuário e o mesmo diretório de estado. O alerta de ambiente alternativo cobre variáveis visíveis ao DevStation. Um serviço iniciado com outras variáveis pode usar outra base. Índices antigos, esquemas incompatíveis e falhas de leitura exigem verificação separada. Não apague a instalação anterior.

## Atualizar skills

No perfil gerenciado da Beta 2.12, use Reparar após encerrar tarefas em execução. O DevStation compara o conteúdo com a revisão conhecida, valida a nova cópia e troca diretórios de forma atômica no Linux. A versão anterior fica em `workspace/skills-2.12.saved`. Em caso de interrupção entre a troca e a gravação do marcador, repita Reparar. Divergências locais ou falta de suporte à troca bloqueiam a substituição. Não remova manualmente os arquivos. A proteção cobre a troca das skills. Ela não desfaz outras operações de manutenção do perfil.

[Skill 1.1.2](https://github.com/oliveiraariel/ariel-agent-skills/pull/46) e registro atualizados juntos. Os destinos de documentação do projeto agora são descritos como exemplos. A revisão verificada e seu SHA-256 constam em `desktop/src-tauri/src/workspace.py`. Instalações legadas em workspace-2.9 continuam isoladas.

## Evidências e limites

- O verificador do OpenClaw 2026.12.16 apontou duas referências ausentes antes da correção e zero depois, nas 25 skills do repositório. Os validadores de registro e Bridge passaram. A diferença para as 27 entradas observadas no notebook exige inventário naquela máquina.
- Em HOME temporário, o Gateway criou uma sessão do Orquestrador. Após reiniciar e aguardar o bloqueio da instância anterior expirar, o Gateway arquivou a sessão e criou outra do Executor. A leitura do DevStation encontrou duas sessões, uma arquivada, nos dois bancos. O vínculo a projetos foi testado com dados sintéticos. Houve avisos de inicialização do catálogo de modelos no ambiente isolado. Nenhuma inferência ou recuperação de mensagens pessoais foi realizada.
- Instalação limpa das skills e migração da árvore real da 2.12 com download Git da revisão d7d8a58 produziram o mesmo digest. Testes de alteração local, link simbólico, falha de gravação e retomada passaram.
- 147 testes Python, 119 Rust e 78 Playwright aprovados. Interface compilada e testada em prévia, com integração nativa simulada. A CLI foi compilada em desenvolvimento. O ambiente não dispõe de webkit2gtk-4.1 para o aplicativo Tauri. Compilação final, instaladores e homologação de instalação e atualização completas em Mint e Ubuntu permanecem na etapa 8.

## Backup local do OpenClaw

Etapa 3 · 26/12/2026 · Em revisão

Na Visão geral, abra **OpenClaw Workspace → Backup local**. O diálogo lista cópias do DevStation por data, tamanho, versão, tipo e identificador curto. **Abrir pasta** mostra `~/DevStation-Backups`. Restrinja a pasta ao seu usuário. As cópias locais podem conter credenciais e mensagens em texto legível. Não as publique nem as envie por Git.

1. **Criar backup** adiciona uma cópia e mantém as anteriores. O adaptador consulta o plano nativo, cria o arquivo com verificação, confere o resultado e registra SHA-256 e inventário em um diretório individual. Uma operação interrompida antes da publicação não aparece como cópia válida.
2. **Verificar backup** compara o conteúdo com o resumo local e executa a verificação do OpenClaw. O inventário descreve a situação na criação. Ele cobre os diretórios imediatos de ~/Projetos, com caminho, revisão, alterações e commits à frente da referência local de acompanhamento quando disponível. Não faz fetch. Um valor desconhecido não comprova que as alterações foram publicadas. Faça cópia própria dos projetos externos.
3. **Restaurar backup** exige confirmação e repete as verificações. A ativação local atende ao perfil Equilíbrio gerenciado, com Gateway saudável, mesmo UID, caminho de usuário e versão do OpenClaw. A cópia precisa conter apenas a árvore de estado padrão. Outros diretórios de dados bloqueiam a ativação. Uma cópia íntegra ainda pode ser incompatível. O inventário junto do arquivo detecta corrupção acidental, sem autenticar arquivos de terceiros.
4. O DevStation calcula o espaço, restaura em área separada, valida caminhos e configuração, verifica processos Adaptive e solicita suspensão cooperativa ao Gateway. Se houver trabalho, aguarde e tente novamente. Com a admissão suspensa, interrompe os serviços gerenciados, verifica a parada e cria um backup preventivo antes da troca atômica. Sem espaço ou com erro antes da troca, mantém o estado anterior.
5. Após a troca, valida a configuração, o Gateway, a Bridge e o painel quando antes ativo. Em falha tenta reverter e reiniciar. Em caso de recuperação incompleta, preserve tanto ~/.openclaw quanto ~/DevStation-Backups e confira as unidades antes de tentar novamente. Uma interrupção abrupta pode exigir recuperação manual. A árvore substituída fica preservada em recovery-*/stage na pasta privada. Reserve espaço para essa árvore e as duas cópias. Não há exclusão automática.

A ativação substitui o histórico inteiro, inclusive aprovações e credenciais contidas no arquivo. Revise autorizações e conexões ao retomar. A etapa não inclui mesclagem, importação de arquivos avulsos, nuvem ou migração entre usuários.

### Validação da etapa 3

- Passaram 158 testes Python, 119 Rust da CLI e 79 Playwright na prévia. A suíte cobre seleção, cancelamento, lista de cópias, corrupção, caminho inválido, diretório exposto, espaço insuficiente, incompatibilidade, concorrência, falha da cópia preventiva e reversão. O teste de inventário usou Git local com um commit à frente e uma alteração não rastreada.
- Em diretório pessoal descartável, o OpenClaw 2026.12.16 criou, verificou e restaurou arquivos. Um banco de teste sem os metadados esperados foi recusado pelo utilitário nativo. O ensaio com o banco nativo de agente, copiado pela API SQLite com seu estado WAL, passou. A troca de diretórios, a validação da configuração e a consulta de integridade SQLite foram reais. Os serviços e a comunicação de ativação foram simulados.
- O Gateway isolado respondeu ocupado durante a inicialização. A revisão automática bloqueou uma nova inicialização por telemetria externa de conteúdo não verificado. A suspensão em repouso e o reinício real via systemd ainda precisam de homologação. O desktop Tauri e o instalador não foram compilados nesta etapa. Sem acesso ao histórico pessoal do usuário.

## Conexão com GitHub

Etapa 4 · 26/12/2026 · Em revisão

Na Visão geral, acesse **OpenClaw Workspace → Conectar com GitHub**. O botão também aparece na conclusão da instalação do perfil quando há uma conta de IA pendente. A conexão é opcional. O histórico local e o backup local continuam independentes do GitHub.

1. Ao abrir o diálogo, o DevStation consulta as contas do GitHub CLI em github.com e confirma a identidade ativa pela API. Se já estiver conectado, confira o nome antes de prosseguir. A consulta só ocorre por solicitação do usuário.
2. Escolha **Conectar pelo navegador** ou **Adicionar conta**. Confira a confirmação sobre o protocolo HTTPS e a conta ativa. Desbloqueie o cofre padrão do Linux se solicitado e tente novamente. Use o código temporário apenas em [github.com/login/device](https://github.com/login/device), pelo botão **Abrir GitHub no navegador**. Confira o aplicativo e as permissões no GitHub, autorize e volte ao DevStation. O painel acompanha o login por até 15 minutos. Se o navegador não abrir, visite manualmente esse endereço. Não envie o código pelo chat.
3. Para trocar, selecione uma conta local, clique em **Ativar conta** e confirme. A mudança afeta ferramentas que usam o mesmo perfil do GitHub CLI. Tokens próprios do OpenClaw, dos agentes ou de outros processos não são sincronizados. As variáveis de token do ambiente são retiradas dos subprocessos desta integração.
4. Em **Repositório**, informe dono/repositório e clique em **Verificar acesso**. Os campos de leitura, escrita, privacidade e arquivamento são os informados pela API. Um resultado 404 pode indicar ausência de permissão. A consulta é somente leitura e não comprova permissão para criar repositórios privados, modificar branches protegidas ou enviar backups. A etapa 5 deverá validar o destino e as permissões específicas antes de qualquer operação em nuvem.
5. **Desconectar** encerra o login local selecionado. Versões recentes do CLI recebem a opção de desconexão sem revogação. Versões antigas só são aceitas quando o texto da ajuda confirma o comportamento local. Uma versão desconhecida bloqueia a ação. Confira se outra conta ficou ativa. Para revogar o aplicativo, use as configurações de aplicativos autorizados no próprio GitHub.

### Segurança e compatibilidade

O DevStation exige o executável /usr/bin/gh e verifica se a coleção padrão do Secret Service está desbloqueada antes de um novo login. A checagem não lê segredos e não garante que a gravação posterior terá sucesso. O GitHub CLI pode recorrer a texto simples nessa situação. O painel alerta quando detecta esse comportamento. Se ocorrer, desconecte a conta, verifique o cofre e conecte novamente. O aplicativo não solicita colagem de tokens nem inclui saídas brutas da CLI nos resultados da interface. A integração depende de formatos de saída reconhecidos do GitHub CLI. Consulte [login](https://cli.github.com/manual/gh_auth_login), [troca de conta](https://cli.github.com/manual/gh_auth_switch) e [desconexão](https://cli.github.com/manual/gh_auth_logout).

### Validação da etapa 4

- 128 testes Rust do núcleo e CLI, 158 Python e 85 Playwright aprovados. Incluem filtragem de saída, validação dos parâmetros, decisão de desconexão por versão, cancelamento do subprocesso, expiração, conta revogada, negação de acesso, cofre bloqueado e falta de permissão. A prévia do desktop usa respostas nativas simuladas.
- Um teste isolado do núcleo com o GitHub CLI 2.46.0 instalado e diretório de configuração vazio confirmou o estado desconectado. O teste detectou que definir GH_HOST nesse cenário gerava um falso aviso de token inválido. A integração passou a remover a variável e a especificar o host nos comandos.
- Sem login em conta real, troca de identidade real ou alteração de credenciais. A homologação no Linux Mint e Ubuntu deve conferir cofre, código de dispositivo, navegador, confirmação da identidade, permissões em um repositório de teste, cancelamento e conta remanescente após desconexão. O WebKitGTK 4.1 exigido para a compilação Tauri não está disponível neste ambiente. Nenhum instalador foi publicado.
