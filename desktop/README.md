# AI DevStation · Prévia da interface

Esta entrega permite experimentar a preparação de um perfil sem modificar pacotes. A interface lê uma projeção do catálogo embutido que o Rust resolve durante a construção. Seleção e revisão duram até fechar a janela. Apenas tema, idioma e tamanho do menu são preferências persistentes.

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

- Use Tab e Enter para navegar. As setas alternam o perfil quando o grupo está em foco.
- Use Ctrl + K para encontrar uma página ou ferramenta do perfil atual. Esc fecha o diálogo.
- Em Ferramentas, filtre por nome ou finalidade. O filtro não muda a seleção.
- Em Revisão, confira itens diretos e dependências. Concluir revisão confirma somente a leitura da prévia.
- As preferências permitem alternar o tema e o idioma. O painel lateral recolhe no desktop e vira um menu em telas estreitas.

## Verificação

```sh
npx playwright install chromium
npm test
```

Para usar um Chromium compatível já instalado, defina CHROMIUM_PATH com o caminho absoluto do executável e execute npm test. A suíte intercepta os arquivos locais de dist e também abre o HTML por file. A [ata do lote](../docs/engineering/11.md) registra os limites dos ensaios.
