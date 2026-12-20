# Beta 2.3 · 20/12/2026

Versão experimental 2.3.0-beta.1 · Linux amd64 · devstation-beta-2-3

O assistente do ZIP grava uma cópia executável da entrada do menu com ícone PNG absoluto e solicita confiança ao ambiente gráfico. Preserva atalhos particulares e reconhece a Beta 2.2 para remoção opcional. A instalação direta do .deb não cria arquivos no diretório pessoal.

A confirmação das atualizações comuns vem antes da autenticação. A revisão é mantida em migrações Oracle, reinstalação, remoção e alertas especiais. O executor ainda confere a revisão do plano. A janela mostra tempo decorrido, orientação sobre esperas, resultado e Fechar. Resultados pendentes ficam separados do sucesso integral. Uma verificação avulsa do VS Code existente pode repetir o teste de gravação.

O plano de remoção retorna rows e revision. A interface acessava length de changes e packages ausentes. Agora normaliza esses campos, lista os itens durante a consulta e permite cancelar ou confirmar após a análise. No primeiro uso do SQL Developer em um sistema limpo, escolha Não na importação de preferências.

## Verificação e pendências

- 119 testes Rust e 120 Python passaram. Playwright em Chromium com integração nativa simulada teve 67 de 72 na primeira rodada. Os cinco casos corrigidos passaram em reexecuções, incluindo ajustes às expectativas de seleção, zoom e atalhos. Passou também o cenário novo com verificação pendente.
- Build de produção, verificação do instalador extraído, integridade SHA-256 e ciclo dpkg isolado com dependências ignoradas. ZIP 925d2cf705e9f0771ccd998b7315ac3ef5e9ecd07dae7f9eda19f6de6d1a8e96.
- Sem validação AppStream neste ambiente. Homologação pendente no Mint e Ubuntu, incluindo ícone no Nemo, APT real, autenticação e ciclo Estudos com Oracle. Para atualizar a lista no Mint, feche e reabra o Gerenciador de Aplicativos e atualize o cache dos pacotes.
