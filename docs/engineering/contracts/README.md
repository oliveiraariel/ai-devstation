# DOC-13 · Contratos locais v1

[Arquitetura](../09.md) · [Esquema JSON](messages.schema.json) · [Exemplos e validação](validate.py)

**Proposta para os lotes 10.1 a 11.6.** Engenharia mantém o vocabulário. O esquema define o núcleo de mensagens que atravessam fronteiras de processo. Funções de domínio internas usam valores tipados. O contrato D-Bus é um mapeamento da operação permitida e não expõe um despachante genérico para a interface. Os nomes abaixo pertencem ao AI DevStation e não presumem endpoints de terceiros.

## Operações, projeções e propriedade

Todo envelope inclui version, kind, request e payload. IDs são opacos e sem segredos. A versão 1 rejeita campos desconhecidos e chaves repetidas na decodificação. Validar JSON Schema após decodificar e antes de qualquer efeito. O esquema valida forma. O núcleo verifica autoridade, correspondência com dados persistidos, estado e validade. O canal deve ser verificado separadamente.

| Mensagem | Produtor → consumidor | Resposta e condição |
|---|---|---|
| preview | GUI ou CLI → planejador | Um perfil ou uma seleção não vazia, com inventário e modo. Retorna prévia tipada ou erro. A prévia nunca concede permissão |
| apply | GUI ou CLI → executor | Referências à revisão e à decisão. Conferir origem, alvo, validade e consentimentos. Retorna status ou erro. Repetição da mesma solicitação recupera o vínculo existente |
| cancel | GUI ou CLI → executor | Sinalizar parada no ponto seguro. Repetição encaminha o estado atual, sem abrir outra tentativa |
| refresh | GUI ou CLI → projeção local | Obter estado completo por execução. Operação de leitura, sem retomada automática |
| status | Executor → GUI ou CLI | Projeção completa persistida, com estado de execução e uma entrada por obrigação obrigatória. Plano vazio significa sem avaliação |
| system | Núcleo → adaptador de sistema | Única família administrativa prevista nesta revisão para pacotes. O serviço revalida a ação e devolve recibo ou erro. A webview não pode enviar esta mensagem diretamente |
| error | Adaptador ou núcleo → solicitante | Código estável, referência de execução e passo quando aplicáveis. Texto localizado pelo cliente sem repasse da saída bruta |

**Respostas internas tipadas.** A prévia contém revisão, alvo, inventário, perfil opcional, passos ordenados e verificações. Cada passo informa ID, item, origem, versão quando aplicável, dependências, efeito, privilégio e alcance da remoção. O recibo de sistema informa tentativa, resumo criptográfico, resultado (concluído, recusado ou incerto) e instante. Resultado concluído ainda exige verificação funcional. Os formatos serializados dessas respostas e a definição D-Bus precisam de testes de contrato bidirecionais nos lotes 10.4 e 10.5 antes de liberar efeitos.

**Identidade e repetição.** Para apply, usar o identificador de solicitação como referência única da execução local. O mesmo identificador com revisão diferente é conflito. Uma nova solicitação sobre revisão já aplicada exige reavaliar o inventário. Para system, identificar o pedido por cliente autenticado, execução e tentativa. Recibo já existente com o mesmo resumo retorna o resultado conhecido. Divergência bloqueia. Incerteza exige inspeção, sem novo envio automático.

**Resumo do plano.** O digest representa SHA-256 de uma representação determinística do plano efetivo. Incluir alvo, ação, versão, origem, dependências, efeitos, revisão e permissões. O serviço reconstrói a proposta a partir da política instalada e de fontes verificadas, compara seu resumo com o confirmado e recusa qualquer diferença. Definir serialização canônica e vetores de teste compartilhados antes de habilitar o adaptador. O digest não concede autorização.

## Sincronização com a interface

