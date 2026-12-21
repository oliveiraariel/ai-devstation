# Devstation Beta 2.9 — 21/12/2026

Versão experimental 2.9.0-beta.1 para Linux amd64. Base Beta 2.8 em 90b2100d71f2bef5a03fc8db4f7fae100abc31ef.

## Instalar ou concluir o perfil da Beta 2.8

Feche a versão anterior, extraia o ZIP no Linux e execute **Instalar Devstation Beta 2.9**. Selecione o perfil completo OpenClaw + Multiagentes, revise e clique em Instalar. É possível manter as ferramentas da 2.8. O Devstation reutiliza os repositórios compatíveis em ~/Projetos. Serviços e configurações externas incompatíveis são preservados e exigem revisão. Para atualizar a listagem no Mint, use Atualizar catálogo do Mint nas Preferências e reabra o gerenciador.

O pacote usa o mesmo fluxo APT da 2.8. O Python 3.12 ou superior, com venv, instala o Orchestrator no ambiente privado. O serviço do Gateway escuta localmente na porta 18789. O Control Room usa 8787. Ambos iniciam na sessão do usuário após consentimento no início da instalação. O aplicativo não armazena a senha do Linux. O token local fica em arquivo privado e as configurações usam referências a esse arquivo.

Em uma VM nova, clique em **Conectar com ChatGPT**. A janela de terminal abre o assistente oficial automaticamente. Siga a autorização pessoal pelo navegador. O aplicativo consulta o estado da conta durante até dez minutos. É possível adiar o login e retomá-lo pela Visão geral. Os quinze itens processados indicam o fim do lote. O painel mostra separadamente o estado da conta, dos serviços e da skill. A instalação não envia tarefas aos modelos.

## Operação e recuperação

- O botão Abrir ambiente abre os dois painéis. A opção de atalhos gráficos cria OpenClaw Workspace na área de trabalho.
- Verificar consulta a saúde do Gateway, a skill do agente main, a instalação do Orchestrator, a conta configurada e a API local do Control Room. Reiniciar atua nos serviços gerenciados. Reparar requer os registros da instalação. Se a configuração inicial for interrompida, instale novamente a seleção completa.
- Na remoção do perfil, serviços gerenciados são desativados e seus arquivos de unidade removidos quando ainda correspondem ao conteúdo instalado. O atalho gerenciado é removido. Configuração, credenciais, histórico e cópia privada de execução ficam disponíveis para reinstalação. As regras normais de preservação e arquivamento de repositórios continuam válidas.
- A automação é ativada para a seleção completa. Seleções parciais podem continuar exibindo guias. A Beta 2.9 usa o Node e o OpenClaw nos caminhos do Devstation. Uma instalação externa por NVM pode exigir revisão.
- Antes do primeiro uso, uma cópia dos arquivos dos três projetos é comparada com resumos SHA-256 incorporados. Arquivos diferentes ou links simbólicos impedem a execução automática. Revisões verificadas de adaptive-ai-orchestrator, ariel-agent-skills e adaptive-control-room, respectivamente, 977498f0eb9a, 58bee0a63a50 e 38991c34740c. Versões futuras dos projetos podem exigir atualização dessas referências.

## Testes e limites

Compilação nativa, manifesto, SHA-256, verificação do instalador, instalação, reinstalação, remoção e expurgo em raiz dpkg isolada. Os dados de teste e o pacote legado foram preservados. 119 testes Rust, 135 Python e 76 Playwright passaram. A simulação com serviços e credenciais fictícios cobre os quinze itens, remoção, reinstalação, preservação do token, conflitos e fontes alteradas.

O Orchestrator 0.4.0 foi instalado em ambiente virtual e respondeu à CLI. Os 81 testes próprios do Control Room passaram e a API local respondeu. As unidades passaram por systemd-analyze verify. O OpenClaw 2026.12.16 validou a configuração, reconheceu a skill como elegível e retornou saúde local positiva. A revisão automática interrompeu a execução após tentativa de telemetria externa. A entrega define DO_NOT_TRACK=1, OPENCLAW_NO_AUTO_UPDATE=1 e OPENCLAW_TELEMETRY=0. O Gateway não foi reexecutado após essa alteração.

Ainda falta homologar a sessão gráfica Mint, login pessoal, chamada real de modelo e inicialização via systemd do usuário. O ambiente de compilação não tinha appstreamcli. Não houve teste com credenciais pessoais.

## SHA-256
```
254a2728cbacf5ca1bf00f9fbdb9979c8f2eaf1c4e24c9838a089257e046e2b0  Devstation-Beta-2.9.deb
ae1d3ee765d750fc9689b22968f6c4f604112ee523ffecf213bb36c9c3a234a1  Devstation-Beta-2.9.run
753a68df2b62940a019af41201688b859def2fd6db26b3946cae88f380fbb28f  Devstation-Beta-2.9.zip
```
