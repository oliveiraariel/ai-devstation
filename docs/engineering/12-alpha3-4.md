# Alpha 3.4 · SQL Developer Desktop

O perfil Estudos inclui o aplicativo Oracle SQL Developer Desktop 26.2 e a extensão do VS Code. Ambos podem acessar o mesmo banco Oracle Free. Para quem já tem a Alpha 3.3 com o HR ativo, selecionar apenas **Ferramentas → Oracle SQL Developer Desktop** também inclui OpenJDK 17 e bsdtar. A instalação do DevStation é por usuário. Pacotes APT exigem autorização do Linux.

O instalador baixa o [RPM oficial](https://www.oracle.com/database/sqldeveloper/technologies/download/) por HTTPS, compara o SHA-1 publicado pela Oracle e extrai em pasta temporária com bsdtar. Não executa scripts de instalação do RPM. Cria a entrada Oracle SQL Developer no menu. A remoção gerenciada arquiva arquivos intactos. Instalações fora da pasta gerenciada não são substituídas. Rever [suporte do fabricante](https://www.oracle.com/tools/sqldeveloper/support.html) antes de abril de 2027.

## Teste em máquina virtual

1. Abra o aplicativo pelo menu do Mint, com o banco local em execução. Se solicitado, informe o caminho do Java em `/usr/lib/jvm/java-17-openjdk-amd64`.
2. Adicione a conexão básica Estudos HR com usuário HR, host 127.0.0.1, porta 1521 e nome de serviço FREEPDB1. A senha gerada localmente fica na terceira linha de `~/.local/share/ai-devstation/oracle-hr.txt`. Mantenha esse arquivo privado.
3. Teste a conexão e consulte `SELECT COUNT(*) FROM employees;`. Na base inicial, espere 107. O inventário verifica a conta aberta e as sete tabelas de um contêiner ativo do DevStation, sem exigir que os dados dos exercícios continuem inalterados.
4. Repita a leitura e revise o perfil. Confirme que o HR ativo é reconhecido sem pedir novo download do banco.

A conexão inicial é manual. A abertura do aplicativo, a compatibilidade do pacote real no Mint e o acesso ao HR pela interface ainda precisam de homologação. Testes locais com pacote e banco simulados, CLI, interface web e instalador do DevStation. Assinatura experimental com chave temporária.
