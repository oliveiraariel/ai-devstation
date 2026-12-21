# Devstation Beta 2.10

21/12/2026 · Fontes experimentais sobre a revisão 1cb9b3b da Beta 2.9.

O perfil completo verifica o conteúdo da revisão dc4bd7ea63ad4ef659440ba8e46ffb4f7be3a9e9 do Adaptive, exige a versão 0.5.0 e instala o comando em `~/.local/bin/adaptive-orchestrator`. Um comando externo preexistente interrompe a instalação. A pasta interna workspace-2.9 continua em uso para preservar as unidades do usuário. O comando respeita a seleção explícita do perfil e reconhece o arquivo da instalação Equilíbrio quando presente. A revisão 2 (2.10.0-beta.2, base 55a83fb) acrescenta a configuração do Equilíbrio à instalação limpa.

## Instalação no Mint limpo

Extraia Devstation-Beta-2.10.zip no Linux e execute Instalar Devstation Beta 2.10. Abra o Devstation, escolha OpenClaw + Multiagentes e autorize a instalação completa. Mantenha a conexão à internet. O Linux pode pedir autenticação para instalar pacotes. Aguarde a conclusão e clique em Conectar com ChatGPT. Use a página oficial e aguarde a validação na janela do Devstation. Em seguida clique em Abrir ambiente.

O perfil completo instala OpenClaw 2026.12.16 e solicita o plugin oficial Codex compatível. A instalação configura os agentes main e executor com diretórios distintos e políticas AGENTS.md. O agente principal é o responsável pelo login. O executor usa o mecanismo de herança do OpenClaw. O Gateway lê somente a referência ao perfil OAuth pelo arquivo privado equilibrio.env. O Devstation só conclui o vínculo após localizar um único perfil OAuth OpenAI válido e o modelo disponível nos dois catálogos. O serviço do Gateway reinicia para carregar a referência. A confirmação pode levar alguns minutos. Em caso de demora, use Verificar na Visão geral.

O chat usa GPT-6.3 Astra Médio. O planejamento interno e os executores comuns usam Baixo. O Adaptive admite até três execuções simultâneas por orquestração, incluindo o especialista. Recuperação, fallback direto e revisão final usam Médio. O fluxo não cria um projeto ou envia uma tarefa de teste no login. A autenticação e as cotas dependem da conta. O perfil completo é necessário para automatizar a preparação. Configurações externas e instruções preexistentes incompatíveis são preservadas.

## Migração opcional da Beta 2.9 com Equilíbrio

Feche o Devstation e encerre as tarefas em execução. Execute na raiz destas fontes, sem sudo, com ~/.local/bin no PATH.

```sh
python3 -I tools/migrate_adaptive.py
python3 -I tools/migrate_adaptive.py --aplicar
adaptive-orchestrator --version
adaptive-orchestrator execution-profile default
adaptive-orchestrator agent-roles default
```

A primeira chamada verifica os diretórios e prepara uma cópia temporária. A segunda atualiza o checkout limpo em ~/Projetos/adaptive-ai-orchestrator por avanço direto e substitui a cópia privada 0.4.0. O histórico Git é preservado. A revisão privada usa o ambiente virtual da instalação existente em ~/Projetos/adaptive-equilibrio-0.5.0. Mantenha essa pasta e as configurações do Gateway. Não são solicitadas credenciais.

O utilitário pressupõe ambientes Python dedicados. A remoção inclui todo o ambiente antigo, caches e metadados gerados. Se a validação da CLI falhar, a cópia privada anterior é restaurada. O avanço do checkout permanece. Após sucesso não há backup da 0.4.0. Um diretório .adaptive-migration-in-progress indica interrupção e exige inspeção antes de continuar. O Devstation 2.9 instalado ainda espera o resumo antigo no reparo ou na reinstalação do perfil. Evite essas operações até atualizar o aplicativo. A migração não substitui o binário do Devstation.

## Validação da revisão 2

Passaram 119 testes Rust, 138 Python e 76 Playwright. O empacotamento nativo passou por validação AppStream, manifesto, extração e conferência do instalador, instalação, reinstalação, remoção e expurgo com dpkg isolado. Testes com OpenClaw 2026.12.16 e Adaptive 0.5.0 em diretório temporário validaram a configuração, o agente padrão main, o executor, os papéis, a seleção persistente e a elegibilidade da Bridge. O systemd-analyze verificou as unidades.

O ambiente de compilação bloqueou a abertura do socket local do broker durante a instalação do plugin Codex. A execução do plugin no Mint, login pessoal, inicialização dos serviços na sessão gráfica e orquestração com modelos reais ainda precisam de validação. As verificações pós-login usaram respostas simuladas.

## SHA-256 dos artefatos gerados

```
9362931fbc001aee016498b101dd2e6cdb4b216f4e2e84ba5c7f5a6c40590b93  Devstation-Beta-2.10.deb
e3398ac923ddb1530bd445d5b16bc47412840af6c51a779de53c95d781a83adf  Devstation-Beta-2.10.run
56ad627a2cb34061c9e696b42ca952693cca4fa433347bf45891d0263a484ecf  Devstation-Beta-2.10.zip
```