Uma leitura inicial associa o consumidor a uma execução e a um stream de projeção. Em cada stream, sequence é crescente e começa em 1. O consumidor ignora duplicatas, rejeita IDs estranhos e pede refresh ao detectar lacuna. Só uma leitura solicitada pelo cliente pode substituir o stream depois de reconexão. O contador é transitório. Após reinício, reconstruir a projeção do banco e emitir nova identidade de stream. Nenhuma alteração se baseia apenas em evento recebido.

A lista checks contém exatamente os códigos obrigatórios da revisão. Conferir o conjunto antes de computar a fração. Ausência de chave esperada, versão desconhecida ou valor inválido torna a projeção incompleta. Manter a última leitura com aviso e solicitar atualização. Nunca promover um resultado antigo a pronto. O campo task é mapeado localmente para a referência externa verificada, sem expor credencial ou confundir usuário, execução e tarefa.

## Interfaces externas e testes de integração futuros

| Adaptador | Entrada e retorno normalizado | Falha que deve ser testada |
|---|---|---|
| Linux | Leitura de distribuição, arquitetura, desktop, serviços e caminhos → inventário com alcance e incerteza | Acesso negado gera desconhecido. Alvo não elegível permanece consultável |
| APT | ID autorizado → origem, candidata compatível, dependências, impacto e resultado | Bloqueio do gerenciador, origem alterada ou remoção nova interrompem o plano |
| Catálogo | Manifesto com versão de formato, revisão, validade, hash, identificador de chave e assinatura → conjunto validado | Rejeitar assinatura inexistente, revisão regressiva, duplicidade e chave desconhecida. A reversão local só recupera cópia previamente confiável para consulta até revalidação |
| Git e GitHub | Repositório descartável local → referência de commit. Acesso remoto opcional → autorização confirmada ou pendente | Ausência de conta mantém commit local válido, sem push. Fluxo oficial sempre externo à coleta de dados |
| Gateway | Versão e capacidades detectadas → saúde funcional local, versão efetiva e estado de conexão | Processo ativo sem resposta não libera tarefas |
| Adaptive e Control Room | Contexto autorizado → IDs de orquestração, unidade e tarefa, estado final e resultado | ID antigo ou divergente, indisponibilidade e resposta incerta mantêm pendência. Nunca reenviar consumo de cota por perda de resposta |

**Compatibilidade.** Versão desconhecida impede mutações. Evoluir produtor, consumidor, exemplos válidos e inválidos na mesma revisão. Sinalizar INVALID ou VERSION para formatos incompatíveis, UNSUPPORTED para capacidade ausente, BUSY para disputa, DRIFT para mudança de plano, DENIED para recusa, OFFLINE para rede, UNKNOWN_EFFECT para efeito incerto, MISMATCH para correlação inválida e STORAGE para falha de persistência. As interfaces de fornecedores serão confirmadas contra versões reais no lote de integração. Não supor suporte antes desse teste.

## Reprodução da conferência documental

Na raiz do projeto, com Python 3 e jsonschema 4.26.0 disponíveis no ambiente de desenvolvimento, executar `python3 docs/engineering/contracts/validate.py`. O teste confere o esquema Draft 2020-12, dez exemplos válidos, dezenove inválidos e os seis estados de Execucao presentes na migração 001. Não testa processos, assinaturas digitais, consentimentos reais ou o barramento.

## Resposta de prévia local · lote 10.4

A CLI chama a biblioteca em processo. A saída de preview --json é a [resposta tipada](../../../src/planner.rs) com revision e plan. A CLI não recebe envelopes externos nem arquivos de plano para execução. O cliente local escolhe profile ou items. O campo items da resposta conserva as raízes expandidas do perfil quando aplicável.

