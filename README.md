# DevStation
**Beta 2.22** · Linux Mint e Ubuntu · amd64 · [Notas da versão](docs/engineering/beta-2-22.md) · [English guide](docs/EN.md)

O **DevStation** é um aplicativo para preparar e manter ambientes de desenvolvimento no Linux. Ele reúne em uma única janela o inventário do computador, o catálogo de ferramentas e o plano de instalação. Você pode instalar um editor, montar um laboratório de banco de dados ou configurar um ambiente de programação assistida por IA.

A ideia é facilitar uma decisão que costuma exigir várias consultas ao terminal. **O que já está instalado, o que falta e o que vai mudar no sistema?** O DevStation verifica os componentes locais, identifica dependências e apresenta a seleção para revisão. Depois da execução, mostra quais itens foram concluídos, preservados ou precisam de atenção.

[Como usar](#como-usar) · [Funcionamento interno](#funcionamento-interno) · [Documentação técnica](#documentação-técnica) · [Histórico de versões](#histórico-de-versões)

> **Versão experimental.** Recomendamos uma máquina virtual descartável para os primeiros testes. A validação em ambiente real ainda inclui a autenticação gráfica, a persistência do Oracle após reinício e a delegação com uma conta de IA conectada.

## Como usar

### 1. Instale o aplicativo

Com o arquivo `Devstation-Beta-2.22.zip` no Linux, extraia o conteúdo e abra **Instalar Devstation Beta 2.22**. Se o gerenciador de arquivos perguntar como abrir o arquivo, escolha **Executar**. Confira a operação e autorize a instalação na janela do Linux. O primeiro pedido de senha pode exibir o comando do APT em inglês.

Se você recebeu o pacote `.deb` separado, também pode instalá-lo pelo terminal na pasta do arquivo.

```sh
sudo apt install ./Devstation-Beta-2.22.deb
dpkg-query -W devstation-beta-2-22
```

Abra **Devstation (Beta 2.22)** pelo menu **Desenvolvimento**. Se houver outras versões instaladas, feche-as antes de continuar.

### 2. Escolha o que preparar

Em **Visão geral → Inventário**, clique em **Atualizar leitura** para conferir o ambiente. Para instalar apenas um aplicativo, abra **Ferramentas**. Para preparar um conjunto de ferramentas, abra **Perfil**.

| Perfil | Para que serve | Exemplos de componentes |
| --- | --- | --- |
| Essencial | Versionar código e isolar projetos Python | Git, Python e venv |
| Front-end | Criar interfaces web | React, TypeScript e Vite |
| Back-end | Desenvolver APIs e trabalhar com dados | Python, FastAPI e SQLite |
| Estudos | Praticar Python, SQL e PL/SQL | VS Code, Oracle AI Database Free, SQL Developer e esquema HR |
| OpenClaw + Subagentes | Delegar tarefas e acompanhar projetos com IA | OpenClaw, Adaptive e Control Room |

A marca de seleção indica qual perfil você está editando. Para saber se o ambiente está pronto, consulte o estado do perfil e a contagem de componentes detectados. Se uma ferramenta foi removida, revise os itens faltantes antes de reparar o perfil.

### 3. Revise e execute o plano

1. Use **Editar perfil** para ajustar a seleção, se necessário.
2. Clique em **Revisar seleção** e confira as ferramentas, as dependências e as permissões solicitadas.
3. Clique em **Instalar**. Acompanhe o progresso e responda aos pedidos de autenticação do sistema.
4. Confira o resultado de cada item. Se houver pendências, abra os detalhes e use **Reavaliar seleção** antes de tentar novamente.

**Exemplo de uso no perfil Estudos.** Após a configuração do banco, escolha **Abrir Oracle HR** na Visão geral. Na planilha SQL da conexão `hr`, execute a consulta abaixo para conferir o acesso aos dados de exemplo.

```sql
SELECT employee_id, first_name, last_name
FROM employees
ORDER BY employee_id
FETCH FIRST 5 ROWS ONLY;
```

**Para trabalhar com IA**, conecte o provedor no OpenClaw e confira os modelos do perfil de execução. Em instalações novas, você conversa com um Orquestrador que pode delegar tarefas a até três subagentes simultâneos. Instalações anteriores mantêm a configuração existente. Verifique a conta selecionada e os possíveis custos do provedor antes de iniciar uma tarefa.

### 4. Mantenha ou remova o ambiente

- **Atualizar ferramentas.** Em **Inventário**, filtre por **Atualizações disponíveis**. Confira o canal de instalação. Uma versão pública mais recente pode aparecer apenas como referência.
- **Verificar uma falha.** Consulte o histórico da operação e atualize a leitura local. O histórico registra o que aconteceu em cada execução. O inventário mostra o que foi detectado agora.
- **Desinstalar um perfil.** Em **Perfil**, selecione o ambiente e clique em **Desinstalar perfil**. Confira quais itens serão removidos, desvinculados ou preservados. A remoção de pacotes do sistema afeta todos os usuários.
- **Remover o DevStation.** O comando abaixo remove o aplicativo desta versão. Ferramentas instaladas, projetos, bancos de dados e histórico local permanecem no computador.

```sh
sudo apt remove devstation-beta-2-22
```

<details>
<summary>Operação pelo terminal e prévia gráfica a partir do código-fonte</summary>

#### Experimentar a interface

A [prévia gráfica](desktop/README.md) permite navegar pelos perfis Essencial, OpenClaw + Multiagentes, Back-end, Front-end e Estudos. A seleção mostra as ferramentas resolvidas pelo catálogo Rust. Revise as dependências em português ou inglês, no tema escuro ou claro. O HTML não instala software. Na janela Linux e na CLI, o [fluxo experimental de VS Code](docs/engineering/12-editor.md) permite instalação por usuário com confirmação separada nos alvos de teste.

Com Rust, Cargo, Node.js 24 e npm, execute na raiz do projeto.

```sh
cd desktop
npm ci
npm run preview
xdg-open AI-DevStation.html
```

#### Verificar integrações opcionais

Na raiz do projeto, sem sudo, escolha o perfil que deseja conferir.

```sh
cargo run --locked -- integrations --profile essential
cargo run --locked -- integrations --profile openclaw --json
cargo run --locked -- integrations --profile adaptive
```

O primeiro comando testa Git e Python em diretórios temporários. Os demais também consultam serviços locais. A opção `--github DONO/REPO` nos perfis OpenClaw e Adaptive solicita uma leitura remota pela CLI oficial `gh` usando a conta já configurada. Omita a opção para adiar. O aplicativo não solicita senhas, envia commits ou dispara tarefas de IA. O diagnóstico mantém pendente o que depende da ponte de produção. Veja o [contrato](docs/engineering/contracts/README.md).

#### Consultar o histórico

Use `cargo run --locked -- history list` para consultar execuções do núcleo. O histórico começa vazio e não mede a prontidão atual. Prévia e ajuste de ambiente não geram uma instalação. Use `history backup` e guarde a referência impressa. O comando `history restore REFERÊNCIA` recupera uma cópia separada, preservando o diário ativo. Veja os [limites da retomada](docs/engineering/10.md#108--histórico-backup-e-retomada--13122026).

#### Conferir o roteiro da interface

Na raiz do projeto, use `cargo run --locked -- roadmap --profile front --lang pt-BR` ou `cargo run --locked -- roadmap --item 'Spring Boot' --lang en`. A consulta percorre as opções de planejamento sem instalar pacotes. O [guia da interface](desktop/README.md) explica como reproduzir uma escolha personalizada. Os comandos de execução e manutenção continuam limitados ao catálogo de política.

#### Testar a prévia no terminal

Na raiz do projeto em Linux x86-64 com Rust e APT, execute sem sudo.

```sh
cargo run --locked -- catalog
cargo run --locked -- preview --item code
cargo run --locked -- preview --item git --item gh
cargo run --locked -- preview --profile adaptive --mode automatic --json
```

Mesmo em modo automático, a prévia apenas descreve o plano. Em sistemas fora do alvo, os passos aparecem com bloqueio de plataforma. Não há alteração de pacotes, login ou reinício de serviço.

#### Ajustar o ambiente do usuário

Estes comandos exibem prévias independentes. Use apenas o ajuste necessário no perfil escolhido.

```sh
cargo run --locked -- adjust add --profile adaptive local-bin
cargo run --locked -- adjust add --profile openclaw nvm-dir
cargo run --locked -- adjust undo --profile adaptive local-bin
```

- **local-bin** acrescenta `$HOME/.local/bin` ao fim do PATH quando há uma ferramenta do perfil nesse diretório e ela não está no caminho atual.
- **nvm-dir** propõe `$HOME/.nvm` para os perfis OpenClaw e Adaptive quando detecta uma instalação local do NVM. Preserva diretórios personalizados. Não carrega scripts nem seleciona uma versão do Node.

Para aplicar, confira o escopo e repita o comando com `--confirm` e a revisão exibida. A reversão com `undo` exige confirmação própria. **A confirmação altera arquivos reais do usuário** nos alvos de teste. Não use sudo. A CLI conserva arquivos existentes de terceiros e recusa alterações fora da matriz.

O perfil orienta a proposta. O efeito alcança os serviços iniciados pelo systemd do usuário que herdam esse ambiente. Encerre a sessão, entre novamente e verifique o processo desejado. Terminais e serviços com variáveis ou caminhos explícitos podem manter outros valores. O ajuste não troca o executável de um Gateway ou Control Room já configurado.

#### Consultar a manutenção

```sh
cargo run --locked -- maintenance update --item git
cargo run --locked -- maintenance clean --item code --json
cargo run --locked -- maintenance clean --item node
```

Os comandos exibem prévias. A detecção de um aplicativo não comprova que o AI DevStation pode alterá-lo. A CLI conserva itens de gestão desconhecida. A consulta local do Node mostra caminhos e consumidores conhecidos. Evite compartilhar esses caminhos. O modo limpo prevê reinstalação seletiva sem apagar preferências por padrão. A cópia e a restauração do núcleo cobrem apenas as preferências do AI DevStation por item.

#### Verificar o Git local

```sh
cargo run --locked -- verify --item git --json
```

O teste executa /usr/bin/git, cria um repositório temporário, grava um commit e confere o conteúdo antes de remover o diretório. Usa uma identidade fictícia, sem conta ou envio remoto. A aprovação vale apenas para esse executável. A instalação de pacotes na estação permanece desabilitada.

</details>

## Funcionamento interno

O DevStation usa o catálogo para saber quais componentes fazem parte de cada perfil. O planejador compara a seleção com o inventário local e calcula as dependências. Na execução, cada ferramenta segue o procedimento previsto para sua origem. A verificação final alimenta o resultado exibido na interface.

| Componente | Responsabilidade |
| --- | --- |
| [Interface desktop](desktop/) | React e TypeScript apresentam o inventário, os perfis e o progresso. O Tauri conecta a interface às operações nativas. |
| [Núcleo em Rust](src/) | Consulta o catálogo, verifica o ambiente, planeja operações e oferece comandos para o terminal. |
| [Integrações locais](desktop/src-tauri/src/) | Coordenam pacotes, serviços e configurações específicas, incluindo o laboratório Oracle e o OpenClaw. |
| [Histórico em SQLite](docs/engineering/08.md) | Registra operações e resultados para consulta, diagnóstico e recuperação. |
| [Empacotamento Linux](packaging/) | Reúne o pacote Debian, o instalador gráfico, os atalhos e as políticas de autorização. |

No perfil de IA, o **OpenClaw** recebe a solicitação. O **Adaptive** organiza o trabalho dos projetos em tarefas e registra os resultados. O **Control Room** permite acompanhar a execução. Nas novas instalações, execução e revisão são funções atribuídas sob demanda pelo Orquestrador.

## Documentação técnica

[Auditoria de engenharia](docs/engineering/auditoria-2-9.md) · [Bancos SQLite](docs/engineering/dados-2-9.md) · [Instalação experimental](docs/engineering/13.md) · [Operação e recuperação](docs/engineering/14.md)

<details>
<summary>Guias de engenharia, decisões de projeto e testes</summary>

| Quero… | Abrir |
|---|---|
| Saber exatamente onde paramos e qual etapa posso autorizar | [Estado atual e histórico](STATUS.md) |
| Revisar os cenários de sucesso e os limites da primeira versão | [1 · Visão do produto](docs/engineering/V.md) |
| Consultar os 20 artefatos, responsáveis, riscos e decisões | [2 · Plano de governança](docs/engineering/P.md) |
| Revisar regras, requisitos e decisões abertas | [3 · Levantamento](docs/engineering/02.md) |
| Consultar critérios de aceitação, segurança e testes | [4 · Especificação](docs/engineering/03.md) · [Matriz](docs/engineering/trace.json) |
| Percorrer instalação, permissões, falhas e recuperação | [5 · Casos de uso](docs/engineering/04.md) |
| Entender estados, vínculos entre serviços e cálculo da prontidão | [6 · Mapa de domínio](docs/engineering/05.md) |
| Explorar entidades, atributos e cardinalidades | [7 · MER conceitual](docs/engineering/06.md) |
| Conferir chaves, associações e integridade relacional | [8 · DER lógico](docs/engineering/07.md) |
| Revisar o banco SQLite, migrações e recuperação | [9 · Modelo físico](docs/engineering/08.md) · [Testes](tests/test_database.py) |
| Conferir decisões técnicas, permissões e interfaces | [10 · Arquitetura](docs/engineering/09.md) · [Contratos](docs/engineering/contracts/README.md) |
| Testar o diagnóstico Linux em desenvolvimento | [11 · Lote 10.1](docs/engineering/10.md) · [Exemplo](examples/inventory.rs) |
| Conferir o adaptador APT e as simulações de instalação | [10.2 · Código](src/apt/mod.rs) · [Testes](src/apt/tests.rs) |
| Consultar ferramentas, perfis e validação das atualizações | [10.3 · Catálogo](src/catalog/builtin.json) · [Testes](src/catalog/tests.rs) · [Como testar](docs/engineering/10.md) |
| Conferir dependências e impactos pelo terminal | [10.4 · Planejador](src/planner.rs) · [CLI](src/main.rs) · [Evidências](docs/engineering/10-4-evidencias.txt) |
| Revisar o executor, a recusa de permissão e a verificação funcional | [10.5 · Núcleo](src/executor/mod.rs) · [Testes](src/executor/tests.rs) · [Resultados](docs/engineering/10-5-evidencias.txt) |
| Revisar atualização, reinstalação e recuperação seletiva | [10.6 · Manutenção](src/executor/maintenance/mod.rs) · [Testes](src/executor/tests/upkeep.rs) · [Resultados](docs/engineering/10-6-evidencias.txt) |
| Revisar os ajustes do ambiente do usuário | [10.7 · Núcleo](src/adjustments/mod.rs) · [Testes](src/adjustments/tests.rs) · [Resultados](docs/engineering/10-7-evidencias.txt) |
| Verificar recuperação após queda | [10.8 · Retomada](src/executor/recovery.rs) · [Testes](src/executor/tests/restart.rs) · [Resultados](docs/engineering/10-8-evidencias.txt) |
| Verificar contas e tarefas opcionais | [10.9 · Diagnóstico](src/integrations/mod.rs) · [Demonstração](src/executor/demo.rs) · [Resultados](docs/engineering/10-9-evidencias.txt) |
| Experimentar a interface e revisar acessibilidade | [11.6 · Interface e terminal](docs/engineering/11.md) · [Testes](desktop/tests/ui.spec.ts) · [Resultados](docs/engineering/11-6-evidencias.txt) |
| Entender a experiência desejada, o escopo e as decisões já tomadas | [Guia do produto](docs/PRODUTO.md) |
| Conferir a ordem de trabalho e as condições de encerramento | [Roteiro por etapas](docs/ETAPAS.md) |
| Continuar em outro chat, com o Adaptive ou com outra pessoa | [Protocolo de continuidade e mensagem pronta](docs/CONTINUIDADE.md) |

</details>

### Governança


O responsável pelo produto decide quando começar cada etapa. Uma entrega técnica, um commit, a integração de uma PR e uma aprovação de fase são eventos distintos. Ao retomar, leia primeiro [STATUS.md](STATUS.md). Havendo dúvida sobre autorização, permaneça em leitura.

Referências de experiência e organização de catálogo incluem [WinUtil](https://github.com/ChrisTitusTech/winutil) e [LinUtil](https://github.com/ChrisTitusTech/linutil). Projeto independente, sem afiliação com essas iniciativas.

[Licença MIT](LICENSE)

## Histórico de versões

[Registro completo de mudanças](CHANGELOG.md) · [Estado do projeto](STATUS.md)

Os registros abaixo preservam as decisões e os limites de cada entrega, da mais recente para a mais antiga.

**Beta 2.22** · 30/12/2026 · [Perfis, manutenção, interface e subagentes](docs/engineering/beta-2-22.md) · Experimental. Validação integrada pendente.

**Beta 2.21** · 30/12/2026 · [Oracle completo e autorizações](docs/engineering/beta-2-21.md) · Fluxo da 2.16, sem seleção de edição. Validação real pendente.

**Beta 2.20** · 30/12/2026 · [Abertura do Oracle HR](docs/engineering/beta-2-20.md) · Espera do serviço e proteção contra aberturas simultâneas. Validação real pendente.

**Beta 2.19** · 29/12/2026 · [Reparo experimental do Oracle HR](docs/engineering/beta-2-19.md) · Espaço dedicado quando necessário. Homologação Oracle pendente.

<details>
<summary>Beta 2.18 · Entregas e etapas de desenvolvimento</summary>

**Beta 2.18** · 29/12/2026 · [Etapa 6 e SHA-256](docs/engineering/beta-2-18.md#etapa-6--entrega-experimental) · Instalador amd64 para testes. Validação real de Oracle HR e autenticação gráfica pendentes.

**Beta 2.18** · 29/12/2026 · [Etapa 5](docs/engineering/beta-2-18.md) · Rodapé separado da rolagem do plano de instalação. Validação de geometria em WebKit.

**Beta 2.18** · 29/12/2026 · [Etapa 4](docs/engineering/beta-2-18.md) · Mensagens de autenticação do APT em português e inglês. Conferência visual do agente gráfico pendente.

**Beta 2.18** · 29/12/2026 · [Etapa 3](docs/engineering/beta-2-18.md) · Atualização sem confirmação duplicada e autorização do OpenClaw no plano.

**Beta 2.18** · 29/12/2026 · [Etapa 2](docs/engineering/beta-2-18.md) · Escolha obrigatória do ambiente Oracle no perfil Estudos. Testes em WebKit com adaptador simulado.

**Beta 2.18** · 29/12/2026 · [Etapa 1](docs/engineering/beta-2-18.md) · Oracle HR e verificação do OpenJDK 17 em desenvolvimento. Validação real do Lite pendente.

</details>

<details>
<summary>Beta 2.17 · Entregas e etapas de desenvolvimento</summary>

**Beta 2.17** · 29/12/2026 · [Etapa 9 e SHA-256](docs/engineering/beta-2-17.md#etapa-9--entrega-experimental) · Instalador amd64 compilado e validado em ambientes isolados. Homologação em VM completa pendente.

**Beta 2.17** · 29/12/2026 · [Etapa 8](docs/engineering/beta-2-17.md) · Configuração guiada do OpenClaw, vínculo assistido com o Adaptive e verificação final. Homologação pendente.

**Beta 2.17** · 29/12/2026 · [Etapa 7](docs/engineering/beta-2-17.md) · Perfis do Adaptive com validação por agente. Ajustes nativos em Configurações avançadas. Delegação com contas reais pendente.

**Beta 2.17** · 29/12/2026 · [Etapa 6](docs/engineering/beta-2-17.md) · Conexão nativa e detecção de vários provedores. Interface compilada e painel aberto no Gateway isolado. Contas reais pendentes.

**Beta 2.17** · 29/12/2026 · [Etapa 5](docs/engineering/beta-2-17.md) · Abertura autenticada do OpenClaw e de Agentes. Interface compilada e pareamento testado com Gateway real e WebKit isolado. Navegador padrão da VM pendente.

**Beta 2.17** · 29/12/2026 · [Etapa 4](docs/engineering/beta-2-17.md) · Primeira conexão GitHub direto no código. Interface compilada e validada com CLI simulado. Login real pendente.

**Beta 2.17** · 29/12/2026 · [Etapa 3](docs/engineering/beta-2-17.md) · Janelas de instalação mais compactas, título alinhado e ações visíveis. Interface compilada e verificada no WebKit com instalação simulada. Homologação em VM pendente.

**Beta 2.17** · 29/12/2026 · [Etapa 2](docs/engineering/beta-2-17.md) · Avisos no plano e instalação sem confirmação repetida. Preservadas as autorizações específicas. Interface compilada e testada com execução simulada. Homologação em VM pendente.

**Beta 2.17** · 29/12/2026 · [Plano aprovado e etapa 1](docs/engineering/beta-2-17.md). Estudos oferece Oracle completo, Lite experimental ou apenas SQL Developer. Homologação do HR pendente.

</details>

<details>
<summary>Beta 2.16 · Entregas e etapas de desenvolvimento</summary>

**Beta 2.16** · Pacote experimental para validação em ambientes descartáveis.

28/12/2026 · [Beta 2.16 — etapa 10](docs/engineering/beta-2-16.md) · Pacote experimental amd64. Instalação e transição da 2.15 verificadas em sistemas isolados. Faltam a homologação em VMs completas e a comparação Oracle HR.

28/12/2026 · [Beta 2.16 em desenvolvimento — etapa 9](docs/engineering/beta-2-16.md) · Verificar abre o diagnóstico de serviços, contas, versões e perfis sem inferência. O teste opcional usa o modelo padrão do agente, exige autorização por envio e pode consumir franquia.

28/12/2026 · [Beta 2.16 em desenvolvimento — etapa 8](docs/engineering/beta-2-16.md) · Ação Verificar na aba OpenClaw confere os agentes, a Bridge e as skills reconhecidas pelo Gateway sem chamar modelos.

28/12/2026 · [Beta 2.16 em desenvolvimento — etapa 7](docs/engineering/beta-2-16.md) · Editor de perfis conectado ao catálogo do Adaptive. A seleção de padrão preserva sessões e configurações do OpenClaw. Atualize o catálogo para consultar alterações externas.

28/12/2026 · [Beta 2.16 em desenvolvimento — etapa 6](docs/engineering/beta-2-16.md) · Contrato de perfis do Adaptive, validação antes da atualização e agrupamento sem perda das escolhas individuais. Editor gráfico previsto na etapa 7.

28/12/2026 · [Beta 2.16 em desenvolvimento — etapa 5](docs/engineering/beta-2-16.md) · Progresso por fase na instalação Oracle e teste comparativo de laboratório. A imagem completa permanece padrão até a validação da Lite.

28/12/2026 · [Beta 2.16 em desenvolvimento — etapa 4](docs/engineering/beta-2-16.md) · Estudos inclui GitHub CLI e conexão opcional pelo navegador. Estudos e OpenClaw permitem copiar o código de autorização.

28/12/2026 · [Beta 2.16 em desenvolvimento — etapa 3](docs/engineering/beta-2-16.md) · Aba OpenClaw com ações agrupadas por assunto, descrições por mouse ou teclado e atalho para a configuração nativa dos agentes.

28/12/2026 · [Beta 2.16 em desenvolvimento — etapa 2](docs/engineering/beta-2-16.md) · O OpenClaw gerencia suas contas, modelos e sessões. O DevStation mantém preparação, integração, perfis e diagnóstico. Backup e execução remota saíram do aplicativo. A desativação de agendas anteriores exige confirmação. Sem novo instalador.

</details>

<details>
<summary>Beta 2.15 · Entregas e etapas de desenvolvimento</summary>

**Beta 2.15 · 28/12/2026 · Em validação** · [Fases 11 e 12](docs/engineering/beta-2-15.md) incluem configuração opcional de VPS e instalador para Linux x86_64. A entrega reúne também as melhorias da 2.14, sem pacote intermediário.

**Beta 2.15 · Fase 10 em revisão** · [Assinaturas e cobrança](docs/engineering/beta-2-15.md#fase-10--assinaturas-e-cobrança). O envio remoto exige assinatura identificada por padrão. Uso de API requer autorização por execução. Saldo e créditos extras dependem do provedor.

**Beta 2.15 · Fase 9 em revisão** · [Execução remota experimental](docs/engineering/beta-2-15.md#fase-9--adaptive-e-executores-remotos). O Adaptive prepara a revisão Git e executa no servidor previamente configurado. Sem cópia local obrigatória ou publicação automática.

**Beta 2.15 · Fase 8 em revisão** · [Projetos e pastas técnicas](docs/engineering/beta-2-15.md#fase-8--separação-dos-projetos-e-das-pastas-técnicas). Consulte as pastas dos agentes em **Projetos**. A recuperação em lote exclui os repositórios técnicos, disponíveis individualmente.

**Beta 2.15 · Fase 7 em revisão** · [Orquestrador central e projetos](docs/engineering/beta-2-15.md). Em **Visão geral → OpenClaw → Projetos**, escolha uma pasta e abra ou retome uma sessão do agente principal. Sem novo instalador.

</details>

<details>
<summary>Beta 2.14 · Entregas e etapas de desenvolvimento</summary>

**Beta 2.14 · Etapa 6 em revisão** · [Recuperação do ambiente](docs/engineering/beta-2-14.md#etapa-6--recuperação-do-ambiente). Use **Recuperar ambiente** após preparar o OpenClaw ou na Visão geral. Confira as sessões e escolha quais projetos externos baixar. Homologação nativa pendente. Sem novo instalador.

**Beta 2.14 · Etapa 5 em revisão** · [Backup em nuvem](docs/engineering/beta-2-14.md#etapa-5--backup-em-nuvem). Quatro abas, comprovante de envio em Releases, chave gerada como alternativa à senha e recuperação de cópias da agenda ativa pelo cofre local.

**Beta 2.14 · Etapa 4 em revisão** · [Perfis de execução e Adaptive](docs/engineering/beta-2-14.md#etapa-4--perfis-de-execução-e-adaptive). Edição com preservação do perfil ativo. Em Perfis de execução, use **Configurar Equilíbrio 2.14** para preparar a distribuição entre conversa, planejamento e executores. Salve e ative para aplicar.

**Beta 2.14 · Etapa 3 em revisão** · [GitHub e provedores](docs/engineering/beta-2-14.md#etapa-3--github-e-provedores). A consulta de permissões do repositório é opcional. Provedores e modelos ganhou abas para contas, catálogo e teste de inferência.

**Beta 2.14 · Etapa 2 em revisão** · [Ferramentas](docs/engineering/beta-2-14.md#etapa-2--ferramentas). Expanda uma seção, combine a busca com um filtro rápido e use a estrela para guardar suas favoritas neste computador. Para reutilizar um conjunto, marque as ferramentas e escolha **Salvar como perfil**.

**Beta 2.14 · Etapa 1 em revisão** · [Visão geral em quatro abas](docs/engineering/beta-2-14.md). Para gerenciar o OpenClaw, acesse **Visão geral → OpenClaw**. Escolha um indicador em **Resumo** para ver a lista filtrada no **Inventário**. O histórico local fica em **Diagnóstico**. Mudança de interface em desenvolvimento, sem novo instalador.

</details>

<details>
<summary>Beta 2.13 · Entregas e etapas de desenvolvimento</summary>

**Beta 2.13 · Etapa 8 em validação** · [Integração e instalador candidato](docs/engineering/beta-2-13.md#integração-e-instalador-candidato). Pacote amd64 compilado e verificado em ambiente isolado. Entrega privada para teste. Faltam as sessões completas no Mint e Ubuntu e a validação com contas reais.

**Beta 2.13 · Etapa 7 em revisão** · [Perfis de execução](docs/engineering/beta-2-13.md#perfis-de-execução) · [PR #64](https://github.com/oliveiraariel/ai-devstation/pull/64) · [Adaptive #99](https://github.com/oliveiraariel/adaptive-ai-orchestrator/pull/99). Seleção por função, três vagas por orquestração e retomada com a configuração anterior. Homologação comercial e no Mint e Ubuntu pendente. Sem instalador.

**Beta 2.13 · Etapa 6 implementada, em revisão** · [Provedores e modelos](docs/engineering/beta-2-13.md#provedores-e-modelos) · [PR #63](https://github.com/oliveiraariel/ai-devstation/pull/63). Conexão pelo navegador, diagnóstico de contas e teste opcional de inferência. Homologação com contas reais pendente.

**Beta 2.13 · Etapa 5 implementada, em revisão** · [Backup criptografado em nuvem](docs/engineering/beta-2-13.md#backup-criptografado-em-nuvem) · [PR #62](https://github.com/oliveiraariel/ai-devstation/pull/62). Desktop compilado em desenvolvimento. Homologação no Mint e Ubuntu pendente. Sem instalador da 2.13.

</details>

**Beta 2.12** · [Perfil Equilíbrio e revisão independente](docs/engineering/beta-2-12.md) · Pacote amd64 compilado e verificado. Homologação no Mint pendente.

**Beta 2.9 — OpenClaw + Multiagentes e painel de serviços** · [Alterações e validação](docs/engineering/beta-2-9.md) · [Histórico de versões](CHANGELOG.md)
