# Beta 1.8 · Pendências para a próxima versão

19/12/2026 · Testes práticos em máquina virtual Linux Mint/Cinnamon descartável.

**Estado: pausado, aguardando autorização do responsável.** Registro de melhorias e dos resultados relatados durante os testes da [Beta 1.8](beta-1-8.md). Não representa implementação de alterações, aceite de fase, homologação ou geração de uma nova versão. A numeração prevista para a próxima entrega é Beta 1.9, a confirmar na retomada.

Referência de software: [release/beta-1-8 — commit 9b00ec9](https://github.com/oliveiraariel/ai-devstation/commit/9b00ec94ad3766e1d11861373384f05acf6ca866). Segue o procedimento histórico adotado em [Beta 1.5 · Pendências](beta-1-5-pendencias.md).

## Ocorrências e propostas

### 1 · Experiência gráfica do instalador

- [ ] Recuperar uma experiência de instalação gráfica clara e integrada à identidade visual do Devstation, semelhante à que era oferecida nas Betas anteriores. Na Beta 1.8, a abertura do .deb transfere a interface de instalação ao instalador de pacotes do Linux Mint.
- [ ] Avaliar uma solução simples que preserve o .deb nativo e o registro obrigatório no APT/dpkg. Não voltar à instalação pessoal ZIP não cadastrada no sistema, nem modificar o gerenciador de pacotes do Mint para impor uma interface.
- [ ] Identificar claramente produto, versão, início, progresso, sucesso, falhas e solicitação de autorização. Evitar duplicar instalação, gerar registros paralelos ou ocultar erros.

### 2 · Encerramento da instalação

- [ ] Após a instalação bem-sucedida, o usuário relatou que a janela permanece aberta e não dispõe de botão explícito para encerrá-la, restando somente o X da janela.
- [ ] No fluxo gráfico sob controle do Devstation, incluir botão claro **Concluir** ou **Fechar**, disponível após finalizar; avaliar opção de abrir o Devstation já instalado. Quando utilizar o instalador nativo de terceiros, esclarecer o limite de controle da sua interface e avaliar uma alternativa gráfica compatível com o pacote nativo.
- [ ] Verificar que o encerramento não interrompe uma instalação em curso nem sinaliza sucesso antes da confirmação do APT/dpkg.

### 3 · Atalho do Devstation na área de trabalho

- [ ] Restaurar a criação simples e confiável do atalho do próprio Devstation na área de trabalho do usuário, com o nome e a versão corretos (por exemplo, Devstation (Beta 1.9)), ícone e destino válidos.
- [ ] Avaliar criação na sessão do usuário, com preferência/consentimento adequado e diretório XDG Desktop; não executar scripts de manutenção do pacote como root para escrever no HOME, não criar autostart, não sobrescrever atalhos alheios, nem deixar atalhos obsoletos.
- [ ] Definir e testar uma estratégia segura de reconciliação e remoção dos atalhos gerenciados, sem excluir projetos, preferências, dados, ferramentas ou outras versões. Manter também a entrada nativa do menu.
- [ ] Distinguir o atalho do próprio Devstation da política de atalhos das ferramentas do catálogo, já tratada nas [pendências da Beta 1.5](beta-1-5-pendencias.md).

## Resultados dos testes relatados pelo responsável

| Teste | Resultado observado |
|---|---|
| Instalação da Beta 1.8 em Mint VM | Concluída; aplicativo aberto com sucesso. |
| Interface do instalador | Tela das versões anteriores não apareceu; janela de instalação permaneceu aberta após conclusão, sem botão explícito de fechamento. |
| Atalho na área de trabalho | Não foi criado. |
| Atualizações encontradas ao abrir o programa | 7 atualizações pendentes. |
| Aplicação das atualizações | As 7 foram instaladas corretamente, segundo o responsável. Evidência prática positiva para a preparação/atualização APT; nomes das ferramentas e logs não informados. |
| Instalação do perfil Estudos | Próximo teste anunciado pelo responsável; resultado ainda não informado. |
| Visibilidade e desinstalação pelo Gerenciador de Aplicativos do Mint | Aguardar confirmação em teste real. |

Preservar a correção da preparação APT da Beta 1.7, a identidade exclusiva e o registro nativo da Beta 1.8, a desinstalação segura, e a política de atalhos essenciais das ferramentas. Não interpretar o sucesso das sete atualizações como homologação de todo o catálogo ou de todas as combinações da matriz.

## Retomada

- Ler [STATUS.md](../../STATUS.md), [AGENTS.md](../../AGENTS.md), [CONTINUIDADE.md](../CONTINUIDADE.md), esta lista e os registros das versões anteriores; reconciliar pendências antigas ainda não resolvidas com os novos resultados.
- Aguardar os resultados do teste do perfil Estudos e eventuais novas observações. Acrescentá-los a este documento sem apagar registros anteriores.
- Após autorização explícita, elaborar plano de correção e implementar em uma nova versão, mantendo o histórico GitHub e os testes da versão já publicada.
- Testar instalação limpa em Mint VM, abertura, conclusão/fechamento, atalho, registro APT, atualização, reinstalação e desinstalação; verificar também os alvos previstos na matriz. Preservar a simplicidade e a experiência gráfica.