Para v1, calcular revision como SHA-256 em hexadecimal minúsculo do JSON UTF-8 compacto de plan, sem quebra final. Usar a ordem dos campos declarados nas estruturas Rust, incluindo campos opcionais nulos. Sem chaves dinâmicas, números fracionários, ordenação alfabética de objetos ou escape de caracteres não ASCII. Ordenar raízes por ID. Preservar a ordem de visita das dependências declaradas e a ordem dos impactos nativos. O [leitor independente](preview.py) confere a ordem e o resumo em cinco exemplos da CLI. Os [testes Rust](../../../tests/planner.rs) reconstroem a resposta e confrontam adulterações com a prévia de referência.

O resumo de cada oferta inclui origem APT, prioridade, arquitetura, versões, metadados, tamanho e hash declarado. A saída expõe a política de origem e o resumo sem publicar URLs locais. O campo inventory representa apenas a plataforma e as observações relevantes à seleção. Não identifica uma máquina nem substitui uma reserva. Uma mensagem com revisão ou conteúdo divergente exige novo planejamento. A verificação de identidade do alvo e recibos administrativos permanece pendente para a fronteira de execução.

## Contrato do executor · lote 10.5

A [interface Package1](Package1.xml) define Install com sete strings de entrada e retorno de tentativa, resumo, resultado e instante Unix em segundos. O [teste de mensagens](bus.py) usa o codec GIO para serializar e decodificar a chamada e a resposta em memória. O teste Rust produz o pedido, confere o recibo de recusa e rejeita operação de remoção ou campo de comando. Não houve autorização via Polkit. O teste não registra serviço no barramento.

A operação admitida nesta entrega é apt.install. O resumo SHA-256 usa a mesma convenção de JSON compacto da prévia sobre a sequência ordenada de domínio ai-devstation/system/v1, execução, revisão, tentativa, operação e passo completo. O resultado pode ser completed, denied, failed ou uncertain. Reservar failed para falha conhecida que permita continuar com segurança. Quando o efeito for duvidoso, retornar uncertain. Um recibo conhecido não substitui o teste funcional.

A partir deste lote, o fingerprint da oferta normaliza installed para nulo e freshness para Unknown antes do hash. A versão instalada e o efeito continuam vinculados à revisão do plano. Isso permite reconhecer o mesmo arquivo depois da instalação e detectar troca de origem. Recalcular prévias antigas.

O [adaptador](../../../src/executor/mod.rs) é uma dependência confiável do núcleo. A interface externa não pode injetar esse adaptador. Na implementação de sistema ainda pendente, reconstruir a operação a partir de política local, autenticar o remetente, vincular alvo e cliente, validar novamente origem e bytes do pacote e obter autorização específica. Nunca elevar a CLI.

## Revisão de manutenção · lote 10.6

A [interface Package1](Package1.xml) acrescenta Upgrade e Reinstall, associados a apt.upgrade e apt.reinstall. O [teste binário](bus.py) confere os três métodos e recibos de recusa em memória. apt.remove segue fora do executor. A reinstalação substitui o pacote no lugar, sem desinstalação prévia. O adaptador APT precisa ensaiar a operação exata antes de autorizar e novamente antes de aplicar. Qualquer mudança adicional impede o passo.

A resposta local de maintenance contém preview e maintenance. A revisão de manutenção usa SHA-256 sobre o JSON compacto da sequência maintenance/v1, revisão da prévia, modalidade e linhas em ordem. Cada linha associa ID, ação, gestão, compatibilidade, estado dos vínculos e cópia opcional. A decisão sobre a prévia simples não vale para manutenção. O pedido administrativo usa a revisão de manutenção. A decisão de remover preferências é independente por item e exige nova conferência da cópia e das condições do alvo. O arquivo de preferências e seus dados não atravessam o barramento.

A [implementação](../../../src/executor/maintenance/mod.rs) exige um adaptador confiável para provar gestão e ausência de consumidores. Por padrão o adaptador não autoriza manutenção. Não usar IDs ou afirmações recebidas da interface como comprovação. Um resultado histórico não comprova o estado atual. A restauração recebe decisão própria vinculada ao resumo da cópia.

