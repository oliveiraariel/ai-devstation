# Continuidade entre sessões

[Estado documental da Beta 2.9](engineering/auditoria-2-9.md) · O roteiro e as decisões iniciais permanecem como referência. Há 12 fases aceitas. Os guias de entrega e operação são provisórios. A homologação continua aberta.

[Estado](../STATUS.md) · [Roteiro](ETAPAS.md) · [Produto](PRODUTO.md)

## Mensagem pronta para abrir outro chat

> Estou retomando o AI DevStation em https://github.com/oliveiraariel/ai-devstation. Leia AGENTS.md, CHANGELOG.md, README.md, STATUS.md, docs/PRODUTO.md, docs/ETAPAS.md e docs/CONTINUIDADE.md na main atual. Confira também branches e PRs abertas, a última entrega e eventuais alterações locais. Se existir um manifesto de engenharia, confira a fase, as decisões e as evidências com o Adaptive. Resuma o que foi realmente concluído, as pendências, a próxima ação segura e a etapa que depende da minha autorização. Não inicie uma nova etapa sem meu pedido explícito. Havendo divergência, mostre-a antes de escrever. Responda em português brasileiro.

## Regras para cada sessão

1. Localizar a revisão de referência, a etapa e o último registro persistido. Se houver PR aberta, identificar o que existe só nela. Se o acesso falhar, informar a lacuna.
2. Confirmar o recorte autorizado pelo responsável na conversa. Ler e responder perguntas não autoriza iniciar desenvolvimento. Uma autorização genérica para construir o produto não elimina as pausas entre etapas.
3. Quando o responsável autorizar uma etapa, trabalhar apenas nela. Para lotes grandes, propor pontos de parada menores com uma saída verificável cada. Usar branch identificável por etapa e preservar alterações alheias.
4. Registrar decisões e fontes no repositório. Separar sugestões de decisões aceitas. Em ambiente Adaptive, respeitar o perfil vigente e usar o operador para aprovações. Sem manifesto ou acesso ao runtime, registrar essa limitação. Nunca fabricar um aceite ou resultado.
5. Em cada ponto verificável, atualizar STATUS.md, o registro da etapa e os links relevantes no mesmo conjunto de alterações. Fazer commit, enviar a branch e confirmar a revisão no remoto. Para trabalho parcial usar PR em rascunho. Se o envio falhar, indicar o que continua apenas local.
6. Verificar alterações, testes, pendências e efeitos na documentação em inglês. Informar o link da PR ou revisão, o que foi validado e o que ficou sem teste. Ao encerrar, parar. A aprovação da entrega não inicia automaticamente a próxima.
7. Após aceite explícito, registrar a decisão e reconciliar o estado no GitHub e no Adaptive, se ativo. Antes de uma nova execução, conferir se a revisão mudou.

## Versionamento obrigatório das entregas

Para qualquer alteração autorizada do software, siga [AGENTS.md](../AGENTS.md). A próxima entrega deve receber uma versão nova, ter seu próprio registro no [CHANGELOG.md](../CHANGELOG.md), partir do commit da última versão e ser persistida no GitHub. Não usar a Biblioteca ou arquivos ZIP como substituto do repositório. Antes de entregar, verificar a referência remota e identificar separadamente o estado dos fontes, da compilação e da homologação.

## Em caso de interrupção

Não esperar o fim do chat para salvar todo o trabalho. Antes de um teste demorado ou de uma pausa previsível, registrar o último ponto estável. Uma interrupção abrupta pode deixar alterações sem envio. Ao retomar, verificar o histórico e a existência de versões parciais antes de refazer trabalho. Se a última alteração for incerta, repetir apenas verificações seguras. Nunca repetir uma remoção ou instalação sem conferir o estado atual.

## Modelo de registro de pausa ou entrega

| Campo | Preencher |
|---|---|
| Referência | Data, ID, branch, PR ou último commit verificável |
| Estado | Em andamento, pausada, em revisão, aprovada ou reaberta |
| Autorização e limite | Quem decidiu, o que está incluído e o que deve aguardar |
| Trabalho preservado | Arquivos, decisões e critérios afetados |
| Verificação | Teste executado, ambiente, resultado e localização da evidência |
| Pendências | Falha, hipótese, trabalho ainda local e responsável |
| Retomada | Primeira ação concreta e condição para executá-la |
| Próxima etapa | ID e situação da autorização |

## Repositório público

Não incluir histórico privado da conversa, dados pessoais, credenciais, tokens, logs sensíveis ou conteúdo de repositórios privados. Sanitizar evidências antes de publicar. Manter os controles do Adaptive separados dos dados de instalação que o próprio AI DevStation virá a gerenciar.
