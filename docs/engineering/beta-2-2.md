# Beta 2.2 — recuperação da experiência de instalação gráfica

19/12/2026 · versão 2.2.0-beta.1 · pacote amd64 devstation-beta-2-2.

Os registros e a captura da Beta 1.6 confirmam que a entrega antiga era um ZIP contendo texto executável, que abria um assistente em sessão de usuário. A partir da Beta 1.8, a instalação nativa passou a abrir o instalador do sistema quando se clicava no .deb. A Beta 2.1 modificou a abertura do aplicativo, não a instalação do pacote.

A distribuição recomendada passa a ser um ZIP contendo apenas **Instalar Devstation Beta 2.2**, arquivo textual executável com o pacote .deb embutido. O ZIP declara Unix e 0755; extrair em Linux e clicar duas vezes, escolhendo Executar quando o Nemo perguntar. A preferência do gerenciador de arquivos pode exibir ou bloquear executáveis; não contornamos essa proteção. Não é o antigo instalador pessoal: a instalação é APT/dpkg nativa e as ferramentas/dados existentes permanecem preservados.

- O conteúdo binário é codificado em Base64, conferido com SHA-256 e extraído em diretório temporário privado. Pacote, versão e arquitetura são verificados antes de iniciar. O hash não é assinatura de distribuição; obtenha a versão de fonte confiável.
- Uma janela GTK centralizada com o logo/tema neon apresenta autorização, progresso indeterminado, detalhes técnicos recolhidos e opções de remoção explícita de versões antigas e atalho. A senha permanece no sistema (pkexec). Não forçamos a remoção de outros pacotes.
- A mesma janela muda para o estado de conclusão após sucesso APT e confirmação dpkg: OK fecha, Abrir Devstation fecha e abre a interface principal. Falhas não mostram sucesso e permitem fechar ou tentar novamente. A opção de remover a Beta 2.1 só aparece se detectada.
- A tela de boas-vindas da versão 2.1 é preservada; o .deb convencional é gerado separadamente para administradores. Não existe personalização de GDebi ou alteração de associação MIME.

## Verificação

- Compilação TypeScript, Tauri desktop e CLI release concluída; pacote nativo compilado. 120 testes Python, 119 Rust e seis testes Playwright dirigidos aprovados.
- ZIP final extraído com Info-ZIP: uma entrada, modo 0755, detectada por file como script Bash UTF-8 executável. Executado diretamente após extração (sem chmod); identidade e integridade do pacote interno confirmadas. Checksums dos artefatos conferidos.
- O executável extraído abriu a janela GTK nativa em servidor X virtual, sem autorização APT. Teste de ponta a ponta da apresentação confirmado com xwininfo. Em teste separado dos widgets GTK com APT/dpkg simulados e logo embarcado, verificadas as telas inicial, progresso, conclusão, OK fecha a última janela e falha sem sucesso com tentativa/Fechar. A aparência inicial e final foi inspecionada.
- Ciclo dpkg isolado aprovado: instalação, reinstalação, remoção e purge preservaram pacote Alpha e dados pessoais. Dependências forçadas exclusivamente no teste isolado. AppStream CLI indisponível; consistência XML/desktop validada.
- O servidor virtual não é o Linux Mint Cinnamon do usuário; a operação APT autenticada real, comportamento do extrator/gerenciador Nemo e abertura do aplicativo na VM permanecem para homologação. Não declaramos assinatura ou homologação de produção.
