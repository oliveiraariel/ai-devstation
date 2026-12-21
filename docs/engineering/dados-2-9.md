# Dados persistidos pelo Devstation na Beta 2.9

[Auditoria](auditoria-2-9.md) · [Conceitual](06.md) · [Lógico](07.md) · [Físico](08.md)

O núcleo e o adaptador desktop usam arquivos SQLite distintos. A Visão geral agrega resultados em memória. Uma linha na tela não identifica, sozinha, qual arquivo precisa ser recuperado. Os dois esquemas não têm uma chave estrangeira em comum.

## Núcleo e migrações

O [módulo Rust](../../src/executor/history.rs) usa rusqlite e resolve o diretório de estado pelo XDG_STATE_HOME absoluto ou por ~/.local/state. Dentro dele fica `ai-devstation/history.sqlite`. O [utilitário Python](../../migrations/database.py) conhece os mesmos três scripts. A versão do esquema é 3 e independe do número da Beta.

| Migração aplicada | Tabelas acumuladas | FKs | Índices explícitos | Gatilhos | Visões |
|---|---:|---:|---:|---:|---:|
| [001](../../migrations/001_base.sql) | 24 | 40 | 2 | 45 | 1 |
| [002](../../migrations/002_consultas.sql) | 24 | 40 | 26 | 45 | 1 |
| [003](../../migrations/003_historico.sql) | 26 | 41 | 27 | 45 | 1 |

Contagem por sqlite_schema com SQL explícito e pragma_foreign_key_list. Exclui índices automáticos de chaves. O teste test_logical_dictionary aplica até 002 e compara o dicionário de 24 relações. As duas relações seguintes complementam o modelo de referência.

| Relação técnica | Colunas e restrições |
|---|---|
| ExecutionLog | execution TEXT PK com 1 a 96 caracteres, revision TEXT, started INTEGER positivo, finished INTEGER opcional, status TEXT. Ambos os instantes são segundos Unix no [diário](../../src/executor/journal.rs). |
| ExecutionEvent | execution TEXT FK para ExecutionLog.execution, name TEXT, payload TEXT, digest TEXT de 64 caracteres. PK composta por execution e name. Todos obrigatórios. |

Uma execução admite zero ou muitos eventos. Cada evento pertence a uma execução. As tabelas são STRICT. O estado open exige finished nulo. closed e uncertain exigem fim preenchido. O índice único parcial single_pending restringe a um único registro não encerrado, incluindo o incerto. Um registro fechado não garante que todos os testes funcionais passaram.

O [executor](../../src/executor/history.rs) registra eventos e verifica o esquema. As tabelas do modelo de domínio existirem no arquivo não demonstra que toda operação da interface preencha esse modelo. Ao investigar uma instalação, identifique a rota que executou a tarefa.

## Adaptador da janela Linux

O comando Tauri chama o [adaptador de lote](../../desktop/src-tauri/src/batch.rs). Em [install.py](../../desktop/src-tauri/src/install.py), db() abre `~/.local/share/ai-devstation/operations.sqlite` com sqlite3 e cria as relações ausentes por CREATE TABLE IF NOT EXISTS. Esse procedimento não executa as migrações do núcleo.

| Tabela | Estrutura física | Responsabilidade |
|---|---|---|
| operations | started INTEGER, tool TEXT, state TEXT. Sem PK declarada. | Uma ferramenta pode ter muitas operações. A gravação usa segundos Unix e a atualização localiza a linha por rowid. |
| receipts | tool TEXT PRIMARY KEY, detail TEXT NOT NULL | Recibo serializado em JSON. A rotina track substitui o detalhe da ferramenta. |
| uses | tool TEXT, owner TEXT, PRIMARY KEY(tool, owner) | Associação entre ferramenta e perfil. Vários perfis podem compartilhar uma ferramenta. |

A associação por tool é lógica. O DDL não declara FKs nessas três tabelas. Não presumir exclusão em cascata, equivalência entre tool e execution ou integridade referencial imposta pelo SQLite. O caminho de gravação distingue instalação, remoção, atualização e reinstalação.

## Da consulta até a tela

1. O comando [local_history](../../desktop/src-tauri/src/main.rs) solicita os resumos do executor e os do lote.
2. A função history() do Python retorna lista vazia se não houver arquivo. Havendo arquivo, seleciona as últimas 50 linhas por rowid decrescente, filtra os IDs conhecidos e traduz state em indicadores de apresentação.
3. O Rust combina as listas, ordena por started decrescente e conserva até 50. A consulta pode mostrar menos linhas após a filtragem. O limite visual não constitui política de exclusão.
4. Uma falha de leitura exige diagnóstico. Histórico anterior não substitui a nova verificação do estado instalado.

## Recuperação e fronteiras

O comando history backup cobre o diário do núcleo. history restore produz uma cópia separada. Para recuperar o ambiente completo, inventariar também a base da interface, configurações, arquivos de usuário e volumes. Com escritores parados, preservar os originais e validar as cópias em ambiente isolado. Não anexar backups a issues públicas.

O [esquema HR](../../desktop/src-tauri/src/hr/hr_create.sql) pertence ao Oracle do perfil Estudos. Suas sete tabelas são regions, countries, locations, departments, jobs, employees e job_history. A [reativação do laboratório](beta-2-5.md) depende do volume e dos registros de instalação. Essas tabelas não entram nas contagens SQLite.
