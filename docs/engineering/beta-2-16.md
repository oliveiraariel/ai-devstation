# DevStation Beta 2.16 — Plano de trabalho

28/12/2026 · Etapas 1 a 4 concluídas. Etapa 5 em validação. Etapas 6 a 9 concluídas. Etapa 10 em validação. Base [Beta 2.15](https://github.com/oliveiraariel/ai-devstation/commit/18dccd4362df932f851ee89c4ed11de3e2d7aeaf) · [PR 78](https://github.com/oliveiraariel/ai-devstation/pull/78).

## Decisão de produto

O DevStation prepara, configura, atualiza, diagnostica e repara o ambiente. O usuário deve poder fechá-lo e continuar trabalhando. O OpenClaw administra contas de IA, modelos, sessões, agentes e projetos. O Adaptive controla perfis, políticas e distribuição. O Orquestrador conduz entrevistas e planejamento. O Control Room monitora o trabalho. A edição de perfis pelo DevStation deve refletir o Adaptive instalado.

## Etapas e critérios de aceitação

### 1. Preservação histórica

[Registro, dependências e roteiro de reativação](backup-openclaw-beta-2-15.md) · 28/12/2026 · Referência conferida no commit 18dccd4.

- [x] Preservar a entrega 2.15 e criar a referência histórica proposta `archive/openclaw-backup-beta-2.15` antes da retirada. Incluir código, testes, dependências, documentação e procedimento de reativação.
- [x] Registrar a falha observada na 2.15. Uma sessão apagada não reapareceu após restaurar cópia local com integridade verificada. Causa em aberto. Adiar a correção e o gerenciamento de backups no DevStation.
- **Teste futuro, fora da etapa 1.** Para eventual reativação, criar uma sessão descartável real, enviar uma mensagem pedindo que não seja respondida, conferir persistência e conteúdo no arquivo, excluir somente essa sessão, restaurar e reiniciar. Conferir mensagens e continuidade, localmente e na nuvem. Preservar a sessão principal.

### 2. Simplificação

- [x] Retirar do DevStation backup local e em nuvem, recuperação, migração e agendamentos. Identificar e desativar agendas próprias de forma controlada, avisando o usuário.
- [x] Retirar gestão de sessões, projetos, execução remota, provedores e modelos de IA. Eliminar sobreposição com agentes e preferências do OpenClaw.
- [x] Preservar credenciais, dados, projetos, perfis, conversas, repositórios e cópias existentes. Manter os recursos nativos do OpenClaw independentes.

#### Registro de 28/12/2026

- Removidos os painéis e os comandos nativos de backup OpenClaw, migração, sessões, projetos, VPS, execução remota e gestão de provedores. O histórico do instalador e a proteção da atualização do Oracle são independentes e continuam disponíveis.
- O OpenClaw pode abrir sem o Control Room. Configure contas e modelos diretamente no OpenClaw. No Equilíbrio, vincule ao Adaptive a conta OpenAI já existente mediante confirmação, quando necessário. A consulta de modelos permanece para validar perfis. A troca de perfil preserva os modelos e o esforço configurados no OpenClaw. O campo legado chat continua no formato routes-v1 por compatibilidade. A revisão do contrato dos perfis pertence às etapas 6 e 7.
- Na Visão geral, a opção **Desativar agenda antiga** exige confirmação e verifica se o timer conhecido ficou inativo e desabilitado. Cancelar mantém a agenda anterior, que ainda pode executar pela versão antiga. Unidades modificadas ou de origem incerta geram aviso e são preservadas. Nenhum envio em andamento é interrompido. Não há exclusão de arquivos de configuração, segredos, conversas ou cópias.
- Validação isolada — 166 testes Python, 128 Rust, 92 de interface e dois de roteamento entre repositórios. Compilação da interface e cargo check do desktop passaram. Ensaio adicional com Gateway OpenClaw real em diretório temporário, três provedores HTTP simulados e Adaptive local 2c1bf5b confirmou ativação, três rotas concorrentes distintas e reinício com configuração preservada. Sem contas reais. O controle do timer usou systemd simulado. Atualização em VM e empacotamento ficam para a etapa 10.
- Código em `feat/beta-2-16-etapa-2`, com base no registro 766fc61. Nenhum pacote emitido.

### 3. Interface

- [x] Distribuir ações na mesma aba OpenClaw em blocos de ambiente, configuração, manutenção e diagnóstico. Padronizar ícones, botões, espaçamentos e indicadores.
- [x] Incluir descrições ao passar o mouse ou focar pelo teclado e atalhos para OpenClaw, configurações nativas e Control Room. Verificar em 1280 × 800 e evitar rolagem desnecessária.

#### Registro de 28/12/2026

- Em Visão geral → OpenClaw, os atalhos ficam em Ambiente, Configuração, Manutenção e Diagnóstico. O painel usa duas colunas e se adapta à largura disponível. Texto e ícones identificam os serviços e as pendências.
- Passe o mouse ou use Tab nos botões dos blocos para consultar a descrição. Esc fecha a dica. Diagnóstico da estação leva à aba de diagnóstico com foco de teclado.
- Agentes do OpenClaw abre a página nativa local em /settings/agents com o Gateway disponível, sem credenciais no endereço. Se o navegador pedir autenticação, use Abrir ambiente e volte ao atalho.
- Passaram 167 testes Python, 128 Rust e 93 de interface. Build web e cargo check do desktop concluídos. Validação da interface com integração simulada em Chromium, painel inteiro visível em 1280 × 800, dez dicas acessíveis e sem transbordamento horizontal do painel em 520 px. O adaptador foi testado com Gateway simulado disponível e indisponível. A abertura autenticada na VM permanece para a homologação.
- Branch de trabalho `feat/beta-2-16-etapa-3` baseada na PR 79. Sem novo pacote.

### 4. GitHub

- [x] Instalar Git e GitHub CLI no perfil Estudos. Reutilizar a conexão gráfica do OpenClaw nos dois perfis, reconhecer contas existentes e permitir autenticação pelo navegador.
- [x] Adicionar **Copiar código** e confirmar **Copiado!** após sucesso. Orientar sobre autorização independente do VS Code.

#### Entrega da etapa 4 · 28/12/2026

- O perfil Estudos passou de 10 para 11 ferramentas com a inclusão de GitHub CLI ao lado do Git. A conexão é opcional ao concluir a instalação e fica disponível em Visão geral → Resumo com o CLI instalado, mesmo sem OpenClaw.
- Estudos e OpenClaw usam a mesma janela de contas. O botão confirma a cópia somente após sucesso e oferece seleção manual com Ctrl+C se a cópia automática falhar. O VS Code pode solicitar autorização própria.
- Passaram 167 testes Python, 128 Rust e 97 de interface. GitHub CLI testado sem conta em ambiente isolado. Autenticação e área de transferência simuladas na interface. Falta validar com conta real no Linux Mint.
- Branch de trabalho `feat/beta-2-16-etapa-4` baseada na PR 80. Sem novo pacote.

### 5. Estudos e Oracle

- [ ] Comparar Oracle Free Lite e completo em tempo, download e recursos. Medir separadamente inicialização e preparação do HR.
- [x] Separar progresso de download, preparação, abertura de FREEPDB1, registro do serviço, acesso HR, carga e validação.
- [ ] Testar HR, SQL, PL/SQL, views, procedures, functions, triggers e persistência após reabertura e reinicialização. Só adotar Lite como padrão se compatível. Manter opção completa e somente SQL Developer.
- [x] Encerrar relato ORA-01017. O usuário confirmou erro de maiúsculas na senha. Sem regressão demonstrada.

#### Etapa 5 em validação · 28/12/2026

A [Oracle](https://container-registry.oracle.com/ords/ocr/ba/database/free) lista para 23.26.3.0 linux/amd64 854,44 MB na Lite e 3,45 GB na completa. São tamanhos publicados. Não permitem concluir o tempo de inicialização nem o consumo em execução. Mantidos o padrão completo, os volumes existentes e a seleção independente do SQL Developer.

O cronômetro de cada fase reinicia quando a tarefa muda. O total do lote continua separado. A espera pelo listener deixou de aparecer como criação de tabelas. Passaram 169 testes Python, 128 Rust e 97 de interface, com Oracle simulado. O ambiente tem 8,1 GiB livres, sem Podman e com acesso indisponível aos manifestos das imagens. Sem medição real ou promoção da Lite.

**Roteiro pendente** — executar em duas VMs Mint x86_64 descartáveis equivalentes, uma por comando, com Podman sem root, porta 1521 livre, pelo menos 15 GiB livres e cache vazio. Usar somente em laboratório, com a senha didática do HR. As imagens ficam no cache. O teste remove apenas o contêiner, volume e segredo temporários criados para o ensaio.

```sh
python3 tools/check_oracle_studies.py full --disposable-vm
python3 tools/check_oracle_studies.py lite --disposable-vm
```

Registrar JSON, recursos da VM e conexão. Comparar download, tamanho local, abertura, configuração HR, amostra de memória e CPU se disponível e reinício do contêiner. Exigir 107 empregados, view, procedure, function, trigger e valor gravado após reconexão e reinício. Conferir separadamente SQL Developer após reabrir e reiniciar a VM, inclusive a instalação do editor isolado. Não trocar o padrão sem esses resultados.

Branch `feat/beta-2-16-etapa-5` sobre a PR 81. Sem pacote novo.

### 6. Contrato dos perfis do Adaptive

- [x] Auditar a versão instalada e consolidar o Adaptive como fonte oficial. Expor capacidades, campos e validações por interface estável. Preservar perfis existentes.
- [x] Compatibilizar a estrutura routes-v1 de oito papéis com a proposta de Orquestrador, Executor e Revisor. Permitir herdar modelo e esforço da sessão quando suportado. Validar migração antes de eliminar duplicações.

#### Entrega da etapa 6 · 28/12/2026

Auditoria do código fixado em 2c1bf5b, Adaptive 0.5.0. A branch de integração contém routes-v1 e difere de main. A instalação agora fixa [4f2eb79](https://github.com/oliveiraariel/adaptive-ai-orchestrator/commit/4f2eb7975a682feae58c91648cf37ad17e6f5a93) da [PR 103](https://github.com/oliveiraariel/adaptive-ai-orchestrator/pull/103). A revisão e o digest distinguem as duas instalações com o mesmo número de versão.

- O Adaptive publica capabilities, validate, project e resolve em JSON v1. O DevStation consulta capacidades e exige validação antes de gravar o catálogo ou ativar um perfil. O editor atual continua até a etapa 7.
- Orquestrador corresponde a planner. Executor agrupa worker1–3. Revisor corresponde a reviewer. Campos mistos são omitidos da projeção e conservados na base. chat, direct e specialist permanecem preservados.
- O chamador pode fornecer modelo e esforço da sessão explicitamente ao resolver o planejamento. A interface não detecta sessões automaticamente. O contrato não altera o OpenClaw nem autoriza execução.
- A troca da instalação gerenciada valida os perfis antes da substituição. A cópia anterior da 2.15 fica em adaptive-2.15.saved. Os arquivos de perfil e revisões permanecem no formato v1.
- 777 testes do Adaptive, 171 do DevStation e 3 de integração aprovados. Repetir com `python3 tools/check_profile_contract.py ../adaptive-ai-orchestrator` e `PYTHONPATH=../adaptive-ai-orchestrator/src python3 tools/check_adaptive_routes.py`. Protocolo real em Python isolado e despacho simulado. Sem sessão real, chamadas pagas ou instalador. Branch de trabalho feat/beta-2-16-etapa-6 sobre a PR 82.

### 7. Editor gráfico

- [x] Consultar, criar, editar, duplicar, remover e selecionar perfil padrão diretamente pelo Adaptive. Validar antes de salvar e refletir mudanças externas.
- [x] Exibir apenas campos suportados. Retirar o botão Configurar Equilíbrio 2.14. Respeitar escolhas individuais do OpenClaw. Testar leitura e gravação nos dois sentidos.

#### Entrega da etapa 7 · 28/12/2026

O editor usa o catálogo do [Adaptive 4934e64](https://github.com/oliveiraariel/adaptive-ai-orchestrator/commit/4934e64f9fed2e25b4c34314bd8acc44b088a14b) da [PR 104](https://github.com/oliveiraariel/adaptive-ai-orchestrator/pull/104). O Adaptive valida e grava as alterações. A seleção vale para novos projetos. As revisões anteriores continuam disponíveis para retomadas.

- Visão geral → OpenClaw → Perfis de execução. Criar, duplicar, editar, excluir e ativar. Editar o padrão protegido ou o perfil ativo cria outra versão. Para selecionar um perfil personalizado, conferir os modelos e autorizar o uso das contas.
- Três grupos com valores individuais preservados. A edição coletiva dos executores é explícita. O botão de configuração 2.14 saiu. A seleção de perfil não reinicia o Gateway nem altera o arquivo do OpenClaw ou as instruções dos agentes.
- Reabrir a janela ou usar Atualizar catálogo para obter alterações externas. Uma gravação desatualizada é recusada. Não há sincronização contínua.
- 778 testes do Adaptive, 171 Python do DevStation, 128 Rust, 97 Playwright e 3 de integração aprovados. Para rodar os testes Python com o cliente real, definir ADAPTIVE_TEST_SOURCE para a raiz da revisão acima. O protocolo foi executado em ambiente isolado. Interface em Chromium e despacho com cliente simulado, sem inferência ou homologação na VM Mint.
- Branch feat/beta-2-16-etapa-7 sobre a PR 83. Sem pacote novo.

### 8. Preparação multiagêntica

- [x] Verificar Orquestrador, Executor, Revisor e Adaptive Bridge sem duplicar agentes. Confirmar operação após fechar o DevStation.
- [x] Verificar reconhecimento das skills pelo agente correto, incluindo grill-me, grilling, grill-with-docs, project-discovery, domain-modeling, software-architecture, documentation-governance, adaptive-orchestrator-bridge e skills técnicas aplicáveis. A seleção durante o trabalho pertence ao Orquestrador e ao Adaptive.

#### Entrega da etapa 8 · 28/12/2026

Em Visão geral → OpenClaw → Verificar, o DevStation consulta agents.list e skills.status no Gateway local. A leitura comum continua resumida. A preparação e a reparação também verificam a equipe antes de concluir a integração.

- Confere IDs e diretórios sem criar novos agentes. Verifica 11 skills do Orquestrador e 9 do Executor, incluindo caminho de origem, elegibilidade, visibilidade e bloqueios. O Revisor mantém acesso somente de leitura e filtro de skills. As listas são critérios mínimos de verificação, sem impor uma sequência de trabalho.
- A política padrão orienta o Orquestrador a selecionar descoberta, entrevistas, documentação e planejamento conforme o projeto. A atualização automática alcança somente o texto gerenciado idêntico ao padrão anterior. Preserva instruções personalizadas.
- Teste local com OpenClaw 2026.12.16, Gateway real, credencial temporária e revisões fixadas. Configuração executada duas vezes em processo isolado. Após a saída desse processo, um Gateway independente reconheceu os agentes e as skills. A Bridge autenticou. Sem inferência, chamada paga ou execução de projeto. O teste não cobre fechamento da janela nativa no Mint ou reinício da sessão Linux.
- Reproduzir em ambiente de testes com a porta 18789 livre, Node, Python com dependências do Adaptive e repositórios irmãos nas revisões fixadas, usando `python3 tools/check_openclaw_team.py /caminho/para/openclaw`. O ensaio usa os índices Git dos repositórios irmãos e confere os hashes antes de iniciar o Gateway.
- 173 testes Python, 128 Rust e 97 Playwright passaram. Branch feat/beta-2-16-etapa-8 sobre a PR 84. Sem pacote novo.

### 9. Diagnóstico e reparação

- [x] Verificar versões, instalação, serviços, Gateway, integração OpenClaw–Adaptive, Control Room, GitHub, disponibilidade de modelos, perfis e capacidade de delegação.
- [x] Distinguir instalado, configurado, acessível e funcional. Informar pendências, falhas, correções possíveis e itens não testados.
- [x] Separar diagnóstico sem inferência de teste real autorizado com consumo de franquia. Conferir modelo e esforço solicitados e efetivos por agente. Indicar quando não houver evidência.

#### Entrega da etapa 9 · 28/12/2026

Visão geral → OpenClaw → Verificar abre o relatório sem inferência. A consulta inclui a conta GitHub, versões e revisões gerenciadas, configuração e atividade dos serviços, saúde do Gateway e do Control Room, autenticação da Bridge, equipe, perfil e catálogo por agente. A presença no catálogo não garante franquia, execução bem-sucedida ou delegação de um projeto.

- Verifique uma função de cada vez. Compare a escolha do Adaptive com o padrão nativo do agente. Corrija diferenças nos respectivos editores. Use Reiniciar serviços em caso de indisponibilidade e Reparar para a integração gerenciada. O diagnóstico não reinicia serviços.
- O teste opcional exige autorização a cada envio. Usa o modelo padrão do agente com o esforço da função, sem alterar a sessão do usuário. O Gateway 2026.12.16 recusou a substituição de modelo por este cliente. Se os modelos divergirem, o teste não comprova a execução da rota do Adaptive.
- O aplicativo revalida o perfil, o modelo padrão e o nível antes de enviar uma única solicitação isolada. O provedor pode cobrar e usar fallback. Após resposta incerta, não repetir automaticamente. O diagnóstico mostra os dados do recibo correspondente e não trata esforço solicitado como prova de esforço efetivo.
- Validação local com Gateway real e provedor HTTP simulado em loopback. Confirmados modelo solicitado e efetivo, sem ferramentas. O recibo não confirmou o esforço efetivo. Nenhum modelo pago, conta GitHub pessoal ou projeto real foi usado nos testes.
- 177 testes Python, 128 Rust e 98 Playwright. Compilação da interface e cargo check do cliente nativo. Branch feat/beta-2-16-etapa-9 sobre a PR 85. Sem instalador novo.

### 10. Homologação e entrega

- [ ] Atualizar documentação, executar testes automatizados e de regressão, instalar Estudos e OpenClaw em ambientes limpos e testar atualização 2.15 → 2.16, preservação de dados, reinstalação, remoção e reinício.
- [x] Registrar separadamente simulações e testes reais no Mint e Ubuntu, incluindo limitações de acesso. Verificar instalador e integridade antes de anunciar a entrega.

#### Pacote experimental · 28/12/2026

Em uma VM descartável amd64, feche a versão anterior. Extraia o ZIP e execute “Instalar Devstation Beta 2.16” ou instale somente o DEB. Confira a versão ao abrir. As versões podem coexistir.

- Testes automatizados aprovados em ambiente de desenvolvimento — Python 177, Rust 128, interface 98 e Adaptive 778. Incluem simulações. Conferidos também contrato, rotas e Gateway isolado com agentes, skills e Bridge autenticada. Sem inferência real.
- Linux Mint 22.3 e Ubuntu 24.04.3 em sistemas de arquivos isolados com dependências preparadas — APT real, instalação sem outra versão, reinstalação, remoção, expurgo, coexistência com o pacote original 2.15 e remoção da antiga. Arquivos sintéticos preservados por SHA-256. Interface aberta em Xvfb 1280 × 800. Instalador extraído conferido com --verify.
- Faltam VMs limpas com inicialização completa, instalação integral de Estudos e OpenClaw, reinício, contas reais e comparação de Oracle HR. Mantida a imagem completa como padrão.

SHA-256

```
28ed75116ee13743c106a86f1c744e0ee8f13e1a5e58ce14f25257b2baccbdb9  Devstation-Beta-2.16.deb
26d777d216162a3240a1c3c9911418e91d5c07253c5041d08502f28ce947ceab  Devstation-Beta-2.16.run
2d6a2b6da411c8a4e87e9f4c1fe7229da911571901ba8b99e16e3b7960cac8d2  Devstation-Beta-2.16.zip
```

## Planejamento separado do Adaptive e ecossistema

Estas iniciativas pertencem aos componentes responsáveis. A Beta 2.16 cobre somente as integrações descritas acima.

| ID | Iniciativa |
|---|---|
| A01 | Planejamento pelo próprio Orquestrador da sessão do projeto |
| A02 | Delegação adaptativa por complexidade e risco |
| A03 | Zero a três executores simultâneos, especialista sob demanda dentro do limite |
| A04 | Integração com subagentes nativos do OpenClaw sem duplicar agendamento |
| A05 | Seleção de skills conforme a fase |
| A06 | Entrevistas e governança documental sem repetir decisões |
| A07 | Contexto mínimo por unidade de trabalho |
| A08 | Escalonamento econômico de modelos |
| A09 | Revisão independente conforme risco |
| A10 | Limites de tentativas e prevenção de ciclos |
| A11 | Main Session para acompanhamento dos projetos autorizados |
| A12 | Identificação dos modelos efetivamente utilizados no Control Room |
| A13 | Consumo de tokens e franquia quando informado pelo provedor |
| A14 | Execução remota e futura VPS opcional |
| A15 | Comparar agente único, um executor, três executores e delegação adaptativa em qualidade, tempo, tokens e retrabalho |

Referência proposta para Equilíbrio — Orquestrador herda a sessão, executores GPT 6.1 Low, revisão GPT 6.3 Medium. Confirmar disponibilidade no ambiente. Uso de API paga exige autorização.

## Retomada

Próximo passo — validar a instalação dos dois perfis e reiniciar as VMs. Continuam pendentes os ensaios reais da etapa 5 em VMs limpas. Registrar decisões, evidências, commits, PRs, bloqueios e próxima ação neste arquivo a cada etapa ou parada segura.
