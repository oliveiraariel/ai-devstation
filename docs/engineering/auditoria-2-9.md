# Auditoria documental do Devstation · 21/12/2026

**Versão examinada** · [Beta 2.9, fontes 16c5be0](https://github.com/oliveiraariel/ai-devstation/tree/16c5be0d3cba0bbe00bf7c8f0bd805f99df7b42f) · 2.9.0-beta.1 · Linux amd64. Na coleta, main e release/beta-2-9 apontavam para essa revisão.

**Conclusão** · A documentação acompanhou as versões nas notas de entrega, mas o plano, o dicionário e os textos da prévia mantinham retratos anteriores. A revisão preserva as atas e acrescenta o estado executável. Há 12 fases aceitas, homologação aberta e duas fases sem aceite. Os procedimentos de entrega e operação são provisórios. Não houve publicação de software nem novo aceite.

## Fontes e evolução

- O [perfil full-system/v1](https://github.com/oliveiraariel/ariel-agent-skills/blob/60936094530c91ebb8af9274a25578c008417d45/documentation-governance/references/full-system-v1.json) define a ordem. O [catálogo](https://github.com/oliveiraariel/ariel-agent-skills/blob/60936094530c91ebb8af9274a25578c008417d45/documentation-governance/references/artifact-catalog.md) identifica os tipos documentais. [F0](../PRODUTO.md) é preparação anterior à contagem. [ETAPAS](../ETAPAS.md) adapta os nomes e pesos ao produto.
- A consulta ao GitHub abrangeu os 100 commits mais recentes, 46 PRs retornadas, 21 referências release/beta e as 21 notas da série 1.0–1.10 e 2.0–2.9. Foram observadas 29 PRs integradas e 17 abertas. A situação de uma PR não determina sozinha o conteúdo da main. Consultar [histórico](../../STATUS.md) e [versões](../../CHANGELOG.md), inclusive a origem das reconstruções 1.3–1.6.
- [PR 27](https://github.com/oliveiraariel/ai-devstation/pull/27) registra a leitura do histórico. [PR 28](https://github.com/oliveiraariel/ai-devstation/pull/28) trata do editor e [PR 29](https://github.com/oliveiraariel/ai-devstation/pull/29) do pacote Alpha. As Betas ampliaram o escopo. A [1.0](beta-1-0.md) inventariou o catálogo, a [1.8](beta-1-8.md) consolidou o pacote por versão e a [2.2](beta-2-2.md) documentou o instalador no ZIP.
- Da 2.3 à 2.9 mudaram atalhos, remoção, laboratório HR, preferências, progresso, autorização e serviços. Use a matriz abaixo para encontrar evidência e pendências. O instalador histórico da 1.8 e a janela simulada da prévia não descrevem o fluxo nativo vigente.

## Fases

| Ordem | ID | Fonte da fase | Situação |
|---:|---|---|---|
| 1 | V | [Visão](V.md) | Aceite registrado |
| 2 | P | [Plano e governança](P.md) | Aceite registrado |
| 3 | 02 | [Levantamento](02.md) | Aceite registrado |
| 4 | 03 | [Especificação](03.md) | Aceite registrado |
| 5 | 04 | [Casos de uso](04.md) | Aceite registrado |
| 6 | 05 | [Mapa de domínio](05.md) | Aceite registrado |
| 7 | 06 | [MER conceitual](06.md) | Aceite registrado |
| 8 | 07 | [DER lógico](07.md) | Aceite registrado |
| 9 | 08 | [Modelo físico](08.md) | Aceite registrado |
| 10 | 09 | [Arquitetura](09.md) | Aceite registrado |
| 11 | 10 | [Backend e API](10.md) | Aceite registrado |
| 12 | 11 | [Interface e integração](11.md) | Aceite registrado |
| 13 | 12 | [Homologação](12.md) | Em andamento, 0/8 aceites documentados |
| 14 | 13 | [Entrega e implantação](13.md) | Guia provisório, fase bloqueada |
| 15 | 14 | [Operação e evolução](14.md) | Guia provisório, fase bloqueada |

## Documentos

E indica essencial, C indica condicional e R indica recomendado. A classificação segue o plano inicial. Um tipo pode ocupar parte de um arquivo ou reunir várias fontes.

| ID | Classe | Localização | Cobertura |
|---|---|---|---|
| DOC-01 | E | [V](V.md) | Visão e público |
| DOC-02 | R | [V](V.md) | Escopo inicial e exclusões |
| DOC-03 | E | [P](P.md) | Plano original e classificação documental |
| DOC-04 | E | [03](03.md) | ERS original e complemento |
| DOC-05 | E | [02](02.md) | Regras de negócio |
| DOC-06 | C | [04](04.md) | Fluxos e exceções |
| DOC-07 | R | [trace.json](trace.json) | 49 critérios e matriz complementar abaixo |
| DOC-08 | R | [02](02.md) | Glossário do levantamento |
| DOC-09 | C | [05](05.md) | Estados e invariantes |
| DOC-10 | C | [dados-2-9](dados-2-9.md) | Três modelos e complemento dos bancos |
| DOC-11 | E | [09](09.md) | Arquitetura e rotas da Beta |
| DOC-12 | R | [09](09.md) | Decisões arquiteturais |
| DOC-13 | C | [09](09.md) | Integrações e contratos |
| DOC-14 | E | [seguranca](seguranca.md) | Segurança e privacidade |
| DOC-15 | C | [11](11.md) | Experiência de uso e lotes |
| DOC-16 | E | [testes](testes.md) | Protocolo de verificação |
| DOC-17 | E | [12](12.md) | Parcial. Evidências por versão e diagnóstico. results.json reservado para ensaios reais |
| DOC-18 | C | [13](13.md) | Procedimento provisório de instalação |
| DOC-19 | C | [14](14.md) | Suporte e recuperação provisórios |
| DOC-20 | E | [STATUS](../../STATUS.md) | Decisões e histórico de execução |

## Verificação

A [especificação](03.md) e o [levantamento](02.md) preservam 12 regras, 20 requisitos funcionais e 10 não funcionais. Os 49 IDs de [trace.json](trace.json) são distintos. Os [14 casos de uso](uc-trace.json) cobrem todos, com 85 vínculos. Os cenários coincidem com [12-preflight.json](12-preflight.json). Esse arquivo retrata a preparação antiga em Debian. Não comprova execução na Beta 2.9.

| Critérios originais | Evidência relacionada | Verificação nos alvos ainda necessária |
|---|---|---|
| CA-001 a 002 | [Pacote](../../packaging/build-deb.sh) e [assistente](../../packaging/installer-run.py) | Instalar o mesmo pacote e conferir menu, terminal, remoção e metadados. |
| CA-003 a 007 | [Catálogo](../../src/catalog/planning.rs) e inventário | Repetir em cada alvo com rede disponível e indisponível. Conferir validade do cache. |
| CA-008 a 013 | [Revisão da seleção](beta-1-10.md) e [planejador](../../src/planner.rs) | Alterar dependência após revisão e confirmar a revalidação do plano. |
| CA-014 a 018 | [Editor](12-editor.md) e [autorização APT](beta-2-8.md) | Testar recusa, retorno ao fluxo e abertura de arquivo na sessão gráfica. |
| CA-019 a 020 | [Serviços do usuário](../../desktop/src-tauri/src/workspace.py) | Exercitar O1 com dois runtimes e consumidores reais. |
| CA-021 a 025 | [Progresso](beta-2-7.md) e [lote](../../desktop/src-tauri/src/batch.rs) | Interromper uma operação e verificar o estado após reabertura. |
| CA-026 a 032 | [Perfil completo](beta-2-9.md) e [testes locais](../../tests/test_workspace29.py) | Separar ambiente, login, consentimento, tarefa real e correlação de IDs. Revalidar o Gateway. |
| CA-033 a 037 | [Remoção](beta-2-4.md), [volume HR](beta-2-5.md) e [perfis](beta-2-6.md) | Exercitar manutenção, cópias e reversão preservando ferramentas compartilhadas. |
| CA-038 a 042 | [Históricos SQLite](dados-2-9.md) | Comparar inventário e histórico. Verificar retenção, falhas, restauração e concorrência. |
| CA-043 a 046 | [Testes de interface](../../desktop/tests/ui.spec.ts) | Comparar efeitos dos modos, acessibilidade e exclusão de operações simultâneas. |
| CA-047 a 049 | [Plano de qualidade](testes.md) | Conferir consentimento, arquivos protegidos e medições de desempenho nos dois alvos. |

### Regressões adicionais para a próxima rodada

| Alteração | Ação e resultado que devem ser registrados |
|---|---|
| [Atalhos](beta-2-3.md) | Criar o atalho em sessão real, iniciar pelo desktop e conferir o destino após remover a versão. |
| HR e versão do volume | Remover e reinstalar Estudos na mesma VM. Conferir conexão e sete tabelas sem substituir dados existentes. |
| Perfis compartilhados | Remover um dos perfis e verificar que o item ainda necessário permanece. |
| APT | Recusar a autorização, verificar o resultado e repetir com consentimento. Contar solicitações por operação. |
| Conta e serviços | Adiar login, fechar e reabrir a janela. Distinguir conta pendente, Gateway, skill e API. Não inferir tarefa concluída a partir dos quinze itens. |

## Evidências da revisão

- Em cópia temporária, os 15 testes de [test_database.py](../../tests/test_database.py) passaram. Aplicadas as três migrações em memória, integrity_check retornou ok e foreign_key_check não encontrou violações na base vazia. Ver [contagens e dicionário](dados-2-9.md).
- Ensaio isolado das funções db e history do adaptador com diretório temporário e rota git. Base ausente retornou lista vazia. Após 53 operações sintéticas, vieram 50, da mais recente para a mais antiga. A integridade foi conferida. O ensaio não exercitou a janela.
- O primeiro ensaio de [test_workspace29.py](../../tests/test_workspace29.py) encontrou profiles.json ausente. Sem Cargo, foram reconstruídos apenas os campos usados pelo teste a partir de [builtin](../../src/catalog/builtin.json), [planning](../../src/catalog/planning.json) e [presets](../../src/catalog/presets.json). Os quatro testes passaram com essa entrada auxiliar. A exportação real pelo Rust continua sem revalidação nesta revisão. Para reproduzir em checkout completo com Rust, rodar `node profiles.mjs` em desktop e, na raiz, `python3 -m unittest discover -s tests -p 'test_*.py'`.
- Os totais de 119 testes Rust, 135 Python e 76 Playwright são do [registro da entrega](beta-2-9.md). Não foram reexecutados integralmente. Esta revisão não compilou os pacotes, não executou serviços com contas pessoais e não revalidou hashes de binários.
- Próximo controle técnico para homologação futura: mesma versão em Mint 22.3 Cinnamon e Ubuntu 24.04 LTS GNOME, A e B, manual e automático, mais O1 e M. Registrar versão, alvo, procedimento, esperado, observado e evidência sanitizada por critério. Não gerar results.json antes da rodada real.
