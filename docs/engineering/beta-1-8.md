# Beta 1.8 — Devstation: instalação e remoção nativas

19/12/2026. Autorização do responsável: corrigir a instalação/desinstalação, distinguir versões instaladas e adotar o nome Devstation (Beta 1.8). Base: [Beta 1.7](https://github.com/oliveiraariel/ai-devstation/commit/0866b4711bbd06b5a36c41452ab18504d561aba3), incorporando os registros documentais posteriores da main. Versão interna 1.8.0-beta.1.

## Causa verificada no código

- [Alpha 1](https://github.com/oliveiraariel/ai-devstation/blob/5af18e632a4fc06897ad508a01af9f5d83367c00/packaging/build-deb.sh): pacote nativo `ai-devstation`, versão 0.1.0~alpha.1, executáveis em /usr/bin e entrada /usr/share/applications/io.github.oliveiraariel.aidevstation.desktop. O print mostra esse nome e descrição; não prova que ainda está instalado (pode ser registro residual ou cache).
- Betas pessoais anteriores (1.6/1.7): instalador ZIP copia binários em ~/.local/opt/ai-devstation/VERSÃO; entradas de menu em ~/.local/share/applications com o mesmo ID para todas as versões; não registra um pacote no dpkg/APT. A versão fica invisível como pacote instalado, e entradas compartilhadas/atalhos antigos podem persistir.
- O .deb usado como intermediário na geração do ZIP anterior também reutilizava o nome do pacote, um caminho comum e hooks que tentavam criar atalhos nos diretórios pessoais. Esses atalhos não pertenciam ao manifesto do dpkg.

## Novo contrato de distribuição

| Item | Beta 1.8 |
|---|---|
| Arquivo | Devstation-Beta-1.8.deb (amd64; Mint 22 / Ubuntu 24.04 compatíveis em princípio; testar) |
| Nome visível | Devstation (Beta 1.8) |
| Cadastro APT/dpkg | devstation-beta-1-8, versão 1.8.0~beta.1 |
| CLI / lançador | /usr/bin/devstation-beta-1-8, /usr/bin/devstation-beta-1-8-desktop |
| Binário gráfico | /usr/lib/devstation/beta-1-8/desktop |
| Menu | /usr/share/applications/io.github.oliveiraariel.devstation.beta18.desktop |
| Metadados e ícone | /usr/share/metainfo/io.github.oliveiraariel.devstation.beta18.metainfo.xml e ícone versionado hicolor |
| Dados pessoais existentes | preservados; diretórios internos ai-devstation e identificador interno Tauri permanecem por compatibilidade das preferências e perfis |

Identidade exclusiva por versão evita que instalar/retirar uma Beta altere arquivos de outra. Não instalar como root fora do APT; não usar hooks que escrevam no HOME nem autostart. O atalho de menu nativo pertence ao pacote; atalhos pessoais adicionados manualmente não pertencem ao dpkg. A distribuição anterior ZIP pessoal foi aposentada; o código do desinstalador antigo é mantido exclusivamente para testes de regressão/recuperação, não incluído no novo pacote. Não executar versões simultaneamente: elas preservam os mesmos dados e gerenciam o mesmo ambiente. O código atual do [Mintcommon AptPkgInfo](https://github.com/linuxmint/mintcommon/blob/e12b76895b32febbb1539df52dcea0cdfee84601/usr/lib/python3/dist-packages/mintcommon/installer/pkgInfo.py#L125-L138) capitaliza o nome técnico do pacote para o título APT. Portanto, o Gerenciador pode mostrar Devstation-beta-1-8, enquanto menu, janela, descrição e AppStream usam Devstation (Beta 1.8). Não foi alterado o gerenciador do sistema. A entrada pesquisável depende de atualização do catálogo.

## Instalação e remoção

Abra o .deb com GDebi/instalador de pacotes ou use `sudo apt install ./Devstation-Beta-1.8.deb` na pasta do download. APT resolve dependências. Confirme `dpkg-query -W devstation-beta-1-8` e procure Devstation no menu e no Gerenciador de Aplicativos. Em caso de catálogo sem a entrada local, Synaptic lista o pacote instalado pelo seu nome exato. Feche o aplicativo e termine operações em andamento antes de remover pelo gerenciador/Synaptic ou `sudo apt remove devstation-beta-1-8`. Sem scripts de remoção no HOME; ferramentas, histórico, projetos e bancos permanecem. Não executar autoremove sem revisão.

## Limpar registro antigo separadamente (opcional; não automático)

Na VM, verifique primeiro `dpkg -l ai-devstation`. Se `ii` (instalado) ou `rc` (configuração residual), confira a versão e execute `sudo apt purge ai-devstation` para retirar especificamente a Alpha/pacote antigo. Se não houver pacote, usar o menu do Gerenciador de Aplicativos para [atualizar a lista de pacotes](https://github.com/linuxmint/mintinstall/blob/579dd179d02590a71dd8a8803d76f229f5e83281/usr/lib/linuxmint/mintinstall/mintinstall.py#L881-L885) e reabrir se necessário; uma entrada pesquisável não prova instalação. Para Beta pessoal, use seu desinstalador original (feche o aplicativo antes e preserve os dados). Confira o destino do atalho antigo antes de apagar manualmente apenas um atalho quebrado. Não apagar ~/.local/share/ai-devstation, ambientes, bancos, projetos ou ~/.local/bin em massa. A Beta 1.8 não remove automaticamente outras versões.

## Validação e pendências

112 testes Python aprovados, incluindo identidade, metadados e isolamento do pacote. Teste de ciclo dpkg isolado inclui instalação, reinstalação, remoção e purge em conjunto com um pacote Alpha inerte de teste, checando arquivos pessoais. O [build GitHub Actions 50491724498](https://github.com/oliveiraariel/ai-devstation/actions/runs/50491724498) concluiu com sucesso a compilação exata dos [fontes Beta 1.8](https://github.com/oliveiraariel/ai-devstation/commit/9b00ec94ad3766e1d11861373384f05acf6ca866), 112 testes Python e 119 testes Rust. Build de TypeScript/Vite e binários Rust/Tauri aprovados. Desktop-file-validate e appstreamcli validate aprovados. O ciclo dpkg isolado confirmou instalação, reinstalação, remove e purge, preservando a Alpha inerte de teste e marcadores de dados pessoais. O APT do runner Ubuntu 24.04 instalou o .deb real, confirmou o pacote e sua versão no cadastro, executou a CLI, removeu, reinstalou e purgou o pacote. O manifesto e a versão CLI foram verificados novamente após o download do artefato. A homologação visual no Mint/Cinnamon real, Playwright e o teste com instalações históricas reais continuam pendentes.

### Artefato

- [Build e logs](https://github.com/oliveiraariel/ai-devstation/actions/runs/50491724498) · [artefato de CI](https://github.com/oliveiraariel/ai-devstation/actions/runs/50491724498/artifacts/17311820428) (retenção 14 dias).
- Devstation-Beta-1.8.deb, amd64, 4.017.016 bytes; [SHA-256](../../packaging/beta-1-8/SHA256SUMS): `663274d454af892ad64c3f43404153b7e440bd9de3d72ce33695728cc97440f3`.
- ZIP de artefato do GitHub e pacote interno tiveram SHA-256 confirmados após transferência. Instalador disponível para teste; sem assinatura própria e sem homologação de produção.
