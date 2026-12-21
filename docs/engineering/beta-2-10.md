# Devstation Beta 2.10

21/12/2026 · Fontes experimentais sobre a revisão 1cb9b3b da Beta 2.9.

O perfil completo verifica o conteúdo da revisão dc4bd7ea63ad4ef659440ba8e46ffb4f7be3a9e9 do Adaptive, exige a versão 0.5.0 e instala o comando em `~/.local/bin/adaptive-orchestrator`. Um comando externo preexistente interrompe a instalação. A pasta interna workspace-2.9 continua em uso para preservar as unidades do usuário. O comando respeita a seleção explícita do perfil e reconhece o arquivo da instalação Equilíbrio quando presente. Uma instalação nova continua exigindo seleção de perfil e configuração dos agentes.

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

## Validação

Testes Python em ambiente isolado, com ícone renderizado a partir do SVG e dados de perfis gerados dos catálogos JSON para os testes. Migração local com os dois pacotes Python reais e resposta simulada do OpenClaw. Compilação Rust e Tauri, testes gráficos, artefatos nativos, execução de modelos e homologação no Mint pendentes.
