# Devstation Beta 2.7 · Progresso das atualizações e instalações

20/12/2026 · 2.7.0-beta.1 · Linux amd64

## Diagnóstico

Na Beta 2.6, o mesmo canal Tauri era enviado para a revisão inicial, a nova revisão após a atualização dos índices e a execução. Cada invocação encerra seu canal. O resultado final chegava pela resposta do comando, mas os eventos seguintes podiam se perder. O VS Code usava um canal próprio, por isso seu download aparecia mesmo quando o passo seguinte parecia parado. A leitura dos índices também era feita sem transmitir progresso e o executor atribuía o lote inteiro ao primeiro item.

## Correção

Cada invocação recebe um canal novo. A janela acompanha os índices, a conferência do plano, a autorização e o processamento APT. Uma barra separada informa o avanço da etapa do lote. O APT pode informar apenas o percentual geral do download. Ao identificar um pacote, a tela indica seu nome e destaca a ferramenta correspondente. O contador de itens continua separado desse percentual. A verificação de versões e os resultados individuais foram mantidos.

A autorização do Linux continua separada entre atualização dos índices e aplicação do plano conferido. Não se guarda a senha nem se ignora uma recusa. Mensagens brutas de repositórios não são enviadas para a interface.

## Validação

Passaram 119 testes Rust e 128 Python. Um repositório local de teste e uma raiz dpkg temporária permitiram instalar um pacote inerte 1.0 e atualizá-lo para 2.0 com APT real. O leitor do Devstation reconheceu os eventos de download, preparação, instalação e configuração. Passaram os 75 cenários de interface. A interface foi exercitada em Chromium com ponte Tauri simulada, incluindo canais de uso único, atualização na Visão geral e a sequência de índices, VS Code e Git no perfil Estudos.

Compilação amd64 concluída com metadados locais de vinculação das bibliotecas do ambiente. Verificados a identidade e a integridade do instalador, os lançadores e o ciclo dpkg isolado de instalação, reinstalação, remoção e expurgo. Pendentes a validação AppStream com appstreamcli e a homologação gráfica no Mint com WebKitGTK, autenticação e perfil completo reais.

Extraia Devstation-Beta-2.7.zip no Linux e abra Instalar Devstation Beta 2.7. Feche a versão anterior antes do teste.

SHA-256 do ZIP

`8c09a314bbce9d5e1b10966c6f0835ff39d47deffa3f68ce2550380d7644b617`
