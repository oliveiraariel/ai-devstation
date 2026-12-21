# 1 de 15 · V · Visão do AI DevStation

> [Auditoria da Beta 2.9](auditoria-2-9.md) · A visão descreve o objetivo original. A Beta 2.9 separa preparo local, autenticação pessoal e prova de funcionamento. Concluir o lote não demonstra sucesso do cenário A.

[Estado](../../STATUS.md) · [Guia do produto](../PRODUTO.md) · [Roteiro](../ETAPAS.md)

**Ata de 13/12/2026** · Execução de V autorizada pelo responsável. Proposta para revisão. A primeira versão do aplicativo é chamada V1. A letra V identifica esta etapa documental.

## DOC-01 · Visão e valor

**V-1 · Público e problema · Q-V-1 e Q-V-2**

Quem desenvolve em Linux precisa saber se já consegue começar a trabalhar e o que falta resolver. Em uma máquina nova, a pessoa procura fontes, instala ferramentas em sequência, ajusta caminhos, entra nas contas e testa cada componente. Em uma máquina em uso, precisa ainda descobrir quais versões atendem aos projetos e serviços existentes. Uma atualização aparentemente bem-sucedida pode deixar o terminal e o serviço usando instalações diferentes.

O AI DevStation deve transformar esse trabalho em um roteiro verificável. Quem está aprendendo pode seguir instruções e entender cada mudança. Quem já mantém uma estação pode selecionar uma única ferramenta e conferir o impacto antes de prosseguir. Quem trabalha com agentes pode testar a cadeia de serviços sem adivinhar qual componente falhou. A pessoa que usa a máquina decide o que alterar e autentica suas contas. O responsável pelo produto decide o alcance de cada versão.

**V-2 · Como medir o resultado**

### Cenário A · Preparar uma estação para desenvolver com IA

Em uma instalação limpa de Mint/Cinnamon ou Ubuntu/GNOME, a pessoa seleciona o perfil OpenClaw com Adaptive. O diagnóstico identifica o ambiente e apresenta as ações, dependências e fontes. A pessoa aprova o plano, escolhe execução guiada ou automática e entra nas contas quando necessário. Ao final, deve conseguir criar um projeto de exemplo local, registrar uma alteração com Git e acompanhar uma tarefa de demonstração do Adaptive no Control Room.

Para considerar o cenário completo, exigir evidência de cada resultado abaixo.

1. O Git cria um commit em um projeto descartável sem publicar nada.
2. O terminal e o Gateway usam versões compatíveis e o Gateway responde a uma consulta de saúde.
3. O Adaptive identifica as skills esperadas e conclui uma tarefa de demonstração autorizada. O Control Room exibe o mesmo identificador e resultado.
4. O relatório distingue verificações locais, acesso remoto confirmado e qualquer intervenção pendente. Uma chamada com custo ou consumo de cota exige autorização específica.

Sem acesso a um recurso privado, mostrar a dependência pendente e permitir retomar. O ambiente básico pode estar pronto enquanto o perfil completo aguarda acesso. Uma simulação não comprova a integração real.

### Cenário B · Instalar apenas o editor

Em uma estação com projetos e serviços existentes, a pessoa seleciona somente VS Code. Ela revisa o editor, a fonte e dependências necessárias. Após a instalação, consegue abrir um arquivo de exemplo. O relatório identifica a versão usada. Nenhum perfil de IA, ajuste de desktop ou login alheio é acionado. Se a versão já atender ao plano, repetir a verificação deve preservar a instalação.

### Metas propostas para homologação

| Medida | Como verificar | Meta |
|---|---|---|
| Prontidão | Dividir verificações obrigatórias aprovadas pelo total obrigatório do plano confirmado. Pendências permanecem no denominador. Sem verificações aplicáveis, exibir “sem avaliação” | 100% para declarar o perfil pronto |
| Controle de mudanças | Comparar o inventário anterior e posterior com as alterações autorizadas, incluindo dependências | Zero mudanças gerenciadas fora do plano e zero perdas de dados protegidos |
| Retomada | Interromper após um passo validado, reabrir e conferir o histórico e o estado atual | Zero reinstalações de componentes já validados e inalterados |
| Esforço manual | Comparar a preparação convencional com o modo automático em cópias do mesmo sistema, contando comandos digitados ou colados pela pessoa após abrir a ferramenta | Concluir o cenário A sem digitar comandos no modo automático. Contabilizar autenticações e consentimentos à parte |

