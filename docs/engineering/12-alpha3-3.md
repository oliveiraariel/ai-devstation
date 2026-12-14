# Alpha 3.3 · Visão Geral e perfil Estudos

Feche a Alpha anterior. Extraia o ZIP e execute **Instalar AI DevStation Alpha 3.3**. O instalador mantém os [controles da Alpha 3.2](12-alpha3-2.md). [Manifesto de integridade](../../packaging/alpha3-3/SHA256SUMS).

## Visão Geral

A leitura percorre os 142 itens cadastrados. A tabela abre em ordem alfabética com as ferramentas instaladas. **Mostrar não instaladas** acrescenta o grupo abaixo. **Ocultar não instaladas** recolhe o grupo. Dúvidas sobre a presença de uma ferramenta ficam em seção própria. Os filtros de situação abrangem também os itens recolhidos.

O inventário usa as fontes conhecidas do Linux, registros de pacotes, Flatpak, caminhos específicos e metadados dos ambientes DevStation. Não percorre arbitrariamente todos os projetos nem executa binários dos projetos. Instalações em locais diferentes podem não ser encontradas. Uma ausência vale para o escopo pesquisado. O registro de execução por si só não comprova a presença atual.

As referências do APT e Flatpak dependem dos índices locais. Há consultas às fontes principais e, para pacotes compatíveis detectados, às APIs públicas de npm e PyPI com o nome público do pacote. Nem toda integração disponibiliza uma versão comparável. Versões oficiais podem diferir da disponível para a distribuição Linux. A ferramenta não deduz a existência de uma conta HR pela presença de um arquivo de credenciais.

## Correção APT

Antes, um pacote com dependência que precisava de atualização bloqueava todos os itens APT da seleção. A prévia agora mostra as atualizações necessárias, rejeita remoções e regressões de versão, pede autorização e revalida o plano. Em conflito, recalcula o grupo por ferramenta para manter as instalações compatíveis. Dependentes de itens indisponíveis continuam protegidos.

Se necessário, **Atualizar índice APT e reavaliar** solicita a autorização do Linux para atualizar as listas dos repositórios. Revise novamente as dependências antes de autorizar a instalação. O DevStation não executa atualização geral do sistema. A ausência de pkexec recebe mensagem específica.

## Verificação

- 119 testes do núcleo Rust, 57 testes Python e 52 de interface.
- Simulação isolada do APT com índice Debian e libsqlite3-0 anterior à versão candidata. O plano de Git, Podman, SQLite e Python venv foi recusado pelo código anterior e aceito pelo novo. Não houve instalação no sistema de teste.
- Pendentes a instalação autorizada no Linux Mint 22.3 e o teste integral do Oracle. Esta entrega continua experimental.
