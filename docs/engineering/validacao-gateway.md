# Autenticação do Adaptive no Gateway

Correção integrada na Beta 2.11 em 22/12/2026 para instalações limpas. A Beta 2.10
permanece inalterada. A nova pasta privada é `workspace`. O caminho
`workspace-2.9` continua identificado para preservar o ambiente antigo.
A Bridge antiga não recebe o novo argumento e fica com validação pendente.
Este trabalho não migra a instalação existente.

## Decisões

O login ChatGPT dá acesso ao modelo. O Gateway local autentica o cliente
separadamente. No novo ambiente, o serviço e o lançador ativam
`ADAPTIVE_LOCAL_GATEWAY=1`. O cliente lê o arquivo privado gerenciado pelo
DevStation apenas para o endereço local previsto. Não exporte o token.
A verificação pode criar a identidade local de dispositivo do Adaptive.
A Bridge só passa quando o OpenClaw reconhece a skill e o cliente consegue
autenticar e consultar o estado do Gateway. O login atualiza a Visão geral
e só anuncia o ambiente configurado com os serviços disponíveis.

As revisões de [Adaptive](https://github.com/oliveiraariel/adaptive-ai-orchestrator/pull/97)
e [Bridge](https://github.com/oliveiraariel/ariel-agent-skills/pull/44) estão
fixadas com seus hashes de conteúdo. Se o checkout divergir, uma cópia
privada da revisão verificada é baixada sem editar o projeto do usuário.
Revalidar as referências antes do empacotamento.

## Evidências e limites

Em ambiente isolado com OpenClaw 2026.12.16, a consulta autenticada passou
pela Bridge e pelo lançador. Uma credencial inválida fez a consulta falhar.
O Control Room recebeu três eventos sintéticos pelo arquivo do Adaptive.
Passaram 140 testes Python do DevStation, dois testes de interface do
OpenClaw, 758 do Adaptive, 56 da Bridge e 81 do Control Room.

## Homologação pendente

1. Em uma VM limpa, instalar e conectar o ChatGPT. Verificar o status após reinício.
2. Rodar `adaptive-orchestrator doctor --check-gateway` e verificar
   `gateway_authenticated`. Confirmar o mesmo pela Bridge na sessão real.
3. Com autorização, executar um projeto descartável com quatro trabalhos
   independentes. Registrar sessões, tempos de sobreposição, limite de três,
   reposição e eventos correspondentes no painel.
4. Em cenário controlado, verificar recuperação, fallback e revisão em sessão
   independente, incluindo rejeição de uma entrega inválida.

A [entrega da Beta 2.11](beta-2-11.md) inclui o instalador. A inferência com conta pessoal e a homologação no Mint permanecem pendentes.
