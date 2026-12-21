# Devstation Beta 2.8 — 20/12/2026

Versão experimental 2.8.0-beta.1, pacote devstation-beta-2-8 para amd64. Base Beta 2.7, commit 8a4a12742efcf6b687b2a41c1f05840b84502047.

## Autorização do APT

A atualização dos índices e a aplicação do lote usavam chamadas privilegiadas separadas. Agora o aplicativo abre uma única sessão via pkexec por operação de instalação, atualização ou reinstalação APT. O auxiliar instalado pelo pacote restringe os nomes ao catálogo da seleção e verifica versões e alterações por simulação antes da escrita. Mantém o progresso da Beta 2.7. A senha permanece com o Linux.

A sessão aceita um lote, encerra ao receber fim de entrada ou ao concluir e expira após 15 minutos aguardando o plano. Se expirar ou houver divergência, refaça a operação. Outras tarefas administrativas podem pedir autorização própria. A remoção em lote permanece separada.

## Janelas externas

Instalador e desinstalador GTK sem barra de título do sistema. Arraste pela marca. Use os botões internos para cancelar ou concluir. Esc fecha em repouso. A janela principal mantém a barra do sistema.

## Evidências e pendências

- Compilados aplicativo e instalador. 119 testes Rust, 131 Python e 75 Playwright passaram.
- APT e dpkg reais em ambiente isolado com pacote de teste para instalar, atualizar e reinstalar. Autenticação simulada. Testes de rejeição de versões fora do plano e de seleção indevida.
- Ciclo dpkg isolado do Devstation com remoção, reinstalação e expurgo, mantendo dados do usuário e pacote legado. Manifesto, versão e instalador extraído verificados.
- Pendente validar AppStream com appstreamcli, ausente no ambiente. Sem homologação em Mint ou Ubuntu. Conferir no Cinnamon o arraste, o encerramento e a quantidade de diálogos Polkit por lote. Repetir atualização inicial e ciclo completo de Estudos com Oracle HR na VM.
- Extraia o ZIP no Linux e execute Instalar Devstation Beta 2.8. Feche versões anteriores antes de iniciar. Para renovar a lista no Mint, use Atualizar catálogo do Mint em Preferências e reabra o Gerenciador de Aplicativos.

## SHA-256
```
b830237d612d1f2f2f13bbdd1332926d913e638dcfb01c54d14ad761a95c5b29  Devstation-Beta-2.8.deb
7cc350e46cf3709c3ac6a69c7eb0fc050e49840d3ea4ecfc56be9468064a857f  Devstation-Beta-2.8.run
080aac789d182710e40c3a669667d3496e058ca145afc82e4ab9f55d65bda64e  Devstation-Beta-2.8.zip
```
