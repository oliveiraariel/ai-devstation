# Beta 2.0 — instalador gráfico independente

19/12/2026 · versão interna 2.0.0-beta.1, pacote amd64 devstation-beta-2-0.

## Escopo

O duplo clique no .deb abre o instalador do sistema, cuja aparência e botão de confirmação não pertencem ao Devstation. Para oferecer a experiência própria sem modificar o Mint, o novo arquivo único Devstation-Beta-2.0.run incorpora o .deb nativo, o assistente GTK 3 e o logo existente. O ZIP alternativo contém somente o .run.

- Janela central, fundo azul-escuro, destaque turquesa neon, logo central e ações claras.
- Instalação via APT com autorização nativa. Barra pulsante durante a operação (não inventa percentuais), detalhes técnicos recolhidos por padrão; falhas mantêm o assistente aberto para revisão e tentativa.
- Após retorno APT bem-sucedido e confirmação da versão instalada pelo dpkg, apresenta diálogo de conclusão com OK. OK fecha o instalador; o aplicativo está no menu Desenvolvimento.
- Mantém atalho opcional pelo usuário, remoção explícita de versões antigas (agora inclui Beta 1.10), atualização do catálogo Mint e desinstalador próprio; nenhuma intervenção no HOME por scripts de pacote.
- Arquivo .run verifica SHA-256 do conteúdo interno antes de extrair e confere a identidade do pacote. A verificação detecta corrupção, não substitui assinatura de distribuição. Não use sudo para abrir o instalador.
- O tema principal e os fluxos de ferramentas da Beta 1.10 foram preservados. O .deb continua disponível para instalação direta, sem o visual personalizado.

## Uso

Na pasta do download: `bash Devstation-Beta-2.0.run`. Ao concluir, abra Devstation (Beta 2.0) no menu Desenvolvimento. Se preferir a instalação do sistema: `sudo apt install ./Devstation-Beta-2.0.deb`. Remoção: `sudo apt remove devstation-beta-2-0`. Versões distintas não devem ser executadas simultaneamente.

## Verificação

Homologação gráfica e instalação APT com autenticação em Linux Mint real permanecem pendentes.

- Compilação de frontend, binário desktop Tauri e CLI em modo release: concluída.
- Python: 119 testes aprovados, incluindo criação do arquivo único com pacote de teste, verificação de identidade, corrupção e argumentos.
- Rust: testes da biblioteca, CLI e integração aprovados.
- Ciclo dpkg isolado (instalação, reinstalação, remoção e purge): aprovado, preservando pacote Alpha e dados pessoais. Dependências forçadas somente nesse teste isolado, não no instalador.
- Arquivo .run final: verificação SHA-256 interna e identidade aprovadas; cópia adulterada rejeitada. Checksums associados aos três artefatos.
- CSS GTK 3 carregado pelo parser. Sem servidor gráfico funcional no ambiente de compilação; não foi possível observar a janela nem o diálogo em execução. AppStream CLI indisponível; validação XML/consistência por teste, validação AppStream completa pendente. Não homologado em Mint real.
