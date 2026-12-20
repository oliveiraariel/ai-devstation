# Beta 2.5 · Oracle HR após reinstalar Estudos

20/12/2026 · Devstation 2.5.0-beta.1 · Linux amd64

A Beta 2.4 gravava em hr-disabled o ID do contêiner removido. Ao recriar o contêiner sobre o mesmo volume, a presença das sete tabelas podia encerrar a configuração antes do desbloqueio. A conexão falhava com ORA-28000.

A Beta 2.5 vincula a desativação ao volume do laboratório. Para um marcador antigo com ID diferente exige registro de bloqueio, remoção, restauração e recibo do banco atual. Confere a identificação do laboratório, montagem, segredo, porta local e credencial privada. A reativação não recria as tabelas nem redefine a senha. Só limpa o marcador depois de verificar a conta aberta, o login e as sete tabelas. Contas bloqueadas sem marcador não são desbloqueadas automaticamente.

Para recuperar a instalação afetada, feche o SQL Developer e a versão anterior, instale a Beta 2.5 sobre o mesmo ambiente e execute Instalar no perfil Estudos com Oracle HR selecionado. Abra a conexão pelo botão Abrir Oracle HR. A Visão geral mantém o botão durante uma leitura inconclusiva quando a seleção inclui HR.

Passaram 119 testes Rust, 126 Python e 11 cenários selecionados de interface. A regressão usa arquivos e histórico SQLite temporários, com respostas de Podman e Oracle simuladas. O registro da Oracle recusou o acesso à imagem neste ambiente. A homologação no Mint com Oracle real e a validação AppStream continuam pendentes.

Build de produção, ciclo dpkg isolado e integridade do instalador extraído verificados. SHA-256 do ZIP 53a940c27c3a17fc5356da4248a6c6028d768d0a2f3ab8f235923ce2f6f7f788.
