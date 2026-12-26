# DevStation Beta 2.13 em desenvolvimento

26/12/2026 · [Plano de oito etapas](beta-2-13-plano.md) · Etapas 2 e 3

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
