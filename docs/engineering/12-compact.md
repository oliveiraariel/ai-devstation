# Alpha 1.1 · Ajustes para a tela do laboratório

Etapa 13 em andamento. No Mint 22.3 Cinnamon instalado no VirtualBox, o operador confirmou abertura da Alpha 1 e conferiu a presença dos sete comandos no terminal. A consulta do VS Code apresentou a versão 1.150.0 (250 MiB). O resultado do salvamento ainda precisa ser confirmado. A versão apresentada para Python no canal externo difere da candidata do APT.

## Teste da interface

1. Concluir ou cancelar qualquer teste anterior e fechar a aplicação. Usar o procedimento da [Alpha 1](12-alpha.md), substituindo o arquivo por `ai-devstation_0.1.0-alpha.1.1_amd64.deb` e as referências de assinatura pelos [arquivos desta revisão](../../packaging/alpha1-1/). A chave é experimental e exclusiva desta compilação. O APT deve propor atualizar o pacote existente.
2. Em 1280 × 800, selecionar apenas VS Code. Conferir a ferramenta e a ação principal a 100%. Na revisão, a faixa inferior mantém as ações disponíveis durante a rolagem em altura normal.
3. Na janela de instalação, a simulação começa recolhida. A consulta real e a confirmação continuam separadas. Em AI-DevStation.txt, preservar as duas primeiras linhas, digitar OK na terceira linha e salvar em até três minutos. A instrução antiga sobre a segunda linha estava incorreta.
4. Na simulação, alternar Manual, Automático e Histórico. Somente a opção exibida deve ficar destacada. A cópia do histórico é um exercício em memória. O histórico de operações reais continua em Visão geral.
5. Ajustar o zoom pelo cabeçalho da tela e dos diálogos, Ctrl com a roda ou Ctrl com + e -. Conferir a persistência ao reabrir, inclusive com tema claro. Clicar no percentual ou usar Ctrl + 0 para retornar a 100%. O intervalo vai de 70% a 200%. Conteúdo longo ou muito ampliado continua rolável para evitar cortes.

Esta revisão não altera o executor do VS Code nem amplia o catálogo de instalações reais. Permanecem pendentes os ensaios nos ambientes-alvo e os itens de atalhos e visualização do catálogo.

Regressão local em Debian 13 amd64 com 118 testes Rust, 23 Python e 43 Playwright aprovados. A suíte usa respostas simuladas no teste da oferta do editor. A cópia de teste de propriedade local passou por instalação, reinstalação e remoção em raiz temporária, com dependências ignoradas no dpkg. Verificação visual do zoom na janela Tauri via Xvfb.
