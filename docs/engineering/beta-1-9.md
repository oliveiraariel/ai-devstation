# Beta 1.9 · Assistente nativo e leitura inicial

19/12/2026 · Base: `8fb4470a25f49cfebb56ee76bde326149012ca42` (Beta 1.8 + pendências). Versão interna `1.9.0-beta.1`, pacote `devstation-beta-1-9` amd64.

## Alterações

1. Assistente GTK na sessão do usuário, distribuído junto com o `.deb` nativo num ZIP. O APT faz a instalação, apresenta logs e solicita autenticação. Nenhuma instalação pessoal paralela.
2. Concluir e Abrir Devstation após confirmação de instalação por dpkg; fechamento impedido durante o processamento.
3. Atalho opcional (padrão ativo) para esta versão, no diretório XDG Desktop, vinculado à entrada do pacote. Não sobrescreve arquivos alheios; a remoção gráfica retira somente o link reconhecido. Remoção diretamente pelo APT pode deixar link inativo; nenhum script root escreve no HOME.
4. Entrada Desinstalar Devstation (Beta 1.9) no menu e em Preferências. Fechar esta versão antes de confirmar; trava do executor e verificação da remoção exclusiva. O APT preserva dados, ferramentas e demais versões.
5. Consentimento da seleção e avisos Oracle antes da preparação APT; segue automaticamente após autenticação para um plano normal. Não exige tique adicional. Operações de manutenção/remoção, alertas e alterações relevantes ainda podem exigir revisão. A validação exata da revisão do plano permanece no executor. Rodapé com status e ação em fluxo normal.
6. Visão Geral: painel destacado, etapas de fontes e inventário, indicador indeterminado (não há porcentagem real por ferramenta), instrução para aguardar, ocultação da tabela vazia até finalizar. Tema existente preservado.

## Testes e limites

A versão permanece experimental. Não foi executada numa sessão Mint/Cinnamon descartável neste ambiente. O teste de integração APT real, autorização Polkit, ícone do Nemo, abertura do SQL Developer e consulta HR dependem de homologação na VM. O assistente pode ser iniciado por `python3 "Instalar Devstation Beta 1.9"` na pasta extraída. O .deb isolado permanece utilizável pelo gerenciador nativo, sem criar atalho pessoal. Validação AppStream completa indisponível no executor; metadados confrontados por testes Python. Não substituir a Beta 1.8.

- Build TypeScript/Vite e binários Rust release concluídos; CLI e byte checks do pacote verificados. O ambiente tinha bibliotecas GTK/WebKit de runtime, usadas para linkagem (sem SDK completo).
- 115 testes Python aprovados. Ciclo dpkg isolado de instalação, reinstalação, remoção e purge aprovado, com preservação de arquivos do usuário e registro Alpha de teste. Não equivale a ciclo APT real.
- Rust: 119 testes aprovados. Playwright: navegador auxiliar Chromium usado para testes simulados de leitura inicial, migração Oracle, preparação APT e perfil Estudos. Cinco testes selecionados aprovados, incluindo continuidade automática após consentimento, falha e nova tentativa APT, migração Oracle, fila Estudos e leitura inicial. Homologação gráfica nativa no Mint permanece pendente.
- Integridade: [SHA256SUMS](../../packaging/beta-1-9/SHA256SUMS).
