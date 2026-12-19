# Beta 1.5 · Pendências para a próxima versão
**Retomada autorizada em 19/12/2026** · [Beta 1.6 e desinstalador](beta-1-6.md). A lista original abaixo registra a situação anterior.

15/12/2026 · Linux Mint/Cinnamon · Etapa 13 de 15 (referência documental disponível) · Homologação pendente.

**Estado: pausado, aguardando autorização do responsável.** Este documento registra observações dos testes práticos e propostas de correção; não representa implementação, aprovação de fase ou publicação de uma nova versão. A numeração da próxima entrega será definida na retomada.

Referências anteriores: [Alpha 2.2 · Perfil Estudos](https://github.com/oliveiraariel/ai-devstation/blob/release/beta-1-2/docs/engineering/12-alpha2-2.md), [Alpha 3.9 · Laboratório Oracle](https://github.com/oliveiraariel/ai-devstation/blob/release/beta-1-2/docs/engineering/12-alpha3-9.md), [Beta 1.1 · Conexão e atalhos](https://github.com/oliveiraariel/ai-devstation/blob/release/beta-1-2/docs/engineering/beta-1-1.md), [Beta 1.2 · Acesso HR](https://github.com/oliveiraariel/ai-devstation/blob/release/beta-1-2/docs/engineering/beta-1-2.md). A versão 1.5 foi identificada na interface testada pelo responsável; a revisão correspondente não foi localizada no remoto consultado durante este registro.

## Ocorrências e propostas

### 1 · Atalhos na área de trabalho

- [ ] Rever a política de todo o catálogo, em todos os perfis e instalações avulsas. Criar por padrão somente atalhos para aplicativos gráficos de uso direto (VS Code, SQL Developer Desktop, DBeaver etc.), respeitando a preferência global.
- [ ] Git, Podman, OpenJDK 17, bsdtar e outros componentes CLI, runtimes, bibliotecas, serviços e dependências não devem gerar atalhos automaticamente. Quando pertinente, permitir criação explícita pelo usuário.
- [ ] Preferir metadados declarativos no catálogo e aplicação centralizada da política. Avaliar o modelo de dados existente antes de propor migração SQLite. Evitar exceções dispersas.
- [ ] Reconciliar atalhos indevidos de versões anteriores somente quando comprovadamente gerenciados pelo aplicativo; preservar atalhos particulares ou modificados, programas instalados e evitar duplicidades. Usar a pasta XDG do usuário.

### 2 · Dependências satisfeitas

- [ ] Preservar a resolução automática de dependências. Ao selecionar Oracle HR, Oracle AI Database Free e Podman são selecionados mesmo quando constam como já instalados; desmarcar qualquer um também desmarca HR.
- [ ] Distinguir seleção explícita, dependência ausente, satisfeita, incompatível ou instalada mas ainda não operacional. Permitir instalar apenas o item solicitado quando os requisitos já estiverem satisfeitos; manter seus vínculos e verificações no plano, sem reinstalação automática.
- [ ] Explicitar ações de instalar, configurar, iniciar, verificar ou preservar na interface e no plano de instalação. Aplicar a regra a todo o catálogo. O comportamento das caixas de seleção não comprova que o executor tenha reinstalado os componentes.

### 3 · Falha do Oracle HR

- [ ] No perfil Estudos, Oracle HR apareceu como Não encontrada; os demais componentes, inclusive Oracle AI Database Free e Podman, apareceram instalados. A nova tentativa de instalar HR com as duas dependências selecionadas também falhou. A causa ainda não foi diagnosticada.
- [ ] Verificar o estado do contêiner e do volume gerenciado, prontidão real do servidor e do serviço FREEPDB1, conectividade local, autenticação administrativa, obtenção e execução dos scripts oficiais, estado da conta HR e suas sete tabelas: EMPLOYEES, DEPARTMENTS, JOBS, JOB_HISTORY, LOCATIONS, COUNTRIES e REGIONS.
- [ ] Aguardar prontidão real com tentativas limitadas, diagnósticos claros e recuperação segura. Distinguir falha de instalação de falha na detecção. Testar login e consultas SQL como HR. Não recriar o esquema nem apagar dados existentes; preservar credenciais personalizadas.

### 4 · Ambiente Oracle local e simples

- [ ] Usar somente componentes indispensáveis; sem servidor remoto, nuvem, VM adicional, Docker em paralelo ou interfaces auxiliares dispensáveis. Manter Podman se for a opção mais simples, confiável e compatível com Mint/Ubuntu, como infraestrutura local transparente.
- [ ] Garantir armazenamento persistente local, inicialização automática quando necessária e uso offline após obtenção inicial dos componentes. Restringir o acesso à máquina local e preservar a segurança das credenciais.
- [ ] Na primeira abertura do SQL Developer Desktop 26.2, o operador recusou importar configurações antigas e nenhuma conexão HR ficou visível. Não depender de configurações anteriores. Provisionar a conexão HR para uso direto e preservar conexões existentes; considerar a inicialização do perfil do cliente. Manter compatibilidade com Abrir Oracle HR.
- [ ] Critério: após instalação bem-sucedida, abrir o SQL Developer pelo atalho e acessar HR sem executar comandos, importar conexões manualmente ou iniciar serviços. Se houver intervenção realmente indispensável, informar a pendência; não declarar pronto antes de validar.

### 5 · Configuração e verificação pós-instalação

- [ ] Avaliar todas as ferramentas e automatizar configurações iniciais e verificações funcionais quando seguro. Distinguir instalada, configurada, verificada, pronta e pendente de intervenção.
- [ ] Existência de pacote, executável, imagem ou contêiner não é prova de funcionamento. Informar autenticação, autorização ou ação humana pendente. Evitar operações redundantes e preservar dados e preferências.

### 6 · Data e horário do sistema

- [ ] Antes de instalar, detectar e alertar sobre relógio incorreto ou falta de sincronização quando isso puder afetar APT, downloads e certificados. Não confundir falha de rede com horário incorreto; não alterar o relógio sem autorização.
- [ ] Durante a instalação, identificar a causa quando houver evidência de erro de data/hora e orientar a correção. Nos testes anteriores, a instalação de aplicações passou a iniciar após a correção do horário; preservar esse registro sem atribuir a mesma causa à falha HR.

### 7 · Cartões dos perfis

- [ ] Reduzir as dimensões dos cartões para acomodar as duas fileiras de perfis e o botão Revisar seleção na área visível, especialmente em resolução reduzida. Preservar legibilidade, acessibilidade e responsividade.

### 8 · Zoom

- [ ] Manter os controles -, percentual e + somente na janela principal. Retirar esses controles dos pop-ups, preservando o comportamento de escala adequado.

### 9 · Engenharia e validação

- [ ] Priorizar simplicidade, autonomia local, confiabilidade, idempotência e o mínimo de dependências. Revisar regras de negócio, requisitos, catálogo, domínio, dados, planejador, executor e interface conforme impacto; não criar estruturas de banco sem necessidade.
- [ ] Preservar correções anteriores e reconciliar todas as pendências existentes na revisão efetivamente utilizada. Atualizar documentação, rastreabilidade, testes e evidências no mesmo conjunto de alterações.
- [ ] Testar instalação limpa, atualização, reaplicação de perfil, dependências satisfeitas, recuperação e preservação de atalhos/dados. Verificar a interface em Mint/Cinnamon, inclusive em tela 1280 × 800; verificar também Ubuntu/GNOME conforme matriz vigente. Para Oracle, realizar teste real com Podman, servidor, esquema e SQL Developer; distinguir resultados simulados dos reais. Não declarar homologação sem evidência.

## Retomada

| Campo | Registro |
|---|---|
| Referência | Testes práticos Beta 1.5 em 15/12/2026; revisão exata a identificar |
| Estado | Pausada · nove grupos de pendências, nenhum dado como resolvido neste registro |
| Autorização e limite | Apenas registrar as melhorias. Não iniciar implementação, alterar software, gerar pacote ou publicar nova versão sem autorização explícita |
| Verificação | Observações relatadas pelo responsável; sem novo teste de software nesta sessão |
| Pendências | Diagnóstico HR, revisão do catálogo e dependências, ajustes de interface e validação real |
| Retomada | Ler [STATUS.md](../../STATUS.md), [protocolo de continuidade](../CONTINUIDADE.md), branches, PRs e revisão mais recente; reconciliar este arquivo com registros posteriores, verificar o que já foi resolvido e apresentar o plano antes de executar |
| Próxima etapa | Aguardar autorização do responsável e manter a homologação condicionada às evidências |

Ao implementar uma nova entrega, registrar a situação de cada item e vincular a correção e sua evidência. Não descartar pendências não resolvidas nem substituir o histórico anterior.

