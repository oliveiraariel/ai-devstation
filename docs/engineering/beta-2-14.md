# DevStation Beta 2.14 em desenvolvimento

## Etapa 1 · Interface geral

27/12/2026 · Trabalho em revisão com base na etapa 8 da Beta 2.13 e nas [pendências da PR #66](beta-2-13-pendencias.md). A numeração dos pacotes e a identificação do instalador continuam as do candidato anterior até a preparação de uma nova entrega. Nenhum instalador foi gerado ou publicado nesta etapa.

### Onde encontrar cada função

| Aba em Visão geral | Conteúdo |
| --- | --- |
| Resumo | Sistema, data da leitura, cinco indicadores, seleção e acesso ao perfil. O laboratório Oracle HR aparece quando aplicável. |
| OpenClaw | Estado do ambiente, GitHub, perfis de execução, provedores, Control Room, backups e sessões, conforme a instalação. |
| Inventário | Versões, origem, filtro por situação, itens ausentes e ações em lote. |
| Diagnóstico | Comparação do Node.js usado pelos serviços e consulta do histórico de execuções locais. A comparação não testa se o serviço está ativo. |

Clique em um indicador no Resumo para abrir o Inventário já filtrado. Use **Limpar filtro** para retornar às instaladas. A troca de aba mantém a seleção. Uma nova leitura ou a troca do filtro limpa a seleção para impedir ações em itens que saíram da lista. O atalho **Ver histórico** dos avisos de conclusão abre Diagnóstico.

Use Tab para chegar à aba ativa, as setas esquerda e direita para mudar de aba e Home ou End para ir à primeira ou última. Alertas de falha, sessão Live e leitura parcial continuam visíveis fora do Resumo.

### Janelas do OpenClaw

GitHub, Perfis de execução, Provedores e modelos, Backup local e Backup em nuvem compartilham o cabeçalho com ×, a área de conteúdo com rolagem e o rodapé com mensagens e fechamento. O botão superior, Esc e **Fechar** respeitam o mesmo bloqueio durante operações protegidas. Durante a autorização do GitHub, use **Cancelar conexão** para interromper a espera.

A divisão interna de Provedores e Backup em nuvem em abas, a reorganização de Ferramentas, as regras de proteção de backup e o roteamento de modelos do Adaptive pertencem a etapas posteriores.

### Verificação

- Compilar a prévia da interface e testar navegação pelo teclado, português e inglês, filtros, seleção, estados de leitura, atalhos de histórico e fechamento das janelas.
- Conferir o Inventário com 40 itens em 1280 × 800 e 1024 × 600, nos seis estilos. Rolar até a última linha mantendo as abas e as ações de lote à vista.
- Conferir em janela baixa o fechamento por × e Esc. Enquanto a operação estiver bloqueada, a janela deve permanecer aberta.
- A simulação em Chromium usa respostas locais para as integrações. A homologação nativa no Linux Mint e no Ubuntu continua pendente.

Resultados em ambiente isolado · 219 testes Python, 128 Rust e 91 de interface aprovados. A prévia HTML e a distribuição web foram compiladas. Os testes de interface incluem verificação automatizada de acessibilidade nas quatro abas em tema claro e escuro. Sem uso de contas pessoais, alteração dos serviços do usuário ou envio de backups reais.

Em 960 × 540, no estilo 3 com navegação superior, o ensaio adicional ainda registrou 40 px de rolagem vertical no Resumo e 3 px no Inventário. Em 1024 × 600 e 1280 × 800, o mesmo cenário coube nos seis estilos. Alertas, níveis de zoom e conteúdo variável podem exigir mais espaço.

## Etapa 2 · Ferramentas

27/12/2026 · Continuação da [etapa 1](https://github.com/oliveiraariel/ai-devstation/pull/67). A versão instalada continua identificada como Beta 2.13 até a preparação de uma nova entrega.

### Encontrar uma ferramenta

As 145 ferramentas mantêm as 33 categorias do catálogo. A navegação lateral reúne essas categorias em sete seções recolhíveis. Em janelas estreitas, use o menu **Categoria**, que oferece os mesmos grupos.

| Seção | Exemplos de categorias |
| --- | --- |
| Ambiente | Base, IDE e Desktop |
| IA e automação | OpenClaw |
| Linguagens e SDKs | Python, PHP e JVM |
| Bancos de dados | SQL, NoSQL e Oracle |
| API e DevOps | API e DevOps |
| Front-end | React e outras categorias de interface |
| Back-end | PHP e outras categorias de servidor |

O campo **Filtrar ferramentas** procura todas as palavras informadas no nome, identificador, categoria e descrição. A ordem, as maiúsculas e os acentos são opcionais. Por exemplo, busque **PHP Laravel**. Os filtros rápidos mostram quantas ferramentas atendem à busca e à categoria atuais. Cada categoria também mostra quantos itens atendem à busca e ao filtro rápido.

- **Todas** remove a restrição do filtro rápido. **Limpar filtros** também limpa a busca e a categoria.
- **Favoritas** mostra as ferramentas marcadas com estrela. A estrela fica salva neste computador e é independente da seleção para instalação.
- **Instaladas**, **Não instaladas** e **Atualizações** usam a leitura do Inventário. Falta de informação sobre uma ferramenta não comprova ausência.
- **Selecionadas** inclui as dependências. Para conferir o conjunto inteiro, limpe a busca e escolha **Todas as categorias**.

### Reutilizar uma seleção

1. Entre em **Ferramentas → Seleção avulsa** para montar um conjunto separado do perfil atual.
2. Marque ferramentas em quantas categorias quiser. O rodapé conta a seleção inteira, inclusive itens ocultos por filtros, e separa as escolhas diretas das dependências.
3. Clique em **Salvar como perfil**, confira o conjunto, informe nome e descrição e salve. Desmarque **Só selecionadas** para incluir outras ferramentas. Os perfis mantêm as escolhas diretas e recalculam dependências. Uma exclusão temporária de dependência pode ser desfeita no novo perfil.
4. O conjunto fica disponível em **Perfil** depois de reabrir o aplicativo. Salvar um perfil não inicia instalação. Use **Revisar seleção** para conferir o plano antes de executar.

**Limpar seleção** remove as escolhas do modo atual, inclusive as ocultas. As estrelas permanecem. No modo **Ajustar perfil**, **Salvar como perfil** cria um novo conjunto com outro nome e preserva o perfil de origem.

### Verificação da etapa 2

A prévia em Chromium cobre preferências inválidas, persistência de favoritos e perfis após recarga, busca combinada, dependências, filtros com inventário simulado e rolagem até a última ferramenta nos seis estilos em 1280 × 800 e 1024 × 600. A validação nativa no Linux Mint e no Ubuntu continua pendente.

### Resultado da retomada

28/12/2026 · Prévia compilada e 442 testes aprovados em ambiente isolado (219 Python, 128 Rust e 95 de interface). A suíte completa foi repetida a partir do commit bcdab9a. Sem novo instalador. A próxima etapa aguarda autorização.

## Etapa 3 · GitHub e provedores

28/12/2026 · Continuação da [etapa 2](https://github.com/oliveiraariel/ai-devstation/pull/68). Abra **Visão geral → OpenClaw**.

### GitHub

Quando aparecer **Conta verificada**, você pode fechar a janela. Para conferir permissões de um projeto, expanda **Verificar acesso a um repositório (opcional)**, informe um nome como `octocat/Hello-World` e clique em **Verificar acesso**. Use o formato dono/repositório. A consulta utiliza a conta ativa e não cria repositórios nem envia backups.

### Provedores e modelos

O seletor de provedor permanece comum às três abas. Use as setas esquerda e direita, Home ou End com foco numa aba. O botão × fica no cabeçalho e o botão Fechar permanece no rodapé. O fechamento fica bloqueado durante operações protegidas.

| Aba | Uso |
| --- | --- |
| Contas | Confira o estado das credenciais, o método de login e os avisos de cobrança. Abra o navegador para conectar ou renovar o acesso. O vínculo com Equilíbrio continua disponível quando aplicável. |
| Modelos | Pesquise no catálogo local do OpenClaw. A presença na lista não garante que o modelo consiga responder. |
| Teste de inferência | Teste opcional com confirmação. O OpenClaw escolhe o modelo e pode enviar uma solicitação por credencial. Pode haver consumo de franquia ou cobrança. |

Mudar de aba preserva a pesquisa. Trocar de provedor limpa a busca e o resultado do teste anterior. A pesquisa não seleciona o modelo para o teste ou para o Adaptive.

### Verificação da etapa 3

Prévia compilada. Passaram 219 testes Python, 128 Rust e 95 de interface. Com respostas simuladas, foram verificados o acesso opcional ao repositório, a troca de contas, a navegação por teclado, os controles de fechamento em 1024 × 600 e o cancelamento da inferência. Homologação nativa no Mint e Ubuntu e testes com contas reais pendentes. Sem novo instalador.

## Etapa 4 · Perfis de execução e Adaptive

28/12/2026 · Continuação da [etapa 3](https://github.com/oliveiraariel/ai-devstation/pull/69).

Em **Visão geral → OpenClaw → Perfis de execução**, clique em **Editar** para personalizar o perfil selecionado. Se ele estiver ativo ou for o Equilíbrio original, o editor sugere um nome livre para a nova versão. O perfil de origem continua disponível. É possível editar um perfil personalizado inativo no próprio registro.

Para usar a distribuição proposta, clique em **Configurar Equilíbrio 2.14**. Confira os oito papéis, ajuste as opções que estiverem indisponíveis e escolha **Salvar perfil**. Para mudar o ambiente, confirme o uso das contas e clique em **Ativar perfil**. A ativação valida os modelos e níveis anunciados pelo Gateway e pode reiniciá-lo. A atualização do aplicativo por si só não altera as escolhas anteriores.

| Função | Modelo sugerido | Nível |
| --- | --- | --- |
| Conversa do Orquestrador | openai/gpt-6.1-sol | low |
| Análise, planejamento e distribuição | openai/gpt-6.3-astra | medium |
| Executores 1, 2 e 3 | openai/gpt-6.1-sol | low |
| Especialista, execução direta e revisão independente | openai/gpt-6.3-astra | medium |

O Orquestrador começa a nova conversa com a rota de conversa. A política orienta o agente a esclarecer intenções ambíguas e encaminhar desenvolvimento autorizado ao Adaptive pela Bridge. A interpretação do pedido depende do agente. A chamada ao planejador usa uma sessão própria. O modelo exibido no chat não precisa mudar para que o planejador use outra configuração.

O Adaptive da instalação (revisão 2c1bf5b) já lê a revisão ativa em routes-v1 ao iniciar um projeto com o perfil de execução equilibrio. As retomadas usam a revisão registrada no projeto. O limite continua em três executores simultâneos, incluindo o especialista, com revisão independente de leitura. A troca de perfil exige uma nova autorização para a versão personalizada. Nenhuma credencial é incluída no perfil exportado.

### Verificação da etapa 4

Para repetir o teste entre os dois repositórios, execute na raiz do DevStation com as dependências Python do Adaptive instaladas e seu código na pasta vizinha.

```sh
PYTHONPATH=../adaptive-ai-orchestrator/src python3 tools/check_adaptive_routes.py
```

O ensaio ativa o perfil em diretório temporário, lê a revisão no Adaptive, confere modelo e nível nas solicitações do planejador e dos três executores antes do transporte simulado e verifica a retomada após mudar de perfil. O teste não envia pedidos a provedores. A interpretação de mensagens reais pelo Orquestrador, a disponibilidade das contas e a validação nativa no Mint e Ubuntu ainda exigem homologação.

Resultados em ambiente isolado · 221 testes Python, 128 Rust, 95 de interface, oito de roteamento do Adaptive e dois de integração entre repositórios passaram. A segunda integração altera o nível do planejador e o modelo do segundo executor para conferir o uso das escolhas editadas. Prévia compilada. Sem novo instalador.

## Etapa 5 · Backup em nuvem

28/12/2026 · Continuação da [etapa 4](https://github.com/oliveiraariel/ai-devstation/pull/70). Acesse **Visão geral → OpenClaw → Backup em nuvem**. Use as setas, Home e End para navegar entre as quatro abas. A troca de aba limpa os campos de senha.

| Aba | Uso |
| --- | --- |
| Destino | Localize o repositório privado ou crie um. A janela consulta as cópias publicadas e mostra a quantidade e a data mais recente entre os resultados. |
| Enviar | Selecione uma cópia local e use **Enviar cópia criptografada** ou escolha **Criar e enviar** para capturar o ambiente atual. |
| Agenda | Defina frequência e retenção. A agenda usa o cofre da sessão Linux. Desativá-la apaga do cofre a senha da agenda. |
| Recuperar | Selecione uma cópia na nuvem para baixar. Restaurar o ambiente exige uma confirmação separada. A área de recuperação local também permite consultar projetos externos. |

### Como conferir um envio

**Destino verificado** confirma o repositório. O README e o marcador JSON podem existir antes do primeiro envio. Procure as cópias em **GitHub → Releases** no repositório privado. O aplicativo consulta até 100 releases publicadas e filtra os identificadores de backup do DevStation. Uma falha na consulta deixa a lista sem confirmação. A simples presença na lista não comprova que uma cópia pode ser restaurada.

No envio, o DevStation criptografa a cópia local, baixa o anexo do rascunho e compara o conteúdo criptografado antes de publicar. Após a publicação, a janela mostra o identificador da release e atualiza a lista. Se a atualização falhar, o comprovante do envio permanece na janela. A restauração ainda depende da senha, da integridade e da compatibilidade do ambiente.

### Senha e recuperação

- Para enviar ou agendar, informe e confirme uma senha de pelo menos 12 caracteres, sem espaços nas pontas. **Gerar chave de recuperação** cria uma sequência aleatória que substitui a senha. Guarde-a separadamente, por exemplo em um gerenciador de senhas acessível em outro computador, e repita-a no campo de confirmação. A chave é exibida durante a configuração. Não é uma segunda senha para uma cópia antiga.
- Para baixar, use a senha ou a chave que protegeu aquela versão. Se a cópia pertence à agenda ativa no computador original, é possível selecionar **Usar o cofre da agenda neste computador**. O processo local verifica novamente conta, repositório, identificador e histórico antes de consultar o cofre. A senha do cofre não volta à interface.
- Se esqueceu a senha e ainda possui a cópia local, envie essa cópia novamente com uma nova senha e confira o envio. Sem a senha ou chave, um cofre elegível ou uma cópia local, não há redefinição pelo GitHub. A cópia local pode incluir conversas e credenciais e permanece legível no disco.

### Verificação da etapa 5

Passaram 222 testes Python, 128 Rust e 96 de interface. Prévia compilada e código nativo verificado com cargo check. A suíte cobre consulta vazia ou indisponível, comprovante, limpeza dos campos, cancelamento, agenda, elegibilidade do cofre e recuperação com transporte simulado. O ensaio do cofre não consulta senhas reais. Permanecem pendentes os testes com conta GitHub, cofre real e instalação nativa completa em Mint e Ubuntu. Sem novo instalador.

## Etapa 6 · Recuperação do ambiente

28/12/2026 · Continuação da [etapa 5](https://github.com/oliveiraariel/ai-devstation/pull/71).

Ao concluir a preparação da Bridge do OpenClaw, o DevStation consulta as cópias locais e apresenta **Recuperar ambiente** antes de exigir login em um provedor. Para começar do zero, continue configurando suas contas. O mesmo botão fica em **Visão geral → OpenClaw**.

1. Escolha **Recuperar ambiente**. O DevStation consulta a pasta privada de backups locais e, se houver conta GitHub conectada, a agenda ou o destino padrão. Para outro repositório privado, use **Destino**. Uma falha remota não bloqueia as cópias locais.
2. Selecione a cópia pela data, versão e identificador. Uma cópia remota requer a senha, chave ou cofre elegível. É possível apenas baixar. A substituição do ambiente requer confirmação separada.
3. Use a mesma versão do OpenClaw em instalação gerenciada. A recuperação verifica os dados, adapta caminhos gerenciados e preserva o perfil de execução autorizado no destino. O fluxo cria uma cópia preventiva antes de substituir o ambiente e tenta reverter em caso de falha.
4. Confira o resumo das sessões e dos vínculos e verifique **Provedores e modelos**. Pode ser necessário autenticar novamente. A consulta ao histórico não importa novas permissões de cobrança.

### Projetos sob demanda

A restauração do OpenClaw não clona projetos automaticamente. Para consultá-los mais tarde, mantenha o backup original, reabra **Recuperar ambiente** e use **Consultar projetos externos**. Se o armazenamento local do aplicativo estiver disponível, ele lembra o identificador da última cópia restaurada. O inventário permanece na cópia.

- O inventário cobre as pastas diretamente abaixo de `~/Projetos`. Novas cópias também registram o nome da branch quando disponível. O destino preserva o nome de pasta válido ou usa o nome do repositório.
- Escolha um repositório, marque vários ou use **Restaurar todos os disponíveis**. Confira os destinos e commits antes de confirmar. Cada download é independente. Uma falha não interrompe os demais. Pastas ocupadas são preservadas.
- Cada clone abre no commit registrado, com HEAD destacado. Não há atualização automática para a ponta da branch. É preciso acesso ao GitHub e o commit precisa estar publicado. Arquivos locais externos sem publicação, pastas sem Git e registros externos do Adaptive não são reconstruídos pelo inventário.
- O histórico preserva vínculos existentes no banco do OpenClaw. Mudanças de caminho em arquivos externos ou referências absolutas dentro de conversas podem exigir ajuste manual. A execução local da Bridge continua exigindo a pasta de trabalho.

### Verificação da etapa 6

O ensaio `python3 tools/check_cloud_migration.py` usa o OpenClaw 2026.12.16 instalado e o GnuPG em dois diretórios temporários. Ele usa a função interna de criação de esquema dessa versão para gerar uma sessão sintética e verifica o vínculo com o projeto, o histórico SQLite e arquivos das três áreas de trabalho após a migração em pasta de preparação. Não ativa serviços. O teste de Git usa um repositório descartável local simulando o remoto. A homologação completa com conta GitHub real e serviços no Mint e Ubuntu permanece pendente.

Passaram 224 testes Python, 128 Rust e 98 de interface. Prévia compilada, código nativo verificado com cargo check e migração isolada concluída.
