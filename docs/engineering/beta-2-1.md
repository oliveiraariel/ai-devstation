# Beta 2.1 — boas-vindas na primeira abertura

19/12/2026 · versão interna 2.1.0-beta.1, pacote amd64 devstation-beta-2-1.

O pacote .deb é a distribuição principal. O instalador do Linux continua responsável por autorização e registro APT/dpkg. Sem alteração de permissões, launcher pessoal ou scripts no HOME. O usuário abre o Devstation pelo menu após a instalação.

- Primeira abertura da Beta 2.1 em cada perfil de armazenamento: tela centralizada com o logo existente, gradiente escuro e turquesa neon, progresso indeterminado e texto da etapa real da leitura.
- A leitura existente consulta fontes e inventário; não há percentual simulado nem espera artificial. Ao finalizar, a interface principal aparece automaticamente com o tema anterior. Falhas e timeout devolvem o usuário à visão geral, com a ação de atualizar leitura; a preferência de primeira abertura só é gravada após sucesso.
- A tela não aparece na prévia HTML; as aberturas posteriores e atualizações manuais usam o painel de leitura da visão geral. A preferência é exclusiva da versão. O armazenamento, perfis e funções anteriores permanecem compatíveis. O .run continua opcional; oferece retirada explícita da Beta 2.0.
- Não confundir a tela de boas-vindas com a janela de instalação nativa do Mint. A integração, o registro e a remoção permanecem nativos. Teste real em Mint/Ubuntu ainda necessário.

## Verificação

- Compilação frontend, binários Tauri/CLI release e pacote .deb: concluída. Binário desktop vinculado às bibliotecas locais e símbolos GLIBC até 2.39. O ambiente não tinha metadados de desenvolvimento GTK completos; foram usados os arquivos pkg-config locais para FFI sobre as bibliotecas de runtime instaladas.
- 119 testes Python e 119 testes Rust aprovados. Seis testes Playwright dirigidos aprovados, incluindo primeira leitura, persistência por versão, restauração do tema, falha sem marca de sucesso, seleção individual e instalação em lote simulada. A composição visual foi observada em Chromium com dados e IPC simulados.
- Ciclo dpkg isolado de instalar, reinstalar, remover e purgar aprovado, preservando pacote Alpha e dados do usuário; dependências forçadas apenas na raiz de teste. Integridade SHA-256 e identidade do pacote e instalador opcionais verificadas.
- Validação AppStream CLI não executada (ferramenta indisponível); testes de consistência do XML e desktop entry aprovados. Não se realizou sessão gráfica nativa Mint/Ubuntu nem transação APT autenticada real: homologação permanece pendente.
