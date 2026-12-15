# Alpha 3.5 · Manutenção pela Visão Geral

## Uso

Escolha uma lista, marque uma ou mais ferramentas e revise a operação. O botão de atualização exige itens com atualização detectada. Use a lista de não instaladas para instalar com dependências. Os comandos de manutenção operam sobre os itens marcados, sem expandir o perfil inteiro. Mudar de filtro limpa a seleção. O plano precisa ser confirmado e é conferido novamente na execução.

O perfil Estudos preserva o VS Code encontrado. A versão 3.4 marcava a etapa de teste como se fosse uma instalação na fila. A seleção individual do editor ainda permite o teste automático. A substituição do aplicativo é uma operação explícita.

## Origens

- Pacotes APT usam a versão candidata para atualizar e a versão instalada para reinstalar. A simulação recusa remoções e regressões de versão. Confira as dependências antes de autorizar o Linux. Um pacote antigo pode ter saído do repositório.
- Flatpak de usuário no Flathub, extensão da Oracle, VS Code gerenciado, SQL Developer Desktop com versão fixada, Node, uv e pacotes gerenciados têm verificações por origem. A troca de arquivos gerenciados preserva cópias na pasta preservados. Projetos modificados ou com diretório compartilhado têm proteção contra substituição.
- Ações sem suporte seguro ficam indicadas na revisão. Guias continuam manuais. Esta versão não substitui o volume do Oracle nem recria HR para atender a um pedido de reinstalação. A remoção preserva as proteções para itens essenciais ou compartilhados.
- O botão Instaladas inclui ferramentas atualizadas e desatualizadas. Sem referência comparável, a linha mantém o estado instalada. HR é um esquema sem versão de aplicativo. A leitura cobre origens conhecidas, incluindo binários, serviços e bibliotecas locais. Falhas de leitura reais ficam em Requerem atenção. Não há garantia de detectar instalações avulsas fora dos locais pesquisados.

## Progresso e ensaios

Uma barra acompanha o item ativo. Tamanho conhecido permite mostrar porcentagem. O APT fornece progresso por fase do lote compartilhado. O Podman pode informar camadas iniciadas. Sem medição, há indicador de atividade e relógio. A saída bruta dos processos não é enviada à tela.

119 testes Rust, 68 Python e 57 Playwright. Simulação local com apt-get para atualização e reinstalação. Ambiente de desenvolvimento sem base dpkg do Linux Mint. Homologação real de operações administrativas, repositórios e aplicativos externos ainda pendente. Pacote experimental com chave de teste.
