# Plano de entregas controladas

[Estado documental da Beta 2.9](engineering/auditoria-2-9.md) · O roteiro e as decisões iniciais permanecem como referência. Há 12 fases aceitas. Os guias de entrega e operação são provisórios. A homologação continua aberta.

[Estado atual](../STATUS.md) · [Como retomar](CONTINUIDADE.md) · [Guia de produto](PRODUTO.md)

A preparação documental F0 apenas registra a intenção e as regras de continuidade. Não concede pontos de engenharia. O roteiro abaixo organiza o trabalho futuro. A única fonte de andamento manual é STATUS.md. As 15 fases seguem o [perfil full-system/v1 de referência](https://github.com/oliveiraariel/ariel-agent-skills/blob/60936094530c91ebb8af9274a25578c008417d45/documentation-governance/references/full-system-v1.json). Os pesos são estimativas iniciais, sem equivalência garantida em horas.

## Ordem e condições de encerramento

| Ordem | ID | Peso | Entrega | Evidência que deve ser submetida à revisão |
|---:|---|---:|---|---|
| 1 | V | 2 | Visão e limites | Público, problema, cenário de sucesso mensurável e exclusão explícita da primeira versão |
| 2 | P | 2 | Plano de governança | Classificar DOC-01 a DOC-20, atribuir responsáveis, fontes, riscos e critérios de aceite |
| 3 | 02 | 5 | Levantamento | Regras, RF e RNF priorizados com exemplos, contraexemplos, fontes e dúvidas |
| 4 | 03 | 3 | Especificação | Matriz trace.json relacionando regra, requisito, cenário, critério e resultado esperado |
| 5 | 04 | 3 | Casos de uso | Percursos de sucesso, recusa de permissão, falha, cancelamento e retomada |
| 6 | 05 | 3 | Domínio | Glossário, estados, invariantes e distinção entre instalado, configurado e verificado |
| 7 | 06 | 3 | MER conceitual | Entidades, vínculos, cardinalidades e ciclos de vida conferidos com cenários reais |
| 8 | 07 | 3 | DER lógico | Chaves, integridade, normalização e responsabilidades da aplicação |
| 9 | 08 | 2 | Modelo físico | DDL revisado, plano de migração, recuperação e teste isolado |
| 10 | 09 | 4 | Arquitetura | Decisões justificadas, contratos, fronteiras de privilégio e estratégia de distribuição |
| 11 | 10 | 22 | Núcleo e serviços | Evidências das nove entregas abaixo, testes de contrato e isolamento |
| 12 | 11 | 18 | Interface e integração | Evidências das seis entregas abaixo e conferência de acessibilidade |
| 13 | 12 | 20 | Homologação | Registro results.json por critério, versão comum, ambientes reais, falhas e omissões |
| 14 | 13 | 6 | Entrega | Pacote exato, hash, relatório, instalação e reversão testadas. Publicação exige autorização própria |
| 15 | 14 | 4 | Operação | Manual de suporte, recuperação exercitada, manutenção, atualizações e próximo ciclo |

Para cada fase autorizada, conservar a ata em `docs/engineering/ID.md` com decisões, pendências e referências às evidências. Os arquivos trace.json e results.json pertencem a essa mesma pasta. A fase 13 usa `releases/delivery-manifest.json`. Não criar resultados fictícios para preencher o roteiro.

## Fase 10 em lotes independentes

| Lote | Entrega | Teste indispensável |
|---|---|---|
| 10.1 | Inventário Linux e detecção | Distinguir ausência, versão antiga e estado desconhecido sem modificar o host |
| 10.2 | Adaptadores de pacotes | Confirmar fonte, versão e incompatibilidade em ambientes isolados, começando por APT |
| 10.3 | Catálogo e perfis | Validar dados, rejeitar conteúdo inválido e testar atualização e retorno ao catálogo anterior |
| 10.4 | Planejador e interface de terminal | Comparar seleção avulsa e perfil completo, detectar ciclos e ações inesperadas |
| 10.5 | Executor e verificação | Conferir permissão negada, falhas parciais e teste funcional após instalação |
| 10.6 | Atualização, reinstalação e limpeza | Preservar dados, exigir confirmação de remoções e demonstrar recuperação |
| 10.7 | Ajustes Linux | Detectar aplicabilidade, reaplicar sem duplicação e desfazer em desktop compatível |
| 10.8 | Histórico, backup e retomada | Interromper, reiniciar e recuperar sem repetir uma ação já confirmada |
| 10.9 | Integrações opcionais | Validar fluxo com e sem contas, privacidade e independência do modo avulso |

## Fase 11 em lotes independentes

| Lote | Entrega | Teste indispensável |
|---|---|---|
| 11.1 | Identidade, navegação e componentes | Tema claro e escuro, teclado, contraste e diferentes larguras |
| 11.2 | Visão geral | Conferir indicadores com inventário real, incluindo rede indisponível |
| 11.3 | Catálogo gráfico | Pesquisa, seleção única e múltipla sem incluir ferramentas alheias |
| 11.4 | Roteiro interativo | Alternar manual e automático, mostrar ícones, intervenção e progresso indeterminado |
| 11.5 | Diagnóstico e recuperação | Mostrar falha, correção, restauração e histórico sem segredos |
| 11.6 | Localização e integração final | Percorrer os fluxos em português e inglês, verificando desktop e terminal |

Os lotes subdividem a execução, sem introduzir fases novas no contrato do Adaptive. Para evitar confusão com IDs de atividade do catálogo, usar os IDs com ponto apenas como rótulos de planejamento. Registrar vínculos com atividades e critérios oficiais quando houver manifesto. A autorização de um lote não abrange o próximo.

## Política de testes

Testar desde a primeira entrega. Para texto, conferir vínculos, coerência e pendências. Para software, combinar testes unitários, integração e cenários negativos. Testar operações administrativas e reinstalações apenas em alvos descartáveis autorizados, com possibilidade de restauração. Iniciar por Mint/Cinnamon e Ubuntu/GNOME. Manter evidências distintas para testes simulados, contêineres, máquinas virtuais e hardware. Não declarar suporte com base apenas na existência de um adaptador.
