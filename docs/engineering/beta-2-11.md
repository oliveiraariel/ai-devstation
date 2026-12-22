# Devstation Beta 2.11

22/12/2026 · Versão interna `2.11.0-beta.1` · Pacote `devstation-beta-2-11` para amd64.

## Instalação limpa no Linux Mint

Extraia `Devstation-Beta-2.11.zip` no Mint e execute **Instalar Devstation Beta 2.11**. Também é possível instalar diretamente o arquivo .deb. Escolha apenas um método. Selecione **OpenClaw + Multiagentes**, confirme o plano e conecte sua conta pelo assistente oficial do ChatGPT. O Devstation verifica a conta nos dois agentes. Use **Verificar** para conferir os serviços após o login.

A instalação usa `~/.local/share/ai-devstation/workspace`. O pacote preserva instalações anteriores. Ele não migra automaticamente a pasta workspace-2.9 ou a Bridge antiga. Para reproduzir o teste, use uma VM limpa. Não abra duas versões ao mesmo tempo.

## Correções integradas

- [Adaptive #97](https://github.com/oliveiraariel/adaptive-ai-orchestrator/pull/97) lê o arquivo privado do Gateway local e fornece o diagnóstico autenticado. A versão do motor permanece 0.5.0.
- [Skills #44](https://github.com/oliveiraariel/ariel-agent-skills/pull/44) oferece a consulta pela Bridge sem iniciar trabalho. Os exemplos usam o executor e o teto de três.
- [Devstation #55](https://github.com/oliveiraariel/ai-devstation/pull/55) configura o serviço e o lançador, verifica a autenticação pela Bridge e atualiza a Visão geral após o login. O instalador confere os hashes das revisões privadas de execução e preserva o conteúdo dos projetos do usuário.

O perfil Equilíbrio mantém GPT-6.3 Astra, chat em Médio, planejamento interno e execução comum em Baixo. O especialista ocupa uma das três vagas. Recuperação especializada, execução direta pelo coordenador e revisão final usam Médio.

## Conferência após instalar

No terminal, execute `adaptive-orchestrator doctor --check-gateway`. O campo `gateway_authenticated` deve ser verdadeiro. O modo gerenciado dispensa exportar ou copiar o token. O diagnóstico pode criar a identidade local de dispositivo. A conexão com o Gateway e a autenticação da conta ChatGPT são verificações distintas.

No chat do OpenClaw, solicite a verificação abaixo.

> Consulte a skill adaptive-orchestrator-bridge. Execute scripts/invoke.py --check-gateway pelo caminho da skill. Confirme o resultado gateway_authenticated, a versão do Adaptive, os papéis e o perfil. Não revele credenciais, não altere configurações nem inicie projetos.

Consulte [validação da integração](validacao-gateway.md) para os testes de autenticação, eventos e homologação. A validação com conta pessoal, três execuções reais simultâneas, reposição, recuperação, fallback e revisão independente continua pendente na VM.

## Validação da entrega

Compilados o aplicativo gráfico e a CLI para Linux amd64. Passaram 119 testes Rust, 140 Python e 77 de interface com Chromium. Os dois serviços passaram pelo systemd-analyze. Em diretório de usuário temporário, a instalação das revisões integradas confirmou o perfil persistente e a conexão autenticada da Bridge e do lançador com OpenClaw 2026.12.16. O teste usou um ambiente Python isolado com acesso aos pacotes do sistema.

O pacote passou pela validação de metadados AppStream, arquivos desktop, manifesto, extração do ZIP, conferência do instalador e ciclo de instalação, reinstalação, remoção e purge em base dpkg isolada, com dependências não instaladas nessa base. Os arquivos de usuário e o pacote de teste anterior foram preservados. Ainda falta o teste com APT e sessão gráfica no Mint limpo.

## SHA-256

```
3bc3deeae09069fae2d779d2bae676fec2346132cbbe63f52fc8a6190a37e63e  Devstation-Beta-2.11.deb
ecad8dbfde8d9202e8a88941b492fb2e03a0344aaa38a2c50844b291c1f7e65d  Devstation-Beta-2.11.run
ef2fd266c12b5207b05ed8c45d11130812ff783bb28fc7076c068937a61b3ca7  Devstation-Beta-2.11.zip
```
