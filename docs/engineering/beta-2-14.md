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
