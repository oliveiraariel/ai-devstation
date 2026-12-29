# Beta 2.19 · Recuperação do Oracle HR

29/12/2026 · Base Beta 2.18 (9445dc3). Reteste da #100 com 10 de 11 itens concluídos e erro hr_storage. O motivo interno ainda é desconhecido.

1. Distinguir consulta inválida de ausência de espaço elegível no FREEPDB1. Preferir USERS ou padrão permanente online de usuário. Na ausência, provisionar espaço dedicado limitado no volume gerenciado, sem substituir arquivos ou alterar o padrão do banco.
2. Testar retomada, falha segura, mensagens e preservação de contas. Compilar e validar pacote.
3. Aceite em Mint com Oracle real Lite e completo deve confirmar login HR, 107 funcionários, persistência após reinício e nova execução sem perda de dados.

Próxima ação prevista é implementar a etapa 1. Fora deste reparo ficam #109 e #110. Não considerar simulação como homologação.
