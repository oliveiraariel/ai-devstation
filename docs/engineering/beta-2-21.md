# Beta 2.21 · Oracle completo e autorização

30/12/2026 · Base bd375a7. Recuperar o fluxo de Estudos da Beta 2.16, anterior à Lite. Preservar dados anteriores, sem migração automática entre edições. Manter as demais funções da Beta 2.20.

1. Recuperar seleção, instalação, preparação de HR e abertura da 2.16. Impedir downloads Lite e proteger volumes existentes.
2. Simplificar autorizações de instalação e remoção (#109, #112). Usar o agente Linux e ações específicas do pacote onde disponíveis. Não substituir políticas globais nem coletar senhas.
3. Verificar regressão, textos, argumentos e pacote. Aceite real depende da instalação limpa, consulta dos 107 funcionários e persistência após reiniciar em VM.

Próxima ação planejada é restaurar os componentes Oracle. Fora deste escopo fica #110.

## Entrega experimental

O perfil Estudos volta a incluir diretamente o Oracle AI Database Free completo com HR e SQL Developer. A instalação usa database/free:latest, a criação no USERS com cota de 100M e os scripts da Beta 2.16. A imagem latest pode mudar no registro Oracle. Nenhum seletor de edição ou download Lite. Volumes Lite identificados são preservados e não são convertidos. Para comparar com uma instalação nova, usar VM limpa separada.

Decisão após os testes da etapa 1 — o atalho original da 2.16 voltou a falhar no teste de cliques concorrentes. Mantivemos o auxiliar da 2.20 para coordenar a abertura e aguardar o serviço, além da verificação do JDK 17. A preparação do banco segue a 2.16.

As ações de remoção do perfil e desta versão usam regras Polkit específicas com autenticação administrativa. O auxiliar só aceita os nomes do catálogo, recusa pacotes protegidos e simula a remoção. Para desinstalar o aplicativo, aceita apenas o pacote desta versão. O instalador explica em português a autorização inicial. Antes da instalação, o diálogo do Linux pode exibir o comando apt-get. A limpeza opcional de versões antigas também usa o agente genérico.

Passaram 205 testes Python, 128 do núcleo e 2 do desktop Rust. Compilação TypeScript, AppStream, integridade dos artefatos e conferência dos dois scripts SQL dentro do binário. APT e dpkg isolados no Mint 22.3 e Ubuntu 24.04.3, incluindo coexistência com 2.20 e remoção pelo novo auxiliar. XML e argumentos validados. O serviço polkitd não pôde trocar grupos no ambiente isolado. Sem validação visual, Playwright ou Oracle real. Próxima ação é testar no Mint limpo, consultar HR.EMPLOYEES e reabrir após reiniciar.

### SHA-256
~~~
661d28da35a12e5b66f9fafd170b2d268550a1d0c8a43b6d22b4e71810f83a18  Devstation-Beta-2.21.deb
9a435d32e6b94d4fd099be8c400597972ab4a700aa73f1d058c28b339747bdc3  Devstation-Beta-2.21.run
dc1b1a12e6b885ea2d5daf6fc384b2d6d54c76f7f1073fc9b7a201ea10ea26fc  Devstation-Beta-2.21.zip
~~~
