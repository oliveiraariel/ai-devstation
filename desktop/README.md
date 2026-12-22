# Devstation · Prévia da interface

**Beta 2.11** · O catálogo de planejamento contém 145 opções, cinco perfis e seis estilos visíveis. A prévia HTML só prepara seleções. A janela Linux instalada executa operações e exibe [dois históricos](../docs/engineering/dados-2-9.md). Consulte o [guia atual](../docs/engineering/13.md). As referências a lotes anteriores documentam sua evolução.

Esta prévia permite preparar uma seleção sem modificar pacotes. Consulte [perfis e catálogo](../docs/engineering/11-1-perfis.md) para conhecer as 137 opções da revisão inicial, os seis estilos, a persistência local e os limites da integração.

## Abrir no navegador

Use Rust com Cargo, Node.js 24 e npm. A partir da raiz do repositório, execute sem sudo.

```sh
cd desktop
npm ci
npm run preview
xdg-open AI-DevStation.html
```

O arquivo HTML gerado inclui os scripts, a fonte, os ícones e os dados necessários para uso offline. A primeira construção requer acesso aos registros de pacotes ou caches preparados. O HTML é uma demonstração local e não tem acesso ao executor.

## Abrir com Tauri

Em um ambiente de desenvolvimento Linux com as bibliotecas de desenvolvimento do GTK 3, WebKitGTK 4.1 e dependências do Tauri 2 instaladas, execute em desktop após npm ci.

```sh
npm run build
cargo run --locked --manifest-path src-tauri/Cargo.toml
```

A geração do ícone, a resolução dos perfis e a compilação da interface devem preceder a construção da janela. O aplicativo não depende de servidor HTTP. O empacotamento para distribuição permanece desativado.

## Interação

- Selecione um indicador para filtrar. Expanda a ferramenta para conferir origem, versões e diagnóstico. No HTML, use Ver leitura gravada para alternar entre situações fictícias e dados do teste Debian.
- A janela Linux usa curl para consultar automaticamente sete [fontes HTTPS](../docs/engineering/11.md) quando há rede. Sem acesso externo a comparação APT local continua disponível conforme os metadados do sistema.

- A Visão geral abre primeiro. Na janela Linux, Atualizar leitura executa o inventário como usuário comum. No HTML, a amostra fixa permite testar o painel sem acesso à máquina. Escolher perfil abre Preparação.
- Para conferir a mesma projeção no terminal, execute `cargo run --locked --example overview` na raiz. Não é necessário usar sudo.

- Use Tab e Enter para navegar. As setas alternam o perfil quando o grupo está em foco.
- Use Ctrl + K para encontrar uma página ou ferramenta do catálogo. Esc fecha o diálogo.
- Em Ferramentas, filtre por nome ou finalidade. O filtro não muda a seleção.
- Em Plano de instalação, confira itens diretos e dependências. Concluir revisão libera uma simulação da instalação sem modificar o computador.
- As preferências permitem alternar o estilo, o tema e o idioma. O painel lateral recolhe no desktop e vira um menu em telas estreitas.

## Verificação

```sh
npx playwright install chromium
npm test
```

Para usar um Chromium compatível já instalado, defina CHROMIUM_PATH com o caminho absoluto do executável e execute npm test. A suíte intercepta os arquivos locais de dist e também abre o HTML por file. A [ata do lote](../docs/engineering/11.md) registra os limites dos ensaios.

## Catálogo gráfico · 11.3

Abra **Ferramentas** para começar com a seleção avulsa vazia. Marque VS Code e revise. Apenas o editor deve aparecer. Volte e alterne para **Ajustar perfil** para trabalhar com a seleção de Preparação. A alternância mantém as listas separadas durante a sessão. Salvar um perfil é uma ação explícita.

Filtre por categoria ou inventário e pesquise pelo nome. Os cartões mostram requisitos e quem os incluiu. O HTML usa dados de demonstração. A janela nativa lê sete ferramentas. As 137 opções servem para planejar, sem autorização administrativa na interface.

## Roteiro interativo · 11.4

Escolha um perfil ou uma ferramenta avulsa, revise a seleção e conclua a revisão. **Iniciar instalação e configuração de ambiente** abre a simulação. Em Manual, avance uma etapa por vez. Em Automático, inicie e use Pausar e Retomar. Mudar de modo mantém a etapa e aguarda novo comando.

Experimente Laravel para conferir a ordem PHP → Composer → escolha simulada da pasta → Laravel. Com GitHub CLI ou OpenClaw, o roteiro pede uma confirmação de login simulada. Nenhuma senha é solicitada. Fechar descarta o progresso simulado e preserva o plano.

## Diagnóstico e recuperação · 11.5

Selecione VS Code e inicie a simulação. Em Manual, avance uma vez até o cartão VS Code. Use **Simular falha** para experimentar três situações.

- **Rede indisponível** permite simular a reconexão antes de repetir a etapa pendente.
- **Interrupção após confirmação** repete apenas a verificação e segue para a etapa seguinte.
- **Resultado incerto** bloqueia o avanço. Feche o roteiro para voltar ao plano.

Em **Histórico**, crie uma cópia, teste a rejeição de uma cópia corrompida e restaure a cópia válida com confirmação. Expanda o histórico restaurado para comparar as listas. A simulação usa apenas memória. Fechar o roteiro descarta as cópias. Os últimos 300 eventos ficam disponíveis até recarregar ou fechar a aplicação.

## Conferir a seleção no terminal · 11.6

Abra Plano de instalação e expanda **Consultar roteiro no terminal**. Clique no campo para selecionar o comando e copie. Se o binário desta revisão estiver no PATH, use o comando como exibido. Para executar a partir do código, na raiz do repositório substitua o primeiro termo `ai-devstation` por `cargo run --locked --`.

O comando reproduz os itens diretos, inclusive alterações temporárias, sem copiar nomes pessoais ou descrições dos perfis. O terminal recalcula os requisitos. Para consultar perfis originais, use `roadmap --profile` com `essential`, `adaptive`, `back` ou `front`. Para ferramentas avulsas, repita `--item`. Combine com `--lang en`, `--lang pt-BR` ou `--json`.

A consulta roadmap é local. Os quatro perfis e as 137 opções de planejamento são independentes das permissões mais restritas de preview e maintenance. O HTML não executa comandos.

## Histórico real · Etapa 13

Na janela Linux, abra **Visão geral → Consultar histórico local**. A leitura usa o diário do executor em XDG_STATE_HOME/ai-devstation ou, na ausência dessa variável, ~/.local/state/ai-devstation. O diário pode estar vazio. O painel mostra até 50 resumos e não executa manutenção no banco. A versão HTML continua sem acesso ao SQLite. Consulte a [ata de homologação](../docs/engineering/12.md).

## Cenário B · Operação real experimental

No aplicativo Linux, selecione apenas VS Code, conclua a revisão e escolha Consultar instalação real. Esta consulta não instala o editor. A etapa seguinte exige confirmação. Consulte o [procedimento e os limites](../docs/engineering/12-editor.md) antes de usar uma estação descartável. Os demais itens e todo o HTML continuam em simulação.
