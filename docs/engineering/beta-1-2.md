# AI DevStation Beta 1.2

15/12/2026 · Linux x86_64 · 1.2.0-beta.1 · [SHA-256](../../packaging/beta-1-2/SHA256SUMS)

## Laboratório local

Use apenas em VM de estudos isolada. A senha hr é pública e previsível. Mantenha o banco restrito a 127.0.0.1 e não use dados sensíveis. A conta administrativa conserva a senha independente.

Feche o SQL Developer e instale a Beta 1.2 sobre a 1.1. Na Visão geral, clique em **Abrir Oracle HR**. O instalador por si só não altera o banco. O assistente verifica a porta do contêiner gerenciado, testa a credencial gerada anteriormente e as sete tabelas e altera a senha da própria conta HR em FREEPDB1. O novo login precisa funcionar antes de substituir o arquivo local. A troca não recria o esquema e não modifica políticas de senha. Credenciais personalizadas ficam preservadas.

Abra a conexão **hr** com usuário **hr** e senha **hr**. A conexão antiga compatível é renomeada e perde a senha salva obsoleta. Se necessário, importe `~/.local/share/ai-devstation/hr.json`. Se já houver outra conexão chamada hr, renomeie a outra antes de tentar de novo. Em caso de interrupção durante a troca, feche o cliente e use o mesmo botão para verificar a credencial vigente.

## Testes

Atualização local do pacote 1.1 para 1.2 com arquivos de teste, instalação gráfica virtual e simulações da troca, recuperação, conflito de nomes e restrição de porta. Validação pelo Oracle real pendente.
