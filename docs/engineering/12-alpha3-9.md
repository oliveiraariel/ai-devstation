# Alpha 3.9 · Migração experimental do laboratório Oracle HR

## Teste recomendado

Use uma cópia da VM ou faça um snapshot com a VM desligada. A migração ainda não foi executada em uma instância Oracle real nesta entrega. É possível instalar diretamente sobre a Alpha 3.7. A instalação do aplicativo não migra o banco.

Feche as conexões SQL, mantenha o contêiner gerenciado em execução e atualize a leitura. Se houver uma versão mais recente, selecione Oracle AI Database Free e clique em Atualizar. Leia o plano antes de autorizar. Reserve 16 GiB livres após baixar a imagem. O consumo pode aumentar conforme o tamanho do banco. O ensaio precisa de memória para duas instâncias temporárias.

## Limites

O inventário usa os três primeiros componentes de VERSION_FULL no FREEPDB1. A etiqueta da imagem sozinha não libera migração. O fluxo só atende o laboratório local gerenciado, com HR ativo, credenciais locais e as sete tabelas de exemplo. Exige ausência de outros usuários de aplicação, PDBs adicionais, conexões abertas e recursos não suportados. Somente HR é migrado. Configurações administrativas, objetos criados como SYS ou SYSTEM e objetos externos ao HR permanecem no original. Não use em bancos de produção.

## Operação

O aplicativo confere a imagem oficial latest em uma instância sem porta publicada. Só prossegue se a versão real da série 23 corresponder à referência revisada. Interrompe o original, copia o volume a frio e executa o Data Pump na cópia. Confere o login, os nomes e estados dos objetos não gerados e as contagens das tabelas, sem comparar cada valor. Publica o novo serviço no endereço anterior e repete as verificações. O contêiner anterior permanece parado com o prefixo devstation-backup- e seu volume original. Essa cópia local não protege contra perda do disco.

Se a troca falhar, o aplicativo tenta restaurar a instância original. Se a operação for interrompida, a próxima leitura identifica oracle-pending-v1.json. Use Atualizar no Oracle para revisar e confirmar a recuperação. Não remova o marcador nem os volumes manualmente. Se o retorno falhar, preserve a VM e recorra ao snapshot. Não há limpeza automática do backup após sucesso.

## Evidências

119 testes Rust, 82 Python e 61 de interface. Testes de controle do fluxo Oracle usam respostas simuladas. Foram testados separadamente o instalador sobre a 3.7 com arquivos de teste, o instalador gráfico sobre a 3.8, o cancelamento e a integridade do ZIP. A validação de SQL, Data Pump, Podman e da troca real de versão no Mint permanece pendente.

- [Oracle Free · migração entre versões](https://docs.oracle.com/en/database/oracle/oracle-database/26/xeinl/moving-from-previous-versions-of-oracle-database-xe-or-free-to-oracle-ai-database-free.html)
- [Podman · importação de volumes](https://docs.podman.io/en/latest/markdown/podman-volume-import.1.html)
