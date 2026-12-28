# Backup do OpenClaw — preservação da Beta 2.15

28/12/2026 · Etapa 1 da [Beta 2.16](beta-2-16.md). A [referência histórica](https://github.com/oliveiraariel/ai-devstation/tree/archive/openclaw-backup-beta-2.15) foi criada no [commit original](https://github.com/oliveiraariel/ai-devstation/commit/18dccd4362df932f851ee89c4ed11de3e2d7aeaf) da release/beta-2-15. A árvore completa tem o identificador `6e4af1bb27a3261856e5fa887ae770ee1012edf2`. Usar o commit para reproduzir a versão. Não desenvolver sobre a referência de arquivo.

O arquivo histórico preserva os fontes, manifestos, arquivos de dependências fixadas, testes e documentação do repositório. Dados pessoais, cópias do usuário, segredos, serviços externos, pacotes de terceiros e instaladores distribuídos separadamente ficam fora deste registro. A retirada da funcionalidade começa na etapa 2.

## Incidente aberto e limite de confiança

Na Beta 2.15 com OpenClaw 2026.12.16, uma conversa de teste excluída não reapareceu depois da restauração local de uma cópia marcada como íntegra. Não há comprovação da causa, do conteúdo original do arquivo ou de falha equivalente na nuvem. Verificar separadamente captura, restauração, indexação e exibição. Integridade do arquivo não comprova recuperação das mensagens.

## Componentes a revisar

Consulte os procedimentos originais da [2.13](beta-2-13.md), [2.14](beta-2-14.md) e [2.15](beta-2-15.md). O inventário inclui pontos de integração compartilhados. Não remover arquivos compartilhados inteiros na etapa 2.

- [desktop/src-tauri/src/cloud_backup_archive.py](https://github.com/oliveiraariel/ai-devstation/blob/18dccd4362df932f851ee89c4ed11de3e2d7aeaf/desktop/src-tauri/src/cloud_backup_archive.py)
- [desktop/src-tauri/src/cloud_backup_bridge.py](https://github.com/oliveiraariel/ai-devstation/blob/18dccd4362df932f851ee89c4ed11de3e2d7aeaf/desktop/src-tauri/src/cloud_backup_bridge.py)
- [desktop/src-tauri/src/cloud_backup_crypto.py](https://github.com/oliveiraariel/ai-devstation/blob/18dccd4362df932f851ee89c4ed11de3e2d7aeaf/desktop/src-tauri/src/cloud_backup_crypto.py)
- [desktop/src-tauri/src/cloud_backup_github.py](https://github.com/oliveiraariel/ai-devstation/blob/18dccd4362df932f851ee89c4ed11de3e2d7aeaf/desktop/src-tauri/src/cloud_backup_github.py)
- [desktop/src-tauri/src/cloud_backup_policy.py](https://github.com/oliveiraariel/ai-devstation/blob/18dccd4362df932f851ee89c4ed11de3e2d7aeaf/desktop/src-tauri/src/cloud_backup_policy.py)
- [desktop/src-tauri/src/cloud_backup_service.py](https://github.com/oliveiraariel/ai-devstation/blob/18dccd4362df932f851ee89c4ed11de3e2d7aeaf/desktop/src-tauri/src/cloud_backup_service.py)
- [desktop/src-tauri/src/local_backup.py](https://github.com/oliveiraariel/ai-devstation/blob/18dccd4362df932f851ee89c4ed11de3e2d7aeaf/desktop/src-tauri/src/local_backup.py)
- [desktop/src-tauri/src/main.rs](https://github.com/oliveiraariel/ai-devstation/blob/18dccd4362df932f851ee89c4ed11de3e2d7aeaf/desktop/src-tauri/src/main.rs)
- [desktop/src-tauri/src/workspace.py](https://github.com/oliveiraariel/ai-devstation/blob/18dccd4362df932f851ee89c4ed11de3e2d7aeaf/desktop/src-tauri/src/workspace.py)
- [desktop/src/cloud-backup.tsx](https://github.com/oliveiraariel/ai-devstation/blob/18dccd4362df932f851ee89c4ed11de3e2d7aeaf/desktop/src/cloud-backup.tsx)
- [desktop/src/recovery-projects.tsx](https://github.com/oliveiraariel/ai-devstation/blob/18dccd4362df932f851ee89c4ed11de3e2d7aeaf/desktop/src/recovery-projects.tsx)
- [desktop/src/recovery.tsx](https://github.com/oliveiraariel/ai-devstation/blob/18dccd4362df932f851ee89c4ed11de3e2d7aeaf/desktop/src/recovery.tsx)
- [desktop/src/workspace.tsx](https://github.com/oliveiraariel/ai-devstation/blob/18dccd4362df932f851ee89c4ed11de3e2d7aeaf/desktop/src/workspace.tsx)
- [desktop/tests/ui.spec.ts](https://github.com/oliveiraariel/ai-devstation/blob/18dccd4362df932f851ee89c4ed11de3e2d7aeaf/desktop/tests/ui.spec.ts)
- [tests/test_cloud_backup_archive.py](https://github.com/oliveiraariel/ai-devstation/blob/18dccd4362df932f851ee89c4ed11de3e2d7aeaf/tests/test_cloud_backup_archive.py)
- [tests/test_cloud_backup_bridge.py](https://github.com/oliveiraariel/ai-devstation/blob/18dccd4362df932f851ee89c4ed11de3e2d7aeaf/tests/test_cloud_backup_bridge.py)
- [tests/test_cloud_backup_crypto.py](https://github.com/oliveiraariel/ai-devstation/blob/18dccd4362df932f851ee89c4ed11de3e2d7aeaf/tests/test_cloud_backup_crypto.py)
- [tests/test_cloud_backup_github.py](https://github.com/oliveiraariel/ai-devstation/blob/18dccd4362df932f851ee89c4ed11de3e2d7aeaf/tests/test_cloud_backup_github.py)
- [tests/test_cloud_backup_policy.py](https://github.com/oliveiraariel/ai-devstation/blob/18dccd4362df932f851ee89c4ed11de3e2d7aeaf/tests/test_cloud_backup_policy.py)
- [tests/test_cloud_backup_service.py](https://github.com/oliveiraariel/ai-devstation/blob/18dccd4362df932f851ee89c4ed11de3e2d7aeaf/tests/test_cloud_backup_service.py)
- [tests/test_cloud_recovery.py](https://github.com/oliveiraariel/ai-devstation/blob/18dccd4362df932f851ee89c4ed11de3e2d7aeaf/tests/test_cloud_recovery.py)
- [tests/test_local_backup.py](https://github.com/oliveiraariel/ai-devstation/blob/18dccd4362df932f851ee89c4ed11de3e2d7aeaf/tests/test_local_backup.py)
- [tools/check_cloud_migration.py](https://github.com/oliveiraariel/ai-devstation/blob/18dccd4362df932f851ee89c4ed11de3e2d7aeaf/tools/check_cloud_migration.py)

## Dependências e dados

- Ambiente original de teste em Linux x86_64, Python 3.11+, Node.js 24, Rust estável, Cargo, npm, Tauri, GTK 3 e WebKitGTK 4.1. Consultar os manifestos e pré-requisitos de compilação da 2.13.
- Cópias locais pelo CLI OpenClaw, perfil gerenciado e Gateway. Estado em `~/.openclaw`, cópias em `~/DevStation-Backups` com inventário e `openclaw.tar.gz`. As cópias locais podem conter conversas e credenciais em claro. Não enviá-las ao repositório do código.
- Nuvem com GnuPG, GitHub CLI autenticado, repositório privado e releases. Guardar a senha separadamente. Projetos externos inventariados podem exigir recuperação independente.
- Agenda opcional com desktop instalado, systemd do usuário, libsecret-tools e cofre desbloqueado. Conferir o acionamento por `--cloud-due` quando tratar agendas existentes.

## Procedimento de reativação futura

1. Em máquina descartável, com usuário e dados sintéticos, recuperar a árvore original a partir de um clone do projeto.

```bash
git fetch origin archive/openclaw-backup-beta-2.15
git worktree add --detach ../devstation-backup-215 18dccd4362df932f851ee89c4ed11de3e2d7aeaf
cd ../devstation-backup-215
git rev-parse HEAD
git rev-parse 'HEAD^{tree}'
```

2. Comparar os dois valores com o commit e a árvore acima. Recriar dependências pelas versões registradas e revisar compatibilidade e segurança antes de executar. Para reproduzir a restauração local, manter usuário, diretório pessoal e versão do OpenClaw iguais aos da cópia de teste.
3. Executar na raiz com as dependências de teste instaladas.

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
python3 tools/check_cloud_migration.py
cargo test --locked
(cd desktop && npm ci && npm test)
```

4. Criar uma conversa descartável do Orquestrador com marcador único e pedido para não responder. Registrar identificador e confirmar persistência após reabrir. Criar cópia manual e conferir o identificador e o texto em extração isolada, inclusive no SQLite ou formato legado aplicável. Não prosseguir se faltarem dados. Preservar a sessão principal.
5. Excluir somente a conversa descartável. Restaurar a cópia correta, reiniciar e conferir no armazenamento, na lista de sessões e na conversa aberta. Validar histórico e continuidade. Repetir com envio criptografado, download e recuperação em outra VM usando apenas conta de teste autorizada. Documentar resultados e falhas sem dados sensíveis.
6. Para reintegrar, criar branch da versão corrente e portar seletivamente recursos, testes e integrações. Rever compatibilidade de formatos, migração, agendamento, retenção e reversão. Não substituir a versão atual pela árvore antiga. Condicionar a reativação à correção comprovada do incidente e à decisão do responsável.

Nesta etapa foi verificada a preservação das fontes. Os testes de reativação acima permanecem futuros.
