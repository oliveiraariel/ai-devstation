# Devstation Beta 2.12

22/12/2026 · devstation-beta-2-12 · 2.12.0~beta.1 · amd64

## Instalação limpa

Use um usuário novo ou VM limpa do Mint. Extraia Devstation-Beta-2.12.zip e execute **Instalar Devstation Beta 2.12**. O DEB separado é uma alternativa. Selecione OpenClaw + Multiagentes, aplique a instalação e conecte a conta ChatGPT. É preciso acesso às fontes e dependências durante a instalação. A Beta 2.12 preserva as configurações de usuários anteriores. Instalar o DEB por cima de um perfil 2.10 ou 2.11 não migra o ambiente. O instalador recusa substituir unidades, políticas, lançadores e snapshots divergentes.

## Comparação da auditoria

Na Beta 2.10 o diagnóstico encontrou uma variável de token ausente e deixou a autenticação sem comprovação. Na Beta 2.11 as duas verificações autenticadas passaram pelo arquivo privado. A segunda auditoria examinou 30 itens, dez a mais que a primeira. Não há evidência de dez regressões. A separação entre código de desenvolvimento e runtime já existia. Os testes de inferência e recuperação continuavam pendentes.

## Alterações

- [Adaptive #98](https://github.com/oliveiraariel/adaptive-ai-orchestrator/pull/98) mantém a versão 0.5.0 na revisão f4d5e90b41f745219ed0aaface69d955263176f6. No Equilíbrio, o teto serial funciona com checkpoint e retomada. Falhas reconhecidas de infraestrutura suspendem a execução antes da recuperação por qualidade. O limite de três inclui o especialista e vale por orquestração. Projetos distintos podem somar mais de três.
- [Bridge #45](https://github.com/oliveiraariel/ariel-agent-skills/pull/45) na revisão 5e329382a8d92044c5f243f44cb07d35bfef91b3 alinha os exemplos, o perfil persistente e a consulta autenticada. O PATH é normalizado nos processos gerenciados sem editar arquivos do shell pessoal.
- O perfil instala cópias verificadas apenas no diretório gerenciado. A opção de obter repositórios separadamente continua disponível. Os projetos do usuário são preservados.
- O coordenador main usa Médio no chat e Baixo no planejamento. executor trabalha em Baixo. reviewer opera em Médio após as entregas, com a ferramenta read, sem elevação ou delegação. O controlador confere a identificação da resposta e publica o resultado. A política de ferramentas não constitui isolamento de sistema operacional. Os trabalhadores continuam compartilhando a árvore do projeto e devem declarar escopos de escrita separados.
- A inicialização permanece vinculada à sessão do usuário. O pacote não ativa linger e não promete execução após logout.

## Testes

Passaram 762 testes do Adaptive, 56 da Bridge, 81 do Control Room, 142 testes Python e 119 Rust do Devstation e 77 testes Playwright. Foram validadas 25 skills. O teste integrado de execução serial usou CLI e Control Room reais, com respostas de inferência simuladas, conferindo revisão, checkpoint, limite restaurado e sessão encerrada.

Em diretório pessoal temporário, a preparação obteve as três revisões por espelhos Git locais e conferiu os hashes sem criar Projetos. O OpenClaw 2026.12.16 aceitou a configuração. O Gateway local respondeu às duas consultas autenticadas do Adaptive e da Bridge. O ambiente de teste restringiu um socket Unix do catálogo de modelos com EPERM. A autenticação de uma conta pessoal e a inferência real ficam para a VM.

O pacote passou pela validação AppStream, ciclo dpkg isolado de instalação, reinstalação, remoção e expurgo, verificação do instalador e integridade ZIP. A interface nativa do Mint, o login, os serviços systemd reais após reinicialização e o comportamento das ferramentas do Codex com a conta conectada continuam pendentes de homologação.

## Conferência na VM

Depois do login, use Verificar. Rode `adaptive-orchestrator doctor --check-gateway` e confira `gateway_authenticated`. No chat, peça a verificação da Bridge sem imprimir credenciais. Autorize em seguida um projeto descartável com quatro unidades independentes. Confira uma única admissão, até três trabalhos simultâneos, reposição, eventos no Control Room e revisão final independente com acesso somente de leitura. Registre o resultado após reiniciar a VM. Falhas provocadas e retomadas devem ser testadas em projeto descartável.

## SHA-256

```text
9240d41d55db31b9a1017700129286f2c338c5a8b89f461515a287eb0bad07a2  Devstation-Beta-2.12.deb
cf55eddcbb9b67747886f40f3095b1e07fdff6ca15beeec05b9b7fb4c62dd718  Devstation-Beta-2.12.run
aafe51da3cd58403bae37ef10ebdfa3eef450c58eeb9b8826123aa240a8f2727  Devstation-Beta-2.12.zip
```
