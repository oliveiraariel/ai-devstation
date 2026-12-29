# DevStation Beta 2.18 — plano de correções

29/12/2026 · Proposta aguardando aprovação. Base [Beta 2.17](https://github.com/oliveiraariel/ai-devstation/commit/b5a20f996b73f362dd5bdfd824fc7500044d7064). Seis ocorrências abertas. Nenhuma alteração funcional nesta revisão.

## 1. Recuperar o Oracle HR no Lite (#100)

Reproduzir o erro em instalação nova e parcial. Confirmar a edição efetiva, capturar o código Oracle sem credenciais e localizar a falha entre abertura do banco, seleção do serviço, criação da conta, permissões, carga do esquema e conexão. A causa ainda é desconhecida. Corrigir a etapa identificada e permitir nova tentativa preservando dados e edição.

Aceite — abrir o SQL Developer pelo atalho, conectar como HR e validar SELECT COUNT(*) FROM employees com os dados de exemplo. Repetir após reiniciar a VM. Verificar também a edição completa. Registrar separadamente a verificação pendente do OpenJDK, sem presumir relação causal.

## 2. Tornar explícita a escolha do Oracle (#98)

Exibir o seletor junto ao perfil Estudos antes de Revisar seleção, sem valor padrão. Oferecer Completo + HR, Lite + HR e apenas SQL Developer. Manter a escolha ao navegar entre perfil e plano. Ao clicar em Instalar sem escolha, exibir aviso e focar o campo antes de qualquer download, pedido de senha ou alteração. Testar os três planos e os demais perfis.

## 3. Remover as duas janelas JavaScript (#97 e #102)

Na atualização individual ou em lote, mostrar os efeitos na tela antes da ação e eliminar o segundo aceite genérico. Para OpenClaw + Multiagentes, incluir no plano uma caixa inicialmente desmarcada sobre processos locais, ferramentas, skills e início automático dos serviços. Sem aceite, orientar no painel e impedir a concessão. Com aceite, prosseguir sem nova pergunta. Testar ambos os fluxos e preservar alertas de exceção.

## 4. Simplificar a autenticação (#99)

Verificar como o Polkit localiza a mensagem da sessão APT. Testar português e inglês, inclusive com idioma do sistema diferente. Manter a senha exclusivamente no diálogo nativo. Se o agente controlar o texto, explicar a finalidade no painel existente antes da solicitação. Registrar a limitação observada.

## 5. Fixar a barra inferior (#101)

Reservar espaço para as ações no rodapé da área principal. Testar rolagem até o último item, listas curtas e longas, redimensionamento e foco por teclado. Nenhum conteúdo deve aparecer abaixo da barra. Conferir também o seletor e a autorização nos sete temas em 1280 × 800 e 1440 × 900, com atenção ao Windows 98.

## 6. Regressão e entrega

Após autorização, versionar de forma consistente como 2.18.0-beta.1. Registrar evidências por etapa. Executar testes Python, Rust, interface e integração. Validar em Mint e Ubuntu, incluindo reinício, coexistência com 2.17, instalação, reinstalação e remoção. Distinguir simulações de testes reais. Sem conexão HR comprovada no Lite, manter #100 aberta e identificar a homologação pendente. Atualizar documentação, conferir ZIP, DEB e SHA-256 antes da entrega.

Fora do escopo — novos perfis, troca automática de edição e remoção de autenticação administrativa. Próxima ação após aprovação — iniciar a reprodução da falha da etapa 1.
