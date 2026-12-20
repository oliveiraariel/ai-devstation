# Devstation Beta 2.6

20/12/2026 · 2.6.0-beta.1 · Linux amd64

## Preferências e perfis

O texto de remoção dividia uma linha com três botões. Agora as opções de aparência, os atalhos e a manutenção ocupam áreas separadas. Os seis estilos usam uma janela de 540 × 438 px a 100% quando há espaço. Em telas pequenas ou com zoom, a janela respeita os limites da tela e permite rolagem. O X interno do Windows 98 mede 21 × 21 px.

A preferência antiga Precisão passa a Original. Os outros índices salvos continuam válidos. A página Perfil usa a mesma grade responsiva nos seis estilos, com colunas próprias para ícone, nome e seleção. O Estúdio usa a barra lateral comum e exibe as ferramentas abaixo dos cartões.

## Desinstalação

O Devstation processa primeiro os aplicativos de usuário quando a ordem de dependências permite. Agrupa pacotes APT independentes em uma chamada autorizada do dpkg. Mantém a revisão, a simulação de remoção e a conferência individual do resultado. Uma falha parcial mantém o registro dos itens ainda instalados. Não há armazenamento da senha nem alteração das regras do Linux. Etapas que dependem do resultado de outra remoção podem exigir autorizações separadas.

A versão inclui a correção do Oracle HR da [Beta 2.5](beta-2-5.md). Para recuperar um laboratório da 2.4, feche o SQL Developer e a versão anterior. Instale a nova versão no mesmo ambiente e execute Instalar em Estudos com Oracle HR selecionado. Confira Abrir Oracle HR na Visão geral.

## Validação e entrega

Passaram 119 testes Rust e 127 testes Python. O teste com cinco pacotes de demonstração em uma base dpkg isolada registrou uma chamada de autorização simulada e preservou o Python preexistente. Também foram testadas recusa de autorização e remoção parcial.

Compilação amd64 concluída. Verificados os lançadores, a identidade do pacote, as somas SHA-256, o instalador extraído e o ciclo isolado de instalação, remoção, reinstalação e expurgo. O pacote antigo e os arquivos pessoais de teste foram preservados.

Passaram os 75 cenários de interface em Chromium, incluindo a troca dos seis estilos, as dimensões de Preferências e a migração para Original. O teste gráfico de Preferências usa uma ponte nativa simulada. Continuam pendentes a validação com appstreamcli, indisponível no ambiente, e a homologação no Linux Mint com WebKitGTK, autenticação gráfica e Oracle reais.

Extraia Devstation-Beta-2.6.zip pelo gerenciador de arquivos do Linux e abra Instalar Devstation Beta 2.6. Escolha Executar se solicitado. Para atualizar a lista do Mint, use Preferências → Atualizar catálogo Mint e reabra o Gerenciador de Aplicativos.

SHA-256 do ZIP

`a7bd7f2c69bf4c0d2043243d7456fcc6d2c88f80124dbef8e249085ff6b53fb5`