## Ajustes de ambiente · lote 10.7

A [CLI de ajustes](../../../src/cli/adjust.rs) chama o [núcleo](../../../src/adjustments/mod.rs) no próprio processo sem autoridade administrativa. As únicas combinações são add ou undo com um perfil do catálogo e local-bin ou nvm-dir. O núcleo rejeita mudanças fora dos alvos de teste. A configuração tem escopo de usuário. A seleção do perfil indica relevância e não isola processos.

A resposta JSON contém version, changed e review. O objeto review apresenta perfil, ajuste, decisão, revisão, arquivo relativo a environment.d, variável, tamanho e modelo fixo, escopo, indicador de nova sessão e presença no processo que fez a consulta. Nenhum valor privado de variável é exportado. A decisão representa a prévia avaliada antes da operação. changed confirma uma alteração verificada em disco. Um código de saída 0 pode significar somente consulta ou preservação.

O resumo SHA-256 cobre o domínio adjust/v1, alvo e diretórios, identidade do usuário, perfil, ajuste, sentido, decisão, identidade do arquivo gerenciado quando existe, valor em processo, referência do gerador e modelo. A confirmação usa a revisão inteira. Dados alterados invalidam a confirmação. A retirada precisa de outra prévia. O escopo da verificação é a saída do gerador para o valor analisado. A confirmação não prova o ambiente de um processo que já estava em execução.

## Integrações opcionais · lote 10.9

A [CLI](../../../src/cli/integrations.rs) aceita `integrations --profile essential|openclaw|adaptive [--github DONO/REPO] [--json]`. O código 0 confirma que o diagnóstico terminou. Consulte cada verificação. O código 2 sinaliza argumentos inválidos. A resposta de versão 1 contém profile, base_local e checks. Cada verificação tem item, state e guidance. Apenas Git e Python compõem base_local. O perfil essential rejeita consultas remotas. O diagnóstico é separado da seleção avulsa.

| Operação | Origem e escopo | Resultado insuficiente |
|---|---|---|
| Git e Python | Git local descartável, sem push. Python do sistema cria venv sem pip e executa o interpretador isolado | Ausência ou falha mantém base_local falsa |
| GitHub | Só com a opção explícita. gh api em github.com consulta permissões de leitura do repositório indicado. Login externo com gh auth login | Acesso adiado, erro de rede ou conta sem permissão preservam a base local. Verificar novamente após login |
| Gateway | systemctl do usuário e GET em 127.0.0.1 na porta 18789, rota /readyz. Exige HTTP 200 e ready verdadeiro | Processo sem resposta fica separado da saúde. A consulta HTTP não prova versões efetivas. A CLI mantém a revisão de versões pendente |
| Control Room | GET na porta local 8787 em /api/health com ok verdadeiro. A ponte usa /api/snapshot para correlacionar tarefa | Saúde do painel não valida o trabalho. Sessão ambígua, aberta, parcial ou divergente impede aprovação |

O [contrato Bridge](../../../src/executor/demo.rs) depende de implementação confiável. capabilities deve verificar saúde e versões efetivas contra o plano aprovado, ambiente isolado, protocolo, skills e conta. holder_authorized deve validar o titular e a decisão específica de uso de cota. O resumo da prévia não substitui autenticação. A aprovação cobre execução, estação, revisão, provedor, versões e skills. Usar identificadores opacos únicos. submit_once deve garantir idempotência no provedor pela referência recebida. lookup só consulta essa referência. Nunca iniciar uma demonstração a partir de uma leitura.

O marcador privado `demo-<resumo>` armazena somente o resumo da operação e é sincronizado antes da chamada. A proteção local vale para o mesmo diário intacto. Backups SQLite não incluem esses marcadores. Se o diretório for perdido, exigir reconciliação externa antes de reutilizar o identificador. O contrato não concede permissão de produção. A CLI não expõe envio, login ou consumo de IA.
