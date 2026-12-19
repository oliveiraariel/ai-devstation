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

Identidade exclusiva por versão evita que instalar/retirar uma Beta altere arquivos de outra. Não instalar como root fora do APT; não usar hooks que escrevam no HOME nem autostart. O atalho de menu nativo pertence ao pacote; atalhos pessoais adicionados manualmente não pertencem ao dpkg. A distribuição anterior ZIP pessoal foi aposentada; o código do desinstalador antigo é mantido exclusivamente para testes de regressão/recuperação, não incluído no novo pacote. Não executar versões simultaneamente: elas preservam os mesmos dados e gerenciam o mesmo ambiente. A renderização dos nomes por versões antigas do Mintinstall depende de seu catálogo/cache; a identificação dpkg, a descrição e o metadado AppStream são versionados.

## Instalação e remoção

Abra o .deb com GDebi/instalador de pacotes ou use `sudo apt install ./Devstation-Beta-1.8.deb` na pasta do download. APT resolve dependências. Confirme `dpkg-query -W devstation-beta-1-8` e procure Devstation no menu e no Gerenciador de Aplicativos. Em caso de catálogo sem a entrada local, Synaptic lista o pacote instalado pelo seu nome exato. Feche o aplicativo e termine operações em andamento antes de remover pelo gerenciador/Synaptic ou `sudo apt remove devstation-beta-1-8`. Sem scripts de remoção no HOME; ferramentas, histórico, projetos e bancos permanecem. Não executar autoremove sem revisão.

## Limpar registro antigo separadamente (opcional; não automático)

Na VM, verifique primeiro `dpkg -l ai-devstation`. Se `ii` (instalado) ou `rc` (configuração residual), confira a versão e execute `sudo apt purge ai-devstation` para retirar especificamente a Alpha/pacote antigo. Se não houver pacote, fechar/reabrir o Gerenciador de Aplicativos e verificar o cache; uma entrada pesquisável não prova instalação. Para Beta pessoal, use seu desinstalador original (feche o aplicativo antes e preserve os dados). Confira o destino do atalho antigo antes de apagar manualmente apenas um atalho quebrado. Não apagar ~/.local/share/ai-devstation, ambientes, bancos, projetos ou ~/.local/bin em massa. A Beta 1.8 não remove automaticamente outras versões.

## Validação e pendências

112 testes Python aprovados, incluindo identidade, metadados e isolamento do pacote. Teste de ciclo dpkg isolado inclui instalação, reinstalação, remoção e purge em conjunto com um pacote Alpha inerte de teste, checando arquivos pessoais. A compilação e os testes em Ubuntu de CI ainda estão pendentes; a homologação visual no Mint/Cinnamon real e o teste com as versões históricas reais continuam pendentes.
