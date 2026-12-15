# AI DevStation Beta 1.1

15/12/2026 · Linux x86_64 · 1.1.0-beta.1 · [SHA-256](../../packaging/beta-1-1/SHA256SUMS) · [Auditoria anterior](beta-1-0.md)

## Conexão de estudos

Feche o SQL Developer e a DevStation. Extraia o ZIP e execute **Instalar AI DevStation Beta 1.1** na conta que instalou o perfil Estudos. Não é preciso reinstalar o banco.

Na Visão geral, use **Abrir Oracle HR**. O assistente inicia o contêiner gerenciado quando parado, confere a porta, a conta, a autenticação e as sete tabelas em FREEPDB1. A quantidade de registros pode mudar durante exercícios. A operação não recria o usuário nem apaga tabelas.

Expanda **Oracle Conexões → HR - DevStation → Tabelas**. Use **Ver senha HR** na Visão geral quando o cliente pedir a senha. A janela local exibe o valor mascarado e fecha após 90 segundos. A senha não vai para o JSON, o histórico ou a interface web.

A integração com o perfil 26.2 depende do formato interno do cliente. O assistente grava uma cópia privada antes de acrescentar uma conexão a um JSON existente. Preserva arquivos desconhecidos e recusa conflitos de nome. Se a conexão não aparecer, clique com o botão direito em Oracle Conexões, escolha Importar conexões e abra `~/.local/share/ai-devstation/HR-DevStation.json` usando Ctrl+L. Para cadastrar manualmente, escolha Básico, usuário HR, host 127.0.0.1, porta 1521 e nome de serviço FREEPDB1. Teste antes de salvar.

- [Oracle SQL Developer Desktop](https://www.oracle.com/database/sqldeveloper/technologies/download/)
- [Conexões no SQL Developer 26.2](https://docs.oracle.com/en/database/oracle/sql-developer/26.2/rptug/sql-developer-concepts-usage.html)
- [Esquema de exemplo HR](https://github.com/oracle-samples/db-sample-schemas/tree/main/human_resources)

## Atalhos

Em Preferências, **Criar atalhos na área de trabalho** vem ativado. A escolha vale para os próximos lotes. Para itens já gerenciados, reaplique o perfil para criar os atalhos elegíveis. Desmarcar mantém os existentes. A desinstalação tenta remover apenas o atalho correspondente e preserva atalhos modificados.

Aplicativos gráficos abrem pelo lançador. Utilitários de linha de comando abrem uma sessão interativa ou mostram ajuda e mantêm o terminal aberto. Serviços usam cliente ou ajuda quando disponível. Bibliotecas, extensões e esquemas sem executável próprio não recebem atalho. A pasta é a definida pelo XDG. No Cinnamon pode ser preciso permitir a execução do lançador.

## Validação

119 testes Rust, 93 Python e 63 de interface. ZIP conferido e executado em sessão gráfica virtual. Cancelamento, atualização de 1.0 com arquivos de teste, reinstalação e remoção do pacote em raiz isolada. Respostas do Podman e SQL simuladas. Permanecem pendentes a abertura real da conexão pelo cliente 26.2 e o comportamento dos ícones na sessão Mint Cinnamon.
