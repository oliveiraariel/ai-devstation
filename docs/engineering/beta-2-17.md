# DevStation Beta 2.17 — plano aprovado em 29/12/2026

Base [Beta 2.16](https://github.com/oliveiraariel/ai-devstation/commit/20fd0aa703b44847a34739d321f468896682e0d9). Etapas 1 a 8 implementadas. Etapa 9 com entrega experimental e homologação parcial.

1. Estudos. Escolher Oracle completo, Lite ou apenas SQL Developer. Homologar HR e persistência.
2. Instalação. Incorporar avisos ao plano, eliminar a confirmação repetida e manter a autorização administrativa necessária e os consentimentos específicos.
3. Acabamento. Compactar resumo e linhas, corrigir tarja e alinhamento da janela de instalação e pós-instalação. Validar todos os temas, inclusive Windows 98, em 1280 × 800 e 1440 × 900.
4. GitHub. Ir direto ao código copiável, abrir navegador e acompanhar autorização. Manter gestão de contas existentes.
5. Gateway. Centralizar a abertura autenticada do OpenClaw, testar disponibilidade e recuperar falhas sem expor tokens nem exigir terminal.
6. Provedores. Abrir configuração nativa autenticada, validar a rota de conexão, descobrir contas e modelos por provedor. Remover exigência exclusiva de OAuth OpenAI e distinguir assinatura de API conforme o suporte real.
7. Perfis. Editar perfis do Adaptive segundo seu contrato. Verificar compatibilidade antes da ativação. Mover ajustes dos agentes nativos para opções avançadas com explicação.
8. Configuração guiada. Indicar próxima ação, GitHub opcional, provedor, perfil, vinculação automática ao Adaptive quando inequívoca e verificação final.
9. Homologação e entrega. Instalações limpas, reinício, Oracle, autenticação, provedores, delegação real, temas, documentação e instalador.

## Etapa 1 — implementação e validação parcial

Em Perfil → Estudos → Ambiente Oracle, a escolha também pode ser revista no plano. A seleção vale para a instalação em curso. As estimativas são da imagem amd64, sem dependências ou espaço do volume, e podem variar. Referência [registro da Oracle](https://container-registry.oracle.com/ords/ocr/ba/database/free).

- Completo + HR continua padrão, cerca de 3,45 GB na versão de referência. Segue a imagem latest.
- Lite + HR é experimental, cerca de 854 MB, imagem 23.26.3.0-lite-amd64. Atualizações gerenciadas consultam latest-lite.
- Somente SQL Developer mantém o cliente, dependências e demais ferramentas do perfil. Dispensa o banco local, HR e Podman quando não solicitado separadamente. Requer acesso a um banco para executar consultas.

A escolha não converte bancos existentes. A edição acompanha o contêiner e o registro do volume preservado. Instalações antigas sem indicação continuam completas.

Passaram 179 testes Python e 130 Rust (128 do núcleo e 2 do desktop). O build da interface passou. Teste com a prévia no WebKit do Mint isolado confirmou as três escolhas, as contagens 11/8/11 e a permanência de Lite no plano. O Playwright não conseguiu iniciar o Chromium porque falta o executável em /usr/lib/chromium. Testes de Podman e migração usam simulações. Sem instalador nesta etapa.

### Homologação pendente

O ambiente não tem Podman e dispõe de menos de 6 GiB livres. O teste real exige Podman sem privilégios e 15 GiB livres. Executar em VMs descartáveis separadas, sem banco pessoal, com a porta 1521 livre.

```sh
python3 tools/check_oracle_studies.py full --disposable-vm
python3 tools/check_oracle_studies.py lite --disposable-vm
```

Comparar download, inicialização, preparação, recursos e persistência. Validar 107 funcionários, SQL, PL/SQL, view, procedure, função e trigger. Conferir também a instalação pelo DevStation, reabrir o SQL Developer e reiniciar a VM. Não promover Lite antes desses resultados.

## Etapa 2 — simplificação da instalação · 29/12/2026

O plano apresenta a seleção, as exclusões, os efeitos possíveis nos pacotes e os avisos de Oracle e OpenClaw antes do clique em Instalar. A instalação comum segue direto para a verificação do sistema. A lista não reaparece em uma confirmação genérica.

A instalação conjunta da Bridge e do Gateway pede autorização específica para ferramentas, processos, skills e início automático. Recusar cancela a operação. Permanecem os controles de relógio, sessão live, mudança de plano, migrações, remoções e autenticação administrativa do Linux. Nenhuma senha é coletada pelo DevStation.

A compilação da interface passou. No WebKit do Mint isolado com chamadas nativas simuladas, Estudos exibiu os avisos e avançou sem confirmação extra. OpenClaw exibiu somente o consentimento específico e a recusa impediu a execução do lote. O Chromium segue indisponível para a suíte Playwright. Falta conferir o Polkit em instalação real na VM. Próxima etapa prevista — acabamento visual.

## Etapa 3 — acabamento visual · 29/12/2026

O título e o botão de fechar da instalação ficam fora da rolagem, com bordas simétricas no Windows 98. O rodapé reserva espaço para o redimensionamento. As linhas e os grupos do OpenClaw ficaram mais compactos. Ao concluir o OpenClaw com sucesso, Ver ferramentas expande a relação de itens. Falhas, avisos e verificações pendentes mantêm a lista aberta.

Compilação da interface e 179 testes Python aprovados. Prévia WebKit em Mint isolado com chamadas nativas simuladas. Em 1280 × 800, o painel final do tema Windows 98 antes excedia a área visível em 214 px. Após o ajuste, não houve transbordamento do painel final no cenário de sucesso em 1280 × 800 ou 1440 × 900, com zoom padrão, nos temas Original, Terminal, Editorial, Industrial, Estúdio e Windows 98. Precisão já foi incorporado ao Original. Verificados também expansão, recolhimento e falha simulada com lista visível. A lista extensa durante a instalação tem rolagem própria. Teste Playwright atualizado, execução pendente por ausência do Chromium. A homologação em VM completa permanece na etapa 9.

Próxima etapa prevista — simplificar a conexão GitHub.

## Etapa 4 — conexão com GitHub · 29/12/2026

Em Estudos e OpenClaw, Conectar com GitHub consulta primeiro o CLI. Somente a abertura explícita com estado desconectado e lista vazia inicia a solicitação do código. O usuário pode copiar, abrir o GitHub, autorizar no navegador ou cancelar. O DevStation acompanha o resultado. A tela explica os efeitos sobre conta ativa, HTTPS e armazenamento antes da autorização.

Conta existente abre o gerenciamento. Adicionar outra conta, alternar e desconectar mantêm confirmações. Falha de rede, credencial revogada, verificação manual e logout não iniciam um login automático.

Compilação da interface e 128 testes do núcleo Rust aprovados. WebKit em Mint com GitHub CLI simulado verificou seis casos — rede indisponível, credencial revogada, conta conectada, cofre bloqueado, cancelamento e sucesso pelo navegador. Testes Playwright atualizados, Chromium indisponível. Autorização com conta real pendente na homologação.

Próxima etapa prevista — autenticação do Gateway e abertura das configurações do OpenClaw.

## Etapa 5 — acesso ao Gateway local · 29/12/2026

A abertura direta de /settings/agents ignorava o pareamento inicial. Abrir ambiente e Agentes do OpenClaw agora verificam o serviço e a saúde do Gateway, depois solicitam ao CLI um link de pareamento de uso único com `dashboard --json --browser-only`. A rota de provedores foi preparada para a etapa 6. O comando antigo de gestão de provedores continua desativado. O Control Room permanece separado.

O adaptador só aceita as rotas cadastradas e a origem local gerenciada em 127.0.0.1:18789. Valida destino WebSocket, validade e campos de pareamento. A credencial temporária fica em um documento privado (0600 em diretório 0700), com remoção programada em 60 segundos. O lançador recebe apenas o caminho do arquivo. O DevStation não copia a credencial para a área de transferência, para os argumentos do navegador ou para a interface. O navegador pode continuar pareado. Use o perfil de navegador do próprio usuário.

Em caso de falha, verificar serviços e navegador padrão antes de tentar novamente. Não colar nem compartilhar tokens. A autenticação do Gateway é independente do login nos provedores de IA.

Passaram 181 testes Python, 2 testes do adaptador Rust e a compilação da interface. No OpenClaw 2026.12.16 isolado, o teste de integração verificou a emissão de links e as respostas HTML das três rotas, equipe, skills e Bridge. Um teste adicional substituiu somente o lançador de navegador por WebKit em perfil descartável no Mint e abriu Agentes com o Orquestrador visível sem digitação de token. Sem conta pessoal ou inferência. A abertura via xdg-open no navegador padrão, associada à sessão real do Linux, permanece para a homologação.

Próxima etapa prevista — independência de provedores e encaminhamento ao gerenciamento nativo.

## Etapa 6 — provedores de IA · 29/12/2026

Em Visão geral → OpenClaw ou na conclusão da instalação, escolha Conectar provedor de IA. Com credenciais detectadas, use Gerenciar provedores de IA. O atalho pareado abre /settings/model-providers?connect=1. Escolha o método oferecido pelo OpenClaw, conclua a autorização no navegador e volte para Verificar. Uma chave de API pode gerar cobrança independente da assinatura.

A leitura de models status do agente principal separa a presença de credenciais da prontidão do perfil. A interface recebe somente identificadores dos provedores e categorias de autenticação. Não comprova franquia, faturamento nem inferência. Ausência de credenciais e falha de consulta têm mensagens distintas.

O Adaptive exige OAuth para rotas openai/ do Equilíbrio. Essa exigência não bloqueia a configuração de outros provedores no OpenClaw. Só é oferecida a vinculação específica quando a referência é identificável. Uma vinculação válida existente é preservada diante de várias contas. Outras rotas dependem de perfis compatíveis e serão revisadas na etapa 7.

Testes aprovados — compilação da interface, 184 testes Python, 2 testes Rust do adaptador. WebKit com dados simulados confirmou abertura e atualização do painel com Anthropic API e Google OAuth. O Gateway real 2026.12.16 em ambiente isolado abriu o catálogo de provedores sem senha manual. Nessa tela, OpenAI e Google ofereciam navegador ou API, Anthropic exibia apenas API. Sem autenticação em conta pessoal, consumo de modelos ou validação de cobrança. Playwright e homologação em VM completa continuam pendentes.

Próxima etapa prevista — integração dos agentes e perfis do Adaptive.

## Etapa 7 — Perfis e agentes

Em Visão geral → OpenClaw → Perfis de execução, o Adaptive fornece os perfis e define grupos e campos editáveis. O Orquestrador usa o catálogo de main, os três executores usam executor e o Revisor usa reviewer. A lista, a verificação de prontidão dos perfis personalizados e a ativação conferem modelo e esforço por agente. Sem catálogo de um agente, atualize o catálogo antes de ativar.

Ao criar do zero, execução direta acompanha o planejamento e especialista acompanha o executor até salvar. Duplicar ou editar preserva os valores internos existentes. O OpenClaw controla a conversa. Os ajustes dos agentes nativos ficam em Configurações avançadas. O Equilíbrio integrado mantém seu requisito de OAuth OpenAI.

Passaram 186 testes Python e 130 Rust, o contrato do Adaptive e dois testes de roteamento com transporte simulado. Os dois novos casos Python também passaram com o contrato do Adaptive. Interface compilada e conferida no WebKit em 1280 × 800 com três catálogos simulados. A suíte Playwright completa e a delegação com contas reais permanecem pendentes.

## Etapa 8 — configuração guiada pós-instalação

Em 29/12/2026, a partir da etapa 7 (8239764), o painel pós-instalação e a aba OpenClaw passam a indicar a próxima ação conforme os serviços, provedores e perfil detectados. GitHub é opcional. Após conectar um provedor, volte e clique em Verificar. Se necessário, escolha um perfil compatível em Perfis de execução.

Com Equilíbrio gerenciado, uma única credencial OpenAI OAuth válida e nenhum vínculo anterior, Continuar e verificar autoriza a vinculação automática e o reinício do Gateway. O adaptador revalida perfil e credenciais sob bloqueio, confere o modelo nos três agentes e cria o arquivo privado sem substituir um vínculo. A abertura do painel e a verificação comum não alteram a configuração. Outros casos seguem pelo fluxo manual.

A conclusão exige a verificação dos serviços, perfil, agentes e skills. A verificação local não comprova delegação real. Passaram 188 testes Python, 128 testes Rust do projeto principal e a compilação da interface. No WebKit em 1280 × 800, com adaptador simulado, o painel aguardou a ação do usuário e confirmou o ambiente após o vínculo. Chromium indisponível para Playwright. Compilação do executável Tauri, contas reais, homologação Mint/Ubuntu e instalador seguem pendentes na etapa 9.

## Etapa 9 — entrega experimental

29/12/2026 · Binários gerados a partir de 087c509875d78dba8c21bcf68933e50f1634ce84, descendente da Beta 2.16. Esta etapa acrescenta o registro de validação. Versão interna 2.17.0-beta.1, pacote devstation-beta-2-17 2.17.0~beta.1 amd64.

Em uma VM descartável, extraia o ZIP e execute “Instalar Devstation Beta 2.17”. Se necessário, habilite a execução nas propriedades do arquivo. O DEB é uma alternativa com o mesmo pacote. Use apenas uma opção.

### Validação realizada

- Passaram 188 testes Python, 128 Rust do núcleo, 2 Rust do desktop, 1 de contrato e 2 de roteamento com Adaptive simulado. Compilados frontend, Tauri e CLI. Metadados AppStream e atalhos validados.
- Integridade SHA-256 conferida. ZIP com lançador 0755, conteúdo idêntico ao RUN e DEB interno idêntico ao pacote testado. Ciclo dpkg isolado preservou pacote legado e dados sintéticos.
- APT local em raízes descartáveis de Mint 22.3 e Ubuntu 24.04.3 com dependências preparadas, sem fontes externas. Testados instalação, reinstalação, remoção, nova instalação e expurgo após retirar a Beta 2.16 e também mantendo-a instalada. Nas duas execuções de coexistência a CLI 2.16 continuou funcional. O isolamento exigiu executar o APT como root do namespace e produziu avisos de grupo de log.
- Xvfb em 1280 × 800 abriu as janelas do instalador e do aplicativo nos dois sistemas. Houve avisos de aceleração gráfica e ícone GTK. No WebKit com adaptador simulado, o guia não excedeu a largura do painel nos sete estilos em 1280 × 800 e 1440 × 900. Vínculo e conclusão simulados no estilo Windows 98. Chromium ausente para a suíte Playwright.

### Homologação pendente

Testar o ZIP em VMs limpas Mint e Ubuntu com sessão completa e autorização gráfica. Conferir atalhos, gerenciador de aplicativos e desinstalação. Validar os perfis Estudos e OpenClaw após reinício, comparar Oracle completo e Lite com HR e persistência, verificar SQL Developer isolado, autenticação GitHub e provedores, delegação real e telas de instalação em todos os temas. Os testes locais não incluem essas etapas.

### SHA-256

```
eba64dcb68f12f4a06c80730be20899a58e2e51389e5dc3f4c10a02a64894f5a  Devstation-Beta-2.17.deb
3e88d887d987a08d36ea48995a472e6af4ba359398f9922f669cfa0064fc5ee8  Devstation-Beta-2.17.run
33cbb0c5a7beb38bfa728551423a6dd22620c1a149b8293698d960e3c2329278  Devstation-Beta-2.17.zip
```
