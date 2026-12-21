# DOC-16 · Plano de verificação · ERS 0.1

> [Auditoria da Beta 2.9](auditoria-2-9.md) · Aplicar o protocolo original à mesma compilação em todos os alvos. A [matriz atual](auditoria-2-9.md#verificação) distingue ensaios históricos, verificações desta auditoria e casos ainda sem execução. O teste do dicionário usa o esquema 2. Conferir também a migração 003 e operations.sqlite separadamente.

[Especificação](03.md) · [Matriz de critérios](trace.json) · [Privacidade](seguranca.md)

**Planejamento.** A matriz contém expectativas. Nenhum teste funcional foi executado nesta etapa.

| Nível | Preparação | Como decidir |
|---|---|---|
| Unidade | Inventários artificiais com estados ausente, desconhecido, incompatível e válido | Comparar plano, ordem, frações e transições com a matriz |
| Contrato | Simular fonte válida, inválida, offline, recusa e resposta antiga | Verificar motivos, bloqueios e ausência de efeitos externos indevidos |
| Integração | Máquinas descartáveis com snapshot, serviços controlados e arquivos sintéticos com hashes conhecidos | Comparar inventários antes e depois, testar cancelamento e retomada. Registrar evidência por critério |
| Homologação | Mesma versão do aplicativo nas duas plataformas de DEC-01 | Executar A e B em modo manual e automático em cada plataforma. Exigir oito resultados identificáveis e cobertura das variações O1 e M |

## Protocolo de medição

1. Registrar imagem, atualizações, versão do aplicativo e catálogo, CPU hospedeira, armazenamento, desktop e modo. Para RNF-10 usar VM com 4 CPUs virtuais, 8 GiB de RAM e SSD, catálogo local fixo de 100 itens sintéticos e rede remota separada. Restaurar a mesma base antes de cada rodada.
2. Fazer 20 aberturas por plataforma. Medir por relógio monotônico desde o lançamento até aceitar entrada e até concluir a classificação local. Ordenar cada série e usar o 19º valor crescente como percentil 95. Limites respectivos de 3 e 10 segundos. Não descartar travamentos. Uma ausência de resposta local reprova a série.
3. Simular fonte sem resposta. Medir desde cada solicitação até a mensagem de indisponibilidade, no máximo 15 segundos em cada tentativa. Confirmar que a navegação local permanece disponível. Distinguir timeout de ausência de pacote.
4. Para RNF-05 e RNF-06, repetir seleção, confirmação, recusa, cancelamento e consulta do resultado nos dois idiomas, dois temas e três configurações de tela. Documentar foco e controles acessíveis.
5. Para RNF-08, comparar com preparação convencional em cópia equivalente, contando comandos, logins e consentimentos separadamente. Repetir com interrupção e recusa. Credenciais ausentes deixam a integração pendente. Simulações não substituem a tarefa real de A.

## Registro futuro

Qualidade deve guardar ID do critério, versão, alvo, data, procedimento, resultado observado e evidência sem segredos. Falha, omissão ou bloqueio ficam no relatório com causa e próximo passo. Uma combinação não executada impede homologação integral. Para critérios que agregam várias execuções, vincular todas ao mesmo critério, sem duplicar sua chave. Gerar o arquivo de resultados de homologação somente com evidência real da versão comum. Publicar o pacote exige decisão separada.
