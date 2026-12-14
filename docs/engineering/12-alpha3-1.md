# Alpha 3.1 · Perfis e desinstalação

Versão experimental 0.1.0-alpha.3.1 para ensaio em VM. Consulte também [catálogo e requisitos da Alpha 3](12-alpha3.md). Antes de testar, crie um snapshot. O instalador é por usuário e mantém a versão anterior na pasta local. O atalho aponta para a versão recém-instalada. O [manifesto](../../packaging/alpha3-1/SHA256SUMS) usa chave de ensaio, sem certificação pública do distribuidor.

## Operação na janela Linux

- Em Perfil, selecione o ambiente e clique em Revisar seleção. Instalar inicia as verificações. Uma janela acompanha o processo. A barra conta etapas processadas, inclusive falhas. A autorização aparece para operações com impacto adicional, incluindo pacotes do sistema, serviços, Oracle, origem externa ou seleção incompleta. Algumas ações pessoais, como instalar apenas o VS Code, começam ao clicar em Instalar.
- Em Ferramentas, marque uma ferramenta avulsa e revise a seleção. Desinstalar mostra a origem, o alcance e eventuais impedimentos antes da confirmação. Em Perfil, Desinstalar perfil considera os vínculos persistidos, inclusive itens removidos da seleção desde a instalação. O perfil salvo permanece disponível.
- As ações de remoção exigem confirmação. O Linux pode pedir credenciais para cada alteração administrativa. Uma falha pode deixar um lote parcial. Verifique os resultados por item antes de repetir.
- A simulação foi retirada do instalador nativo. A demonstração HTML é isolada e não executa instalações.

## O que fica no disco

| Origem | Procedimento |
|---|---|
| Pacotes do sistema | O registro cobre pacotes diretos. O dpkg testa a remoção antes da autorização. Sem limpeza automática de dependências transitivas ou configurações. Pacotes essenciais, protegidos e ferramentas compartilhadas ficam preservados. |
| Flatpak do usuário | Remoção do aplicativo sem apagar dados, runtimes ou a origem Flathub. |
| Arquivos locais, projetos e repositórios | Arquivamento reversível por movimentação em ~/.local/share/ai-devstation/preservados. O arquivo origem.json indica os caminhos anteriores. Alterações de conteúdo ou metadados podem bloquear a operação. A pasta de projeto é individual por ferramenta nesta revisão. O arquivamento não libera espaço. |
| VS Code | A versão gerenciada é arquivada com os atalhos identificados. A extensão Oracle é desinstalada pelo editor. Configurações do usuário são preservadas. |
| Oracle | A conta HR criada pelo aplicativo é bloqueada, sem excluir tabelas. O contêiner gerenciado pode ser removido. O volume, a imagem e o segredo do Podman ficam para reutilização na reinstalação. Não excluir esses recursos manualmente. |
| Registros antigos e programas externos | Preservados ao remover um perfil. Em seleção individual, permitem revisão de pacotes diretos reconhecidos, Flatpak do usuário e VS Code local em estrutura identificada. Origens ambíguas e guias manuais não recebem remoção automática. |

O registro SQLite guarda vínculos, versões ou identificadores de conteúdo, destinos e resultados. Não contém senhas. Não há restauração geral do sistema nem reversão de mudanças feitas por terceiros. Não se deve presumir que programas instalados antes da 3.1 pertençam a um perfil. A proteção de uso compartilhado conhece vínculos registrados e dependências do catálogo, sem detectar todos os consumidores externos.

## Validação antes da Beta

119 testes Rust, 50 Python e 50 de interface. Os testes incluem rejeição de plano alterado, cancelamento, proteção de diretórios, registros antigos, ferramentas compartilhadas e confirmação de remoção. Os gerenciadores de pacotes, downloads, Oracle e permissões administrativas têm cobertura simulada. O ensaio com diretórios temporários verifica movimentação de arquivos reais com conteúdos de teste. Ainda faltam os ciclos reais de instalação, uso, remoção e reinstalação no Mint e no Ubuntu.

Comece por uma ferramenta avulsa ausente, como SQLite. Teste o cancelamento antes de confirmar. Instale dois perfis com ferramentas compartilhadas e remova apenas um. Verifique se o outro ainda funciona. Em Estudos, valide o acesso ao HR e os dados antes e depois da reinstalação. Preserve o snapshot até concluir.
