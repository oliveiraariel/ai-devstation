# Beta 2.4 · Desinstalação de perfis e ferramentas

20/12/2026 · 2.4.0-beta.1 · Linux amd64

Na Beta 2.3 o caminho de busca do dpkg não incluía /usr/sbin e /sbin. O ensaio de remoção com o caminho antigo saiu com código 2 por falta de ldconfig e start-stop-daemon. A Beta 2.4 usa caminhos de sistema na verificação e identifica recusas da simulação.

O perfil mantém a ordem inversa das dependências, os programas preexistentes e os compartilhados. A seleção individual avisa sobre consumidores registrados e permite prosseguir. Permanecem as proteções a pacotes essenciais, dependências reais do Linux e falhas de remoção no mesmo lote.

Alterações na árvore do SQL Developer podiam manter o aplicativo e, em cadeia, Java e bsdtar. O executor permite arquivar a árvore modificada nas localizações registradas, confere o lançador e revalida a assinatura revista antes de mover. O arquivo fica em ~/.local/share/ai-devstation/preservados. O volume do Oracle é preservado. A conclusão separa remoções, arquivos, contas desativadas, preservações e falhas e orienta clicar em Fechar.

## Testes e limites

O teste dpkg instala pacotes mínimos de teste em raiz temporária, simula e aplica a remoção pelo executor com comandos redirecionados para essa raiz. Git, venv, OpenJDK 17, bsdtar e Podman saem e Python 3 permanece. A ordem HR, banco e Podman foi conferida nas seis permutações com execução simulada. Ensaios de arquivos reais verificam preservação de alterações e recusa de revisão desatualizada.

Build de produção, verificação do ZIP extraído e ciclo dpkg isolado do Devstation. Homologação pendente no Mint com os pacotes reais, autenticação, Oracle e APT. AppStream não validado. O inventário pode variar conforme o que já existia e a origem das ferramentas.

SHA-256 do ZIP 1d2501638a900bbd55d00d6cdd37a145c91dbe936398b023c0d2095516bf1522

Passaram 119 testes Rust, 124 Python e 16 cenários selecionados de interface com integração simulada.
