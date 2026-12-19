# Alpha 2.1 · Estudos e instalação pessoal

14/12/2026 · Etapa 13 de 15 · Ensaio em VM x86-64. Homologação pendente.

## Como instalar

Feche a instância anterior. Escolha uma modalidade. O pacote .deb atualiza a instalação do sistema e usa a autorização normal do Linux. Abra o arquivo pelo instalador de pacotes. O postinst tenta identificar o usuário por sudo, polkit ou sessão ativa do seat0 e executa o criador do atalho com os privilégios desse usuário. Abertura e login continuam como alternativas. A pasta da área de trabalho deve existir e aceitar ícones. O usuário pode precisar autorizar o lançador.

A alternativa pessoal é extrair o ZIP e abrir Instalar AI DevStation. Se necessário, habilite execução nas propriedades. Requer Python 3 com GTK 3 e PyGObject, WebKitGTK 4.1 e bibliotecas nativas já presentes. Instala em ~/.local/opt/ai-devstation/0.1.0-alpha.2.1 e usa uma entrada de menu pessoal que pode ter precedência sobre a do sistema. Não substitui o pacote do sistema. Não altera sudo, o PATH do shell ou as políticas de autenticação. Para remover a cópia pessoal, remova apenas a pasta dessa versão, o atalho pessoal e a entrada ~/.local/share/applications/io.github.oliveiraariel.aidevstation.desktop marcada X-DevStation-Personal=true. Preserve o histórico.

## Aceitação

- Confirmar uma linha por execução a 1280 × 800. Os eventos antigos preservam resultado e ferramenta quando conhecida, mesmo sem distinguir instalação e verificação. Há rolagem horizontal local se faltar espaço.
- Em Preparação, conferir os seis perfis e os indicadores de presença. Ambiente e configurações inspeciona comandos reconhecidos no PATH e alguns requisitos, incluindo JAVA_HOME para OpenJDK. Outros requisitos continuam guiados. Sem configuração automática global.
- Estudos · Programação e SQL inclui VS Code, Python, venv, Git e SQLite. Criar laboratório gera uma pasta nova com ambiente Python sem pip, dados fictícios, algoritmo e consulta SQL testados. O módulo sqlite3 do Python basta para os exercícios mesmo sem o comando sqlite3. O laboratório não instala os pacotes do perfil. Estudos · Oracle e PL/SQL preserva o perfil anterior e explica o Podman. Banco Oracle e HR continuam em planejamento.
- A instalação real de ferramentas permanece restrita ao VS Code individual. A criação do laboratório é uma ação separada.

## Verificações

119 testes Rust, 24 Python e 46 Playwright aprovados. Instalação, reinstalação e remoção dpkg em raiz de teste com propriedade adaptada e dependências ignoradas. O postinst evita alterar usuários em uma raiz alternativa. Instalação pessoal testada em diretório temporário e abertura por confirmação gráfica em Xvfb. Atalho testado com pasta XDG simulada. Ainda conferir o postinst, atalhos e permissões no Mint Cinnamon e Ubuntu GNOME.

Para gerar o ZIP após o build do pacote, execute `python3 packaging/personal.py target/packages/ai-devstation_0.1.0-alpha.2.1_amd64.deb AI-DevStation-Alpha-2.1-Pessoal.zip`. As somas e a chave efêmera de teste ficam em packaging/alpha2-1. A assinatura não estabelece identidade de produção.
