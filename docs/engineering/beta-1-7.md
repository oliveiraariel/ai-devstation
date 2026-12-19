# AI DevStation Beta 1.7 · Preparação APT obrigatória (19/12/2026)

Versão interna: `1.7.0-beta.1` · Base: Beta 1.6 original, preservada em `release/beta-1-6`.

A correção anteriormente apresentada como fontes corrigidos da 1.6 passa a constituir uma nova versão. Estado: fontes completos versionados; distribuição compilada, assinatura e homologação pendentes.

## Defeito encontrado
O fluxo de atualização/reinstalação entrava em maintenance() antes da verificação needs_refresh(). Além disso, needs_refresh() só considerava pacotes APT ainda ausentes e reutilizava uma marca de até seis horas, sem preparar cada nova operação. Uma atualização parcial dos índices permitia continuar usando dados locais potencialmente obsoletos.

## Correção
- Antes de montar o plano de instalação APT (quando há pacotes ausentes), atualização ou reinstalação APT (quando há pacotes nativos instalados), solicitar automaticamente o refresh dos índices com o mecanismo existente de autorização. Inclui nomes alternativos de pacotes como Firefox e Python da distribuição.
- Não reutilizar a marca de uma operação anterior para pular essa preparação inicial. Invalidá-la antes de começar uma nova sincronização e registrar sucesso somente se apt-get --error-on=any update retornar zero.
- Não continuar um plano APT após falha completa ou parcial. Informar a causa e permitir reavaliar a operação. Não executar apt upgrade, full-upgrade, mudanças de repositório ou instalação de pacotes não autorizada.
- Depois do sucesso, montar novamente o plano usando os candidatos atuais. A confirmação das mudanças de pacotes permanece separada e a revisão existente é revalidada ao aplicar.
- Inventário isolado, remoção e manutenção sem pacotes APT não exigem refresh do APT. Não exigir permissão administrativa só para abrir a aplicação.

## Evidências e limites
110 testes Python executados e aprovados, incluindo regressões de instalação, manutenção de pacotes existentes, nomes alternativos, falha parcial e revalidação após sincronização. O teste de interface correspondente foi adaptado, mas não executado nesta sessão. Não havia toolchain Rust/Cargo neste ambiente para recriar o binário Tauri. Não houve teste real no Mint nem instalação de uma nova versão.

## Aceite da próxima compilação
1. Abrir o DevStation em Linux Mint 22.3 com índices antigos (VM descartável).
2. Escolher atualização de pacotes existentes (por exemplo ca-certificates, curl, Firefox, Python 3 da distribuição, wget e zip).
3. Observar o refresh APT antes do plano e confirmar que os candidatos são recalculados.
4. Autorizar somente o plano revisto e conferir as versões ao final. Repetir após simular falha de rede/índice; verificar que não há aplicação após falha de refresh.
5. Testar uma nova instalação APT e uma operação somente Flatpak. Confirmar que esta última não exige autenticação APT.

## Controle de versões

As Betas 1.3 a 1.6 foram recuperadas dos ZIPs originais, em commits sucessivos após a 1.2, com verificação de todos os blobs. Nenhuma versão anterior foi sobrescrita. A Beta 1.7 inaugura o registro consolidado em [CHANGELOG.md](../../CHANGELOG.md) e as regras obrigatórias de [AGENTS.md](../../AGENTS.md). Não há checksum de instalador 1.7 porque o instalador ainda não foi compilado.