Executar A e B nas duas combinações de distribuição e desktop, em modo guiado e automático. Registrar separadamente as oito combinações. Repetir com interrupção e conferir um caso de acesso negado. Uma falha de verificação precisa permanecer visível mesmo quando a instalação termina. As metas ainda não foram medidas.

## DOC-02 · Escopo e prioridades da V1

**V-3 · Limites · Q-V-3**

| Prioridade proposta | Entrega | Razão |
|---|---|---|
| 1 · Base independente | Diagnóstico sem alterações, Git, catálogo pesquisável com ícones, seleção avulsa ou múltipla, VS Code opcional, origem e versão compatível, verificação funcional | Entregar o cenário B sem depender de editor pré-instalado, conta ou IA |
| 2 · Preparação completa | Roteiro manual e automático, perfis essenciais e OpenClaw com extensão Adaptive opcional, GitHub, Python isolado, Node, Gateway, skills, ponte e Control Room conforme o perfil | Entregar o cenário A e identificar a etapa exata que exige intervenção |
| 3 · Uso recorrente | Atualização preservando componentes compatíveis, reinstalação limpa seletiva, backup, ajustes necessários ao perfil, recuperação e histórico persistente | Permitir uso em uma máquina já configurada e retomada segura |

As três prioridades integram a proposta de V1. O produto deve abrir pelo menu após instalação por pacote verificável e oferecer acesso por terminal. A interface gráfica responsiva terá português brasileiro e inglês, temas escuro e claro, navegação por teclado, indicador geral de prontidão, barras por categoria e etapas com ícones e texto. Separar andamento da operação de prontidão verificada. Sem medição de download, mostrar atividade indeterminada.

Na instalação limpa, apresentar o impacto sobre serviços antes de remover componentes. Exigir consentimento separado para apagar configurações de cada item. Preservar Python do sistema, credenciais, arquivos pessoais e projetos, inclusive alterações Git locais. Bloquear uma remoção quando não for possível delimitar seu impacto. Explicar os limites de recuperação.

### Fora da V1

- Homologação de outras distribuições e desktops. Começar por Mint/Cinnamon e Ubuntu/GNOME permite verificar instalação, ajustes e recuperação em uma matriz limitada. A escolha de versões exatas depende de evidência posterior.
- Catálogo completo de linguagens, bancos, containers e ajustes gerais do desktop. Adiar a expansão para validar primeiro as fontes, dependências e verificações dos dois cenários.
- Sincronização automática com GitHub e provisionamento de VPS. São operações remotas com permissões e impactos próprios. O perfil local não precisa delas para funcionar.
- Aplicações de escritório e entretenimento ficam fora da finalidade do produto. Formatar o sistema, excluir projetos ou coletar senhas também ficam fora do escopo.

## V-4 · Revisão e decisão

A proposta deriva das decisões D01 a D08 do [guia](../PRODUTO.md) na [base F0](https://github.com/oliveiraariel/ai-devstation/commit/328324e15101bad87bc1b067d67b7671b78c5b14) e das atividades de [full-system/v1](https://github.com/oliveiraariel/ariel-agent-skills/blob/60936094530c91ebb8af9274a25578c008417d45/documentation-governance/references/full-system-v1.json). Os recortes de V1, prioridades e metas são propostas desta revisão. A tecnologia permanece em avaliação até a fase 09.

**Decisão solicitada ao responsável** · Confirmar o cenário A como exemplo de sucesso, a independência do cenário B e o limite inicial de duas combinações Linux. Se houver ajustes, revisar esta ata. Registrar o aceite em STATUS.md somente após confirmação. A etapa 2 (P) requer autorização própria.
