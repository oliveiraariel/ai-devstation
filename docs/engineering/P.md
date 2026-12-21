# 2 de 15 · P · Plano de governança

> [Auditoria da Beta 2.9](auditoria-2-9.md) · O quadro original registra o planejamento de 13/12. Consulte o [inventário DOC-01 a DOC-20](auditoria-2-9.md#documentos) para localizar as entregas posteriores e seus limites.

[Estado e histórico](../../STATUS.md) · [Visão aceita](V.md) · [Etapas](../ETAPAS.md) · [Retomada](../CONTINUIDADE.md)

**DOC-03 · Plano para revisão em 13/12/2026** · A etapa 2 tem ID P. O ID 02 corresponde à etapa 3. A autorização recebida abrange apenas P. O registro DOC-20 fica no histórico de STATUS.md.

## P-1 · Inventário documental

Referências fixadas na revisão 6093609 do [catálogo](https://github.com/oliveiraariel/ariel-agent-skills/blob/60936094530c91ebb8af9274a25578c008417d45/documentation-governance/references/artifact-catalog.md) e do [perfil full-system/v1](https://github.com/oliveiraariel/ariel-agent-skills/blob/60936094530c91ebb8af9274a25578c008417d45/documentation-governance/references/full-system-v1.json). A coluna classe conserva a classificação de origem. E é essencial, C é obrigatório quando a condição indicada ocorre e R é recomendado. Os sete condicionais se aplicam ao escopo aceito. Os quatro recomendados foram incluídos pelos motivos indicados. Uma dispensa futura exige decisão registrada.

Caminhos relativos a `docs/engineering/`, salvo indicação da raiz. Um título após o arquivo identifica uma seção incorporada. Caminhos planejados indicam onde produzir a evidência quando a etapa for autorizada. As atas das demais fases referenciam a fonte sem copiar suas regras. A coluna de fase usa os IDs do perfil.

| ID | Classe | Artefato e fonte principal | Responsável | Fase | Situação | Motivo e evidência mínima para revisão |
|---|---|---|---|---|---|---|
| DOC-01 | E | Visão · [V.md](V.md) | Produto | V | Aceito | Relacionar problema, público e medidas aos cenários A e B |
| DOC-02 | R | Escopo · [V.md](V.md) | Produto | V | Aceito | Delimitar os perfis da V1 e as exclusões para conter expansão |
| DOC-03 | E | Plano · [P.md](P.md) | Coordenação | P | Em revisão | Conferir responsáveis, riscos, limites e marcos contra a visão |
| DOC-04 | E | Especificação · `03.md` | Análise | 03 | Planejado | Consolidar RF e RNF do levantamento com critérios mensuráveis e restrições |
| DOC-05 | E | Regras · `02.md` | Análise | 02, 03 | Planejado | Cada regra tem ID, origem, condição, exceção e contraexemplo |
| DOC-06 | C | Casos de uso · `04.md` | Análise | 04 | Planejado | Há fluxos interativos. Cobrir recusa, falha e retomada de A e B |
| DOC-07 | R | Rastreabilidade · `trace.json` | Qualidade | 03, 04, 12 | Planejado | Evitar critérios órfãos entre perfis. Ligar regra, cenário, decisão, código e teste à medida que existirem |
| DOC-08 | R | Glossário · `02.md` | Análise | 02, 05 | Planejado | Evitar confusão entre instalação, configuração e prontidão com exemplos |
| DOC-09 | C | Domínio · `05.md` | Análise | 05, 06 | Planejado | A retomada tem estados. Conferir transições e invariantes contra os casos de uso |
| DOC-10 | C | Dados · `06.md`, `07.md`, `08.md` | Engenharia | 06, 07, 08 | Planejado | Histórico persistente exige MER, DER e modelo físico coerentes, com migração e recuperação verificáveis |
| DOC-11 | E | Arquitetura · `09.md` | Engenharia | 09 | Planejado | Explicar componentes, fluxos, privilégios, implantação e alternativas |
| DOC-12 | R | Decisões · `09.md` | Engenharia | 09 | Planejado | Escolhas de privilégio e distribuição têm impacto durável. Numerar decisões, alternativas e consequências |
| DOC-13 | C | Integrações · `09.md` | Engenharia | 09, 10 | Planejado | Serviços externos exigem contratos de versão, autenticação, erro e compatibilidade testados |
| DOC-14 | E | Segurança e privacidade · `seguranca.md` | Engenharia | 03, 09, 10 | Planejado | Relacionar dados, ameaças, permissões, segredos e recuperação aos controles e testes |
| DOC-15 | C | Experiência · `09.md` | Experiência | 09, 11 | Planejado | Há GUI e terminal. Demonstrar estados, teclado, idiomas e mensagens de falha |
| DOC-16 | E | Estratégia de testes · `testes.md` | Qualidade | 03, 08, 10, 11, 12 | Planejado | Associar critérios a ambientes, dados, casos negativos e resultados esperados |
| DOC-17 | E | Resultados · `results.json` | Qualidade | 10, 11, 12, 13 | Planejado | Registrar execução real por critério, revisão, data, ambiente, resultado e lacunas |
| DOC-18 | C | Instalação · `13.md` | Operação | 13 | Planejado | Pacote instalável exige pré-requisitos, configuração, instalação e reversão demonstradas |
| DOC-19 | C | Suporte · `14.md` | Operação | 14 | Planejado | Serviços e histórico exigem diagnóstico, restauração exercitada e manutenção |
| DOC-20 | E | Histórico · [STATUS.md](../../STATUS.md) na raiz | Coordenação | P, 13, 14 | Em revisão | Identificar versão, mudança, aprovação, impacto, evidência e risco restante a cada entrega |

## P-2 · Quem decide e onde vale a decisão

**Q-P-1** · Produto é o responsável humano pelo projeto. Aprova escopo, mudanças de prioridade, exceções, aceite e início de cada etapa ou lote. Decide separadamente sobre despesas e publicação de versões. O operador da máquina autoriza efeitos locais e autentica contas. A autorização para documentar uma instalação não autoriza executá-la.

Coordenação é quem conduz a sessão e responde pelo plano, distribuição das tarefas e consolidação no GitHub. Análise, Engenharia, Experiência, Qualidade e Operação são funções atribuídas ao executor da etapa, não pessoas ou agentes já alocados. Registrar na ata quem executou e quem revisou. Se o mesmo executor acumular funções, declarar a limitação. Uma revisão própria não equivale a aceite humano.

**Q-P-2 · Prioridades e orçamento de execução**

1. Proteger dados e impedir ações sem autorização. Uma ameaça de perda bloqueia a ação afetada.
2. Preservar a instalação avulsa e validar a base independente antes do perfil completo. Depois cobrir o uso recorrente conforme DOC-02.
3. Trabalhar em uma etapa ou lote autorizado por vez. Sem prazo, cota de tokens ou teto de horas acordados. Os pesos não estimam duração. Orçamento adicional autorizado para serviços pagos, infraestrutura ou consumo externo de IA nesta etapa é zero.
4. Antes de esgotar a sessão, salvar trabalho parcial em branch e PR de rascunho com a última verificação, lacunas e próxima ação. Se a cota acabar antes do envio, comparar arquivos e remoto ao retomar. Sem acesso remoto confirmado, declarar a pendência. Não repetir operações de instalação por inferência.

### Riscos e respostas

| Risco e sinal | Impacto | Responsável e resposta | Evidência para liberar |
|---|---|---|---|
| Limpeza inclui projeto, Python do sistema ou runtime de serviço | Crítico | Engenharia bloqueia o plano e revisa dependências | Inventário comparado e recuperação demonstrada em alvo descartável |
| Fonte sem integridade comprovada ou privilégio excessivo | Crítico | Engenharia impede execução e revê origem e permissões | Fonte validada e teste de recusa sem alterações |
| Token ou dado pessoal em relatório | Crítico | Coordenação suspende publicação e aciona o responsável se houver exposição | Revisão de conteúdo sanitizado e tratamento do incidente |
| Gateway responde de forma incompleta ou painel mostra tarefa antiga | Alto | Qualidade mantém o perfil pendente e cruza identificador e estado | Consulta funcional e tarefa correlacionada na mesma execução |
| Rede, acesso privado ou conta indisponível | Alto | Operação isola a dependência e preserva o modo avulso | Teste de bloqueio localizado e retomada sem duplicação |
| Cota interrompe trabalho ou há divergência entre Git e painel | Alto | Coordenação pausa avanço e reconcilia a revisão | Branch, diferenças, evidências e pendências conferidas |
| Pedido amplia distribuições ou catálogo | Médio | Produto avalia custo e adia ou aprova alteração | Decisão versionada com impacto sobre testes e prazos |

## P-3 · Marcos, dependências e controle de mudanças

Cada linha reúne etapas consecutivas do [roteiro](../ETAPAS.md). Cada etapa depende do aceite da anterior e de autorização própria. Os critérios individuais do roteiro continuam válidos.

| Ordem · IDs | Entrada | Saída para revisão |
|---|---|---|
| 1–2 · V, P | Guia do produto e decisões iniciais | Visão aceita e plano com fontes, responsáveis e limites conferidos |
| 3–5 · 02, 03, 04 | Visão e plano aceitos | Regras, requisitos e fluxos rastreáveis para A e B, inclusive falhas |
| 6–9 · 05, 06, 07, 08 | Cenários e vocabulário | Estados e dados coerentes até o modelo físico com recuperação testada |
| 10 · 09 | Contratos funcionais e modelos | Decisões, integrações, UX e fronteiras de privilégio revisadas |
| 11–12 · 10, 11 | Arquitetura aceita | Nove lotes do núcleo e seis da interface, cada um com autorização e teste específico |
| 13 · 12 | Versão integrada identificada | Oito combinações de V, casos negativos e interrupções com resultados reais e lacunas explícitas |
| 14–15 · 13, 14 | Homologação da versão | Pacote identificado por hash, instalação, reversão e suporte demonstrados. Publicação sob autorização separada |

**Q-P-3 · Versão válida e política de mudança**

1. Ler [STATUS.md](../../STATUS.md) na main, localizar o último aceite e abrir a revisão indicada. Conferir branches e PRs. Arquivo mais recente pode ser proposta. A referência de V é [3cab824](https://github.com/oliveiraariel/ai-devstation/commit/3cab82442705f848efc09e6a2785b13aaa9509bc). O plano P ainda depende de aceite.
2. Para mudar uma decisão, registrar motivo, referência anterior, IDs afetados, impacto em dependências, compatibilidade, migração, custo e testes. Correções editoriais sem efeito de sentido cabem à Coordenação. Mudanças de escopo, regra ou risco voltam a Produto antes de alterar a referência aceita.
3. Em caso de conflito entre fontes aprovadas, marcar `AUTHORITY_CONFLICT`, pausar apenas o trecho afetado e levar a decisão ao responsável. Código, testes e painel descrevem comportamento observado. Uma divergência não altera a regra aprovada automaticamente.
4. Trabalhar em branch identificável. Atualizar ata, histórico, vínculos e resumo em inglês na mesma revisão. Conferir diferenças, documentação, dados sensíveis e testes aplicáveis. Registrar falhas e omissões. Integrar a documentação via PR e conferir a revisão remota. A integração não substitui aceite.
5. Após aceite, registrar data, autoridade, revisão e escopo em DOC-20. Conservar a decisão anterior como substituída com referência à nova. Reabrir artefatos dependentes afetados e refazer verificações antes de reutilizar resultados. Se houver manifesto Adaptive ativo, reconciliar pelo operador antes de avançar.

**Exemplo** · Se for solicitado suporte a Fedora na V1, localizar DOC-02 aceito, estimar impacto nos adaptadores, instalação e matriz de testes e registrar a proposta. Até decisão de Produto, a referência continua Mint/Cinnamon e Ubuntu/GNOME.

## P-4 · Revisão da entrega

Coordenação e conferência documental realizadas pelo mesmo assistente. Conferir inventário contra catálogo e perfil, vínculos internos e coerência de STATUS.md. Evidências na PR desta etapa. Não há manifesto Adaptive no repositório nem acesso confirmado ao runtime local nesta sessão. Nenhuma pontuação operacional atribuída.

O responsável revisa fontes, alçadas, orçamento e critérios. O aceite de P aprova o plano de trabalho. A etapa 3, a execução de instalações e a publicação do aplicativo dependem de decisões separadas.
