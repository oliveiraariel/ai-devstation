# DevStation Beta 2.16 — Plano de trabalho

28/12/2026 · Etapas 1 a 4 concluídas. Etapas 5 a 10 pendentes. Base [Beta 2.15](https://github.com/oliveiraariel/ai-devstation/commit/18dccd4362df932f851ee89c4ed11de3e2d7aeaf) · [PR 78](https://github.com/oliveiraariel/ai-devstation/pull/78).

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

- [ ] Comparar Oracle Free Lite e completo em tempo, download e recursos. Medir separadamente inicialização e preparação do HR. Melhorar progresso da instalação.
- [ ] Testar HR, SQL, PL/SQL, views, procedures, functions, triggers e persistência após reabertura e reinicialização. Só adotar Lite como padrão se compatível. Manter opção completa e somente SQL Developer.
- [x] Encerrar relato ORA-01017. O usuário confirmou erro de maiúsculas na senha. Sem regressão demonstrada.

### 6. Contrato dos perfis do Adaptive

- [ ] Auditar a versão instalada e consolidar o Adaptive como fonte oficial. Expor capacidades, campos e validações por interface estável. Preservar perfis existentes.
- [ ] Compatibilizar a estrutura routes-v1 de oito papéis com a proposta de Orquestrador, Executor e Revisor. Permitir herdar modelo e esforço da sessão quando suportado. Validar migração antes de eliminar duplicações.

### 7. Editor gráfico

- [ ] Consultar, criar, editar, duplicar, remover e selecionar perfil padrão diretamente pelo Adaptive. Validar antes de salvar e refletir mudanças externas.
- [ ] Exibir apenas campos suportados. Retirar o botão Configurar Equilíbrio 2.14. Respeitar escolhas individuais do OpenClaw. Testar leitura e gravação nos dois sentidos.

### 8. Preparação multiagêntica

- [ ] Verificar Orquestrador, Executor, Revisor e Adaptive Bridge sem duplicar agentes. Confirmar operação após fechar o DevStation.
- [ ] Verificar reconhecimento das skills pelo agente correto, incluindo grill-me, grilling, grill-with-docs, project-discovery, domain-modeling, software-architecture, documentation-governance, adaptive-orchestrator-bridge e skills técnicas aplicáveis. A seleção durante o trabalho pertence ao Orquestrador e ao Adaptive.

### 9. Diagnóstico e reparação

- [ ] Verificar versões, instalação, serviços, Gateway, integração OpenClaw–Adaptive, Control Room, GitHub, disponibilidade de modelos, perfis e capacidade de delegação.
- [ ] Distinguir instalado, configurado, acessível e funcional. Informar pendências, falhas, correções possíveis e itens não testados.
- [ ] Separar diagnóstico sem inferência de teste real autorizado com consumo de franquia. Conferir modelo e esforço solicitados e efetivos por agente. Indicar quando não houver evidência.

### 10. Homologação e entrega

- [ ] Atualizar documentação, executar testes automatizados e de regressão, instalar Estudos e OpenClaw em ambientes limpos e testar atualização 2.15 → 2.16, preservação de dados, reinstalação, remoção e reinício.
- [ ] Registrar separadamente simulações e testes reais no Mint e Ubuntu, incluindo limitações de acesso. Verificar instalador e integridade antes de anunciar a entrega.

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

Próximo passo após autorização — iniciar a etapa 5. Registrar decisões, evidências, commits, PRs, bloqueios e próxima ação neste arquivo a cada etapa ou parada segura.
