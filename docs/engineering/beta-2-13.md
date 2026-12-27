# DevStation Beta 2.13 em desenvolvimento

## Etapa 5 — trabalho parcial: política de destino

Foi acrescentado um módulo interno para avaliar respostas já obtidas do GitHub: exige ID numérico do repositório selecionado, privacidade, estado não arquivado e não desabilitado, permissão de leitura e, para escrita, de envio. Também exige um marcador de formato vinculado ao mesmo ID. Uma resposta 404 é tratada como inexistente **ou** inacessível. Os campos ausentes bloqueiam a avaliação. Seis testes usam dados sintéticos.

O marcador serve para identificar o formato e não autentica conteúdo nem substitui criptografia. A verificação isolada não elimina mudanças concorrentes de privacidade.

### Continuação parcial — cópia criptografada e transporte

Foram criados módulos internos para empacotar a cópia local e seu inventário, criptografar por senha usando GnuPG e transportar o arquivo em releases privadas do GitHub. O fluxo revalida a identidade e permissões, cria a release como rascunho, compara o arquivo baixado com o enviado e só então publica a release. Uma falha pode deixar um rascunho no repositório; não há exclusão automática. Na importação, não se sobrescreve uma cópia existente e a verificação nativa deve ser fornecida antes da publicação local. A senha é enviada ao GnuPG por entrada padrão, não como argumento. Os dados restaurados passam temporariamente por diretórios privados; uma interrupção abrupta pode deixar resíduos e exige recuperação manual.

Foi acrescentada uma interface e um comando nativo para descobrir ou criar o destino, listar cópias, enviar uma cópia local e importar uma cópia remota. A interface solicita confirmação para operações de escrita, não grava a senha e encaminha a recuperação para a verificação e restauração locais. A interface foi compilada e testada em prévia com respostas nativas simuladas. O comando Tauri ainda não foi compilado nem executado e não faz parte de um instalador entregue. O fluxo não foi testado com uma conta ou repositório reais.

O serviço de criptografia e empacotamento usou GnuPG real com arquivos sintéticos; GitHub e verificação OpenClaw foram simulados. Não foi feita revisão independente de segurança. A restauração existente ainda exige compatibilidade de usuário, diretório e versão, e não atende automaticamente à recuperação entre computadores diferentes. Também faltam diagnóstico de dependências, gerenciamento e recuperação da senha, agendamento, retenção segura, importação seletiva de projetos externos e homologação. A etapa 5 continua incompleta.

Uma ponte interna conecta o serviço ao verificador nativo e exige a mesma versão informada no inventário. Seus testes simulam o verificador do OpenClaw.

Após instalar ferramentas em diretórios temporários e gerar o ícone e o catálogo, passaram 190 testes Python, 128 testes Rust do núcleo e CLI, e a compilação da interface. Na suíte gráfica, 85 testes passaram; um falhou por falta da prévia HTML, gerada depois. Esse teste passou em execução separada. O teste específico de nuvem usa um GitHub simulado e também passou. O processo Python isolado carregou os novos módulos e recusou uma ação inválida. A sintaxe dos arquivos Rust alterados passou pelo rustfmt; isso não substitui a compilação. A tentativa de `cargo check` do desktop parou por falta das bibliotecas de desenvolvimento GLib/GTK/WebKit no ambiente.

Na suíte Python executada neste ambiente, 161 testes passaram e três apresentaram erro por arquivos gerados ausentes: ícone do instalador e catálogo de perfis. A geração do catálogo depende de Cargo, indisponível neste ambiente. Não foram executados testes Rust ou de interface nesta retomada.

26/12/2026 · [Plano de oito etapas](beta-2-13-plano.md) · Etapas 2 a 4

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
