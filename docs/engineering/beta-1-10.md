# Beta 1.10 · Seleção individual e integração Mint

19/12/2026 · Base Beta 1.9: `9ceb1ac1476e356f863e22f0ee2ebfb666ca32b8`. Versão interna 1.10.0-beta.1, pacote devstation-beta-1-10 amd64.

## Correções

- Mintinstall: o print mostra o identificador Alpha ai-devstation, mas não prova que esteja instalado; Beta 1.8 não encontrada pela busca. O pacote novo tem entrada de menu pelo próprio nome Debian, ícones hicolor e pixmaps pelo mesmo nome, metainfo AppStream e executável declarado. Assistente chama o helper do Mint em sessão de usuário, e Preferências permite atualizar o catálogo de novo. Não altera arquivos internos do Mintinstall.
- O assistente identifica exclusivamente pacotes históricos Alpha 1, Beta 1.8 e Beta 1.9 instalados, oferece checkboxes opcionais e só remove os escolhidos após instalar a nova versão e simular remoção exclusiva pelo APT. Sem purge ou autoremove, sem alterações em dados do usuário por root. A Alpha pode estar presente apenas no cache; reabrir o gerenciador após atualizar. Outros pacotes/versões não são removidos.
- Revisão da instalação com seleção independente. Desmarcar dependência pede confirmação com os consumidores potenciais; cancelar conserva seleção; confirmar retira só o item e mantém as demais linhas revisáveis. O executor valida exclusões explícitas do catálogo e vincula a revisão à seleção; dependências omitidas não são enfileiradas automaticamente pelo Devstation. APT resolve dependências obrigatórias; ferramentas sem pré-requisitos podem falhar e não devem ser marcadas como verificadas. Exclusões são temporárias, não alteram perfis salvos.
- Desinstalação do perfil acessível direto na tela de perfis, manutenção da revisão de remoção e opção de remover seleção avulsa (inclusive vários itens) no catálogo e Visão geral. Remoção individual explícita permite desvincular múltiplos perfis após revisão, porém mantém consumidores ativos, aplicações preexistentes não atribuídas ao perfil e componentes essenciais protegidos. Bancos de dados, projetos e configurações preservados conforme política anterior.

## Limites

Aparecimento no Mintinstall não confirmado em sessão Cinnamon real. O pacote é registrado pelo APT/dpkg; o catálogo do Mint pode manter cache ou filtros próprios. Não modificar o Mintinstall para forçar presença. Se necessário, reabrir após executar `mintinstall-update-pkgcache` como usuário comum e conferir `dpkg-query -W devstation-beta-1-10`/Synaptic. Não substituir artefatos históricos. Teste em VM descartável com snapshot antes de usar.

## Evidências

- Build TypeScript/Vite e binários Rust release concluídos (bibliotecas GTK/WebKit de runtime presentes; SDK completo indisponível).
- 118 testes Python, 119 testes Rust e 12 testes Playwright selecionados passaram. Os testes de interface incluem cancelamento e confirmação de omissão, manutenção dos itens restantes, payload com exclusões consistente, instalação avulsa pela Visão geral, remoção perfil/avulsa e preparação APT.
- Ciclo dpkg isolado de instalação, reinstalação, remoção e purge do pacote novo aprovado, preservando pacote Alpha de teste e HOME; verificação de ícone e entrada desktop no manifesto. ZIP contém o mesmo .deb e lançador executável. Validação XML por unidade e desktop-file-validate realizadas; appstreamcli indisponível no executor. Não equivale à homologação visual/Polkit/APT real em Mint.
- [SHA256SUMS](../../packaging/beta-1-10/SHA256SUMS).
