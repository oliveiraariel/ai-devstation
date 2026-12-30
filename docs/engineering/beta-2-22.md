# Devstation Beta 2.22 — plano de trabalho
30/12/2026 · Base Beta 2.21 · 461f9ab2c26fc771893b94f21ef23c71f04369e5 · Pacote experimental amd64. Homologação pendente.

## Decisões e critérios de aceite
1. Inventário e manutenção do OpenClaw. Reproduzir 2026.12.16 → 2026.12.24 com dados controlados, testar remoção, resíduos e cópias preservadas. Só oferecer atualização para instalação válida com destino aplicável. Separar referência pública do canal compatível. Preservar dados e instalação externa.
2. Perfis. Distinguir seleção, histórico e inventário. Mostrar contagem e estados instalado, parcial, incompleto, ausente e em verificação. Reparar somente faltantes sem remover dependências compartilhadas.
3. Progresso em todas as operações e estilos. Testar zoom, resoluções, temas claros e escuros disponíveis, janela normal e maximizada. Status inteiros, sem cortes, sobreposição ou quebra interna, rodapé alinhado e barras adaptáveis (#110).
4. Autenticação. Validar no Mint instalação inicial e remoção de perfil em português (#109, #112), eliminar confirmações redundantes (#115, #116), manter consentimento informado para acesso local, início automático e custos. Explicar contas pessoais, compartilhadas e GitHub, reutilizar autenticação válida.
5. OpenClaw + Subagentes. Um Orquestrador permanente, delegação sob demanda com skills, retorno e observabilidade no Adaptive e Control Room. Validar migração sem perda de configurações e sem Executor ou Revisor permanentes por padrão.
6. Regressão e entrega. Preservar Oracle completo, testar HR, reconexão e persistência após reinício. Rodar Python, Rust, interface e ciclo do pacote versionado em Mint/Ubuntu. Registrar evidências e limites antes de disponibilizar instalador.

Adiamentos — backup e restauração, múltiplos workspaces, agentes independentes (#117) e configuração avançada de provedores. Lite continua fora do escopo.

## Etapa 1 — inventário e manutenção
Em HOME temporário com arquivos reais do pacote 2026.12.16, a remoção normal arquivou o pacote e o inventário registrou ausência. Ao excluir apenas o link executável, a 2.21 ainda indicou presença. Após o ajuste, o estado ficou indeterminado sem ações automáticas. Isso não identifica o estado da VM original.

O catálogo consultava latest enquanto a instalação solicitava sempre 2026.12.16. Agora essa versão é a referência de manutenção gerenciada. Uma versão npm superior aparece para consulta. O plano rejeita troca pela mesma versão na atualização e impede downgrade. Não houve homologação de 2026.12.24.

Passaram 211 testes Python, incluindo seis novos com npm simulado e arquivos locais, 128 testes Rust, TypeScript e build Vite. Sem download real do npm, execução do Gateway ou validação gráfica em Mint. Identidade do pacote continua na base até o fechamento da versão.

## Etapa 2 e início da etapa 3 — 30/12/2026
O inventário informa vínculos ativos de cada ferramenta com perfis. A contagem usa a seleção salva com dependências. Sem leitura confiável, não há reparo automático. O botão Reparar perfil prepara o plano somente com faltantes e exige revisão. A ausência de qualquer vínculo remanescente limita a distinção entre uma tentativa totalmente frustrada e um perfil nunca usado.

O CSS compartilhado reserva espaço para palavras inteiras e reposiciona o status em contêiner estreito. WebKitGTK em tela virtual com inventário simulado mostrou Essencial 5/6, reparação de um item e cinco preservados. Teste de geometria com cinco rótulos, seis estilos, dois temas e larguras 300, 480 e 780 px passou nas 180 combinações. Chromium ausente, por isso a suíte Playwright não rodou. Passaram 211 testes Python, verificação TypeScript e compilação Vite. Não há novo instalador nesta etapa.

## Etapa 3 — 30/12/2026
Com avisos de preservação e tempo decorrido, a grade reduzia a lista de 11 ferramentas a zero pixels em janela de 960 × 600 a 200%. A grade agora mantém a altura do conteúdo e rola dentro do painel. O cabeçalho acompanha o conteúdo e o rodapé permanece separado. A rolagem pode continuar no painel ao alcançar o fim da lista.

Validação em WebKitGTK com tela virtual, interface compilada, inventário simulado e diálogo de desinstalação reproduzido com os estilos do produto. Em 960 × 600 e 1280 × 800, zoom nativo de 70%, 100%, 125% e 200%, seis estilos e duas opções de tema, passaram as 96 combinações. Conferidos início e fim da rolagem no plano, alinhamento à base, separação dos botões e altura da lista em dois tamanhos de diálogo. O estilo Windows 98 mantém sua paleta própria. TypeScript e Vite passaram. O Playwright listou 103 testes, incluindo a nova regressão, mas não executou a suíte por falta do Chromium. Pendente validação interativa em Mint/Ubuntu. Sem pacote nesta etapa.

## Etapa 4 — 30/12/2026
O botão de instalação do conjunto OpenClaw explicita acesso local e início automático. O resumo detalha permissões e skills. Ativar um perfil personalizado agora usa um botão de autorização acompanhado do aviso de franquia e API paga. A ativação continua sujeita à validação pelo backend. GitHub pessoal, conta dos agentes e provedor de IA têm orientações distintas.

A remoção de ferramentas pelo auxiliar Polkit informa o efeito sobre todos os usuários. O instalador distingue cancelamento e falha de autorização e explica o pedido antes da instalação e da limpeza opcional. Limite de #109 — a política própria ainda não está instalada no primeiro pedido do pkexec. A janela do Linux pode continuar em inglês com apt-get. Mantida autenticação nativa sem coletar senha ou alterar a política global.

Passaram 211 testes Python, TypeScript, Vite e quatro cenários GTK com processo de instalação simulado. Em WebKitGTK com respostas locais simuladas foram verificados o botão de instalação em 960 × 600 a 200% nos seis estilos e duas opções de tema e a duplicação e ativação do perfil Estudos. Os 103 testes Playwright foram enumerados, sem execução por ausência do Chromium. Aguardam validação em Mint os diálogos reais de autenticação. Sem pacote novo.

Próxima ação — etapa 5, Orquestrador permanente e subagentes sob demanda.

## Etapa 5 — OpenClaw + Subagentes

Instalação nova com um Orquestrador (main), skills no workspace principal e até três subagentes simultâneos. Pedidos comuns usam delegação nativa. Nos projetos Adaptive, execução e revisão continuam como funções do protocolo. Uma adaptação aplicada em cópia temporária verificada do Adaptive 4934e64 usa sessões de subagente do main por tarefa e tentativa. A revisão exige confirmação de leitura apenas pelo Gateway. Preservamos instalações com Executor ou Revisor permanente, sem migração automática.

OpenClaw 2026.12.16 em HOME isolado validou a configuração e listou apenas main. O Gateway aceitou sessions.patch com permissionMode read-only no modelo padrão. Com seleção explícita de openai/gpt-6.3-astra, informou runtime indisponível. A chamada com modelo explícito ainda precisa de validação em ambiente autenticado. Não houve inferência, execução real de skills ou confirmação do retorno no Control Room.

Passaram 212 testes Python com DEVSTATION_ADAPTIVE_SOURCE apontando para a exportação da revisão fixada, 128 testes Rust, TypeScript e build Vite. O teste do Adaptive aplica a adaptação real e simula o transporte para conferir sessões distintas, nova tentativa e bloqueio sem confirmação da restrição.

Próxima ação — etapa 6, regressão e empacotamento. Conferir também o ciclo de delegação autenticado e as limitações de autenticação gráfica da etapa 4.

## Etapa 6 — entrega experimental
30/12/2026 · 2.22.0-beta.1 · devstation-beta-2-22

Passaram 212 testes Python com a exportação fixada do Adaptive, 128 testes Rust do núcleo e 2 do desktop. TypeScript, Vite, compilação release, AppStream, integridade do ZIP e verificação do instalador extraído concluídos. As verificações com respostas simuladas no WebKitGTK em 1280 × 800 não apontaram falhas. O executável do Chromium está ausente, portanto não executamos a suíte Playwright.

O teste isolado do dpkg preservou arquivos pessoais e o pacote legado. Em sistemas de arquivos isolados do Mint 22.3 e Ubuntu 24.04.3, APT instalou e reinstalou a 2.22 ao lado da 2.16. Verificamos dependências do desktop, versão e remoção pelo auxiliar. A primeira limpeza pelo APT falhou ao trocar grupos no namespace. Repetimos o ciclo com o usuário do APT ajustado para root apenas no isolamento de teste. Limpeza e auditoria concluídas nos dois ambientes.

Próxima ação em VM limpa — testar autorização gráfica, configuração e reabertura do Oracle completo, HR.EMPLOYEES e registro confirmado com COMMIT após reinício. Testar também delegação autenticada, revisão e retorno ao Control Room. Esses cenários reais permanecem sem homologação. A autenticação inicial do Linux ainda pode exibir o comando em inglês.

### SHA-256
~~~
037241a83d1eed64da27909ea59c2456e8e0913eaf15dd3df79aa136532b2862  Devstation-Beta-2.22.deb
e803bffc65afba44676a2b58cd060bc23a7d97255a07465ced5510aa6c9a376d  Devstation-Beta-2.22.run
0b2ec6681aaa63fe61a11ca172cd5093d46dafa8adf610f440fcf2f937bd28b7  Devstation-Beta-2.22.zip
~~~
