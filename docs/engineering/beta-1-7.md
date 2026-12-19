# AI DevStation Beta 1.7 · Preparação APT obrigatória (19/12/2026)

Versão interna: `1.7.0-beta.1` · Base: Beta 1.6 original, preservada em `release/beta-1-6`.

A correção anteriormente apresentada como fontes corrigidos da 1.6 passa a constituir uma nova versão. Estado inicial: fontes completos versionados; compilação pendente. Estado atualizado: instalador experimental compilado e verificado; homologação e assinatura pública pendentes.

## Defeito encontrado
O fluxo de atualização/reinstalação entrava em maintenance() antes da verificação needs_refresh(). Além disso, needs_refresh() só considerava pacotes APT ainda ausentes e reutilizava uma marca de até seis horas, sem preparar cada nova operação. Uma atualização parcial dos índices permitia continuar usando dados locais potencialmente obsoletos.

## Correção
- Antes de montar o plano de instalação APT (quando há pacotes ausentes), atualização ou reinstalação APT (quando há pacotes nativos instalados), solicitar automaticamente o refresh dos índices com o mecanismo existente de autorização. Inclui nomes alternativos de pacotes como Firefox e Python da distribuição.
- Não reutilizar a marca de uma operação anterior para pular essa preparação inicial. Invalidá-la antes de começar uma nova sincronização e registrar sucesso somente se apt-get --error-on=any update retornar zero.
- Não continuar um plano APT após falha completa ou parcial. Informar a causa e permitir reavaliar a operação. Não executar apt upgrade, full-upgrade, mudanças de repositório ou instalação de pacotes não autorizada.
- Depois do sucesso, montar novamente o plano usando os candidatos atuais. A confirmação das mudanças de pacotes permanece separada e a revisão existente é revalidada ao aplicar.
- Inventário isolado, remoção e manutenção sem pacotes APT não exigem refresh do APT. Não exigir permissão administrativa só para abrir a aplicação.

## Evidências e limites
110 testes Python executados e aprovados, incluindo regressões de instalação, manutenção de pacotes existentes, nomes alternativos, falha parcial e revalidação após sincronização. O teste de interface correspondente foi adaptado, mas não executado nesta sessão. No ambiente de preparação inicial não havia toolchain Rust/Cargo. A compilação foi posteriormente realizada em GitHub Actions (ver registro abaixo). Não houve teste real no Mint.

## Aceite da próxima compilação
1. Abrir o DevStation em Linux Mint 22.3 com índices antigos (VM descartável).
2. Escolher atualização de pacotes existentes (por exemplo ca-certificates, curl, Firefox, Python 3 da distribuição, wget e zip).
3. Observar o refresh APT antes do plano e confirmar que os candidatos são recalculados.
4. Autorizar somente o plano revisto e conferir as versões ao final. Repetir após simular falha de rede/índice; verificar que não há aplicação após falha de refresh.
5. Testar uma nova instalação APT e uma operação somente Flatpak. Confirmar que esta última não exige autenticação APT.

## Controle de versões

As Betas 1.3 a 1.6 foram recuperadas dos ZIPs originais, em commits sucessivos após a 1.2, com verificação de todos os blobs. Nenhuma versão anterior foi sobrescrita. A Beta 1.7 inaugura o registro consolidado em [CHANGELOG.md](../../CHANGELOG.md) e as regras obrigatórias de [AGENTS.md](../../AGENTS.md). O checksum do instalador está registrado em [SHA256SUMS](../../packaging/beta-1-7/SHA256SUMS).

## Entrega compilada — 19/12/2026

- Commit de software imutável: [0866b47](https://github.com/oliveiraariel/ai-devstation/commit/0866b4711bbd06b5a36c41452ab18504d561aba3), versão interna `1.7.0-beta.1`.
- Build em branch dedicada `build/beta-1-7`, checkout explícito do commit acima. [Primeira execução](https://github.com/oliveiraariel/ai-devstation/actions/runs/50488645160): 110 testes Python aprovados; nove testes Rust de ajustes de ambiente falharam por interferência de configuração global do runner (incluindo /snap/bin). [Segunda execução](https://github.com/oliveiraariel/ai-devstation/actions/runs/50488851462): isolamento dos diretórios environment.d por namespace de montagem durante os testes, sem modificar o software; 110 Python e 119 Rust aprovados, compilação TypeScript/Vite/Tauri e CLI concluídas, pacote Debian e instalador pessoal gerados.
- Artefato do workflow: [AI-DevStation-Beta-1.7](https://github.com/oliveiraariel/ai-devstation/actions/runs/50488851462/artifacts/17310750214) (retenção temporária do Actions). O ZIP instalável foi baixado, verificado contra SHA-256 do workflow e checksum interno dos 7 arquivos, e guardado para entrega ao operador. CLI local confirmou `ai-devstation 1.7.0-beta.1`. Arquivo de instalação: `AI-DevStation-Beta-1.7.zip`, 5.447.113 bytes, SHA-256 `7da9762fcff9e8a13f2340e2e3d7136f94ce4c5dd4a1a076db5f99e04619995e`.
- Teste gráfico na máquina do operador, Playwright, instalação real completa e homologação permanecem pendentes. O checksum é de integridade, não assinatura. Não houve modificação dos fontes de software da branch de versão.
