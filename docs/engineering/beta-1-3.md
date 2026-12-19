# AI DevStation Beta 1.3

15/12/2026 · Linux x86_64 · 1.3.0-beta.1 · [SHA-256](../../packaging/beta-1-3/SHA256SUMS)

## Atualização da Beta 1.2

Feche a versão anterior, extraia o ZIP e execute **Instalar AI DevStation Beta 1.3** com a conta comum. Use o Linux instalado na VM. Em sessões Live com boot=casper ou boot=live aparece um aviso de que as alterações podem ser temporárias.

A aparência Windows 98 é o padrão de instalações novas e substitui o antigo padrão Terminal na primeira abertura. Os demais estilos salvos são mantidos. Os sete estilos estão em Preferências. A lista usa linhas mais baixas. Arraste a barra de título da instalação para mover e o canto inferior direito para dimensionar.

Durante uma operação, use o X da janela de instalação ou Esc. Continuar em segundo plano mantém o plano original enquanto você navega. Clique na faixa inferior para restaurar a janela. Mantenha o aplicativo aberto. Parar instalação aguarda a ferramenta atual ou a transação APT completa. Não há reversão do que já foi instalado.

## Repetição do teste

Selecione Estudos novamente e revise o plano. A primeira instalação com pacotes APT ausentes oferece atualizar os índices antes de calcular o lote. Uma atualização bem-sucedida é reutilizada por até seis horas. Depois da autorização, confira os itens já disponíveis, os que falharam e os que dependem de outros. Não é preciso remover o banco.

A extensão Oracle depende do VS Code. O editor pode consultar a Microsoft por HTTPS mesmo sem curl, mantendo as verificações de assinatura e integridade. A falha do editor aparece no resultado do lote. O HR depende do Oracle Free e do Podman. As capturas da Beta 1.2 não registraram os erros internos dessas duas etapas.

## Oracle HR

Somente para laboratório local isolado com dados fictícios. A conta hr tem senha pública hr. A carga exige o contêiner gerenciado e porta vinculada a 127.0.0.1. Os [dois scripts oficiais](https://github.com/oracle-samples/db-sample-schemas/tree/main/human_resources) acompanham a aplicação com licença MIT e verificação SHA-256. Antes da carga, o aplicativo aguarda o serviço FREEPDB1 e testa o login. O teste da carga nova verifica as sete tabelas e 107 funcionários. Uma segunda tentativa pode aproveitar o arquivo privado esperado e uma conta vazia. O instalador preserva esquemas parcialmente preenchidos para evitar perder exercícios.

Para conferir, use **Abrir Oracle HR** na Visão geral. Na planilha da conexão hr, execute com Ctrl+Enter

```sql
SELECT COUNT(*) FROM employees;
```

## Alcance dos testes

Simulação APT dos cinco perfis em base Ubuntu 24.04 isolada, testes automatizados do executor e da janela, atualização de instalação pessoal com dados de teste e abertura gráfica virtual. Continua pendente o teste integral em Mint com downloads reais da Microsoft e execução do Oracle em Podman.
