# DevStation Beta 2.18 — plano de correções

29/12/2026 · Etapa 6 com entrega experimental. Base [Beta 2.17](https://github.com/oliveiraariel/ai-devstation/commit/b5a20f996b73f362dd5bdfd824fc7500044d7064). Homologação parcial. Manter #100 aberta até validar o Oracle HR em VM.

## 1. Recuperar o Oracle HR no Lite (#100)

Reproduzir o erro em instalação nova e parcial. Confirmar a edição efetiva, capturar o código Oracle sem credenciais e localizar a falha entre abertura do banco, seleção do serviço, criação da conta, permissões, carga do esquema e conexão. A causa ainda é desconhecida. Corrigir a etapa identificada e permitir nova tentativa preservando dados e edição.

Aceite — abrir o SQL Developer pelo atalho, conectar como HR e validar SELECT COUNT(*) FROM employees com os dados de exemplo. Repetir após reiniciar a VM. Verificar também a edição completa. Registrar separadamente a verificação pendente do OpenJDK, sem presumir relação causal.

## 2. Tornar explícita a escolha do Oracle (#98)

Exibir o seletor junto ao perfil Estudos antes de Revisar seleção, sem valor padrão. Oferecer Completo + HR, Lite + HR e apenas SQL Developer. Manter a escolha ao navegar entre perfil e plano. Ao clicar em Instalar sem escolha, exibir aviso e focar o campo antes de qualquer download, pedido de senha ou alteração. Testar os três planos e os demais perfis.

## 3. Remover as duas janelas JavaScript (#97 e #102)

Na atualização individual ou em lote, mostrar os efeitos na tela antes da ação e eliminar o segundo aceite genérico. Para OpenClaw + Multiagentes, incluir no plano uma caixa inicialmente desmarcada sobre processos locais, ferramentas, skills e início automático dos serviços. Sem aceite, orientar no painel e impedir a concessão. Com aceite, prosseguir sem nova pergunta. Testar ambos os fluxos e preservar alertas de exceção.

## 4. Simplificar a autenticação (#99)

Verificar como o Polkit localiza a mensagem da sessão APT. Testar português e inglês, inclusive com idioma do sistema diferente. Manter a senha exclusivamente no diálogo nativo. Se o agente controlar o texto, explicar a finalidade no painel existente antes da solicitação. Registrar a limitação observada.

## 5. Fixar a barra inferior (#101)

Reservar espaço para as ações no rodapé da área principal. Testar rolagem até o último item, listas curtas e longas, redimensionamento e foco por teclado. Nenhum conteúdo deve aparecer abaixo da barra. Conferir também o seletor e a autorização nos sete temas em 1280 × 800 e 1440 × 900, com atenção ao Windows 98.

## 6. Regressão e entrega

Após autorização, versionar de forma consistente como 2.18.0-beta.1. Registrar evidências por etapa. Executar testes Python, Rust, interface e integração. Validar em Mint e Ubuntu, incluindo reinício, coexistência com 2.17, instalação, reinstalação e remoção. Distinguir simulações de testes reais. Sem conexão HR comprovada no Lite, manter #100 aberta e identificar a homologação pendente. Atualizar documentação, conferir ZIP, DEB e SHA-256 antes da entrega.

Fora do escopo — novos perfis, troca automática de edição e remoção de autenticação administrativa.

## Etapa 1 — revisão de 29/12/2026

A captura da Beta 2.17 mostra falha na criação da conta ou nas permissões e, em seguida, conexão pendente. O código antigo descartava a saída de erro do SQL*Plus. Não há evidência suficiente para atribuir a falha a uma causa específica nem para confirmar a edição do contêiner da VM.

- O instalador consulta os espaços permanentes disponíveis no FREEPDB1. Prefere USERS e admite o padrão permanente online da base, exceto SYSTEM e SYSAUX. Mantém a cota de 100 MB. Se nenhum for adequado, interrompe com diagnóstico.
- Criação, permissões, login e importação têm diagnósticos separados. A interface recebe apenas a etapa e o código numérico ORA, SP2 ou PLS quando reconhecido, sem a saída bruta do SQL*Plus.
- Após criar a conta, o instalador registra volume e identificador do usuário antes de conceder privilégios. Uma concessão interrompida pode ser retomada para a mesma conta vazia. Instalações anteriores sem marcador não recebem novas permissões automaticamente. Esquemas parciais com objetos continuam preservados para análise. Não há conversão automática de edição.
- O teste de comparação agora repassa a edição Lite ao criar o contêiner. O caminho do atalho e a geração da conexão foram testados com respostas simuladas, sem gravar a senha no perfil.
- O comando java -version retornou a versão pelo fluxo de erros no ambiente de desenvolvimento (Java 21). O verificador lê a saída padrão. Passou a usar --version e conferir java e javac 17. Respostas do JDK 17 simuladas.

Passaram 194 testes Python, 128 Rust do núcleo e 2 do desktop. Interface compilada. Os seis novos testes incluem criação nas duas edições, retomada, recusa de destinos inseguros, filtragem de códigos, JDK e atalho após reinício simulado.

### Pendência de homologação da ocorrência #100

Ambiente sem Podman e com cerca de 2,3 GB disponíveis para o requisito local de 15 GiB. Em VMs descartáveis distintas executar tools/check_oracle_studies.py com lite ou full e --disposable-vm. Verificar também o fluxo pela interface, edição efetiva no Podman, criação do HR, recuperação após interrupção e abertura pelo atalho após reinício da VM. Em instalação limpa, consultar SELECT COUNT(*) FROM employees como HR e conferir 107 registros. Registrar o código sanitizado se houver falha. Não encerrar #100 antes da validação real. Nenhum instalador publicado nesta etapa.

## Etapa 2 — escolha obrigatória no perfil Estudos (#98)

29/12/2026 · O seletor aparece depois dos cartões, antes das ações, e no início do plano. Sem escolha, os componentes Oracle ficam fora da seleção efetiva. Instalar mantém o usuário no plano, exibe aviso e leva o foco ao campo. A escolha permanece durante a revisão. Trocar de perfil ou restaurar Estudos limpa a escolha. A remoção e as instalações avulsas não exigem essa seleção.

Interface compilada e 194 testes Python aprovados. WebKit isolado com adaptador simulado em 1280 × 800 e 1440 × 900 confirmou início sem escolha, bloqueio sem chamada de lote, foco, aviso e seleção Completo, somente cliente e Lite com 11, 8 e 11 itens. Lite permaneceu no plano. Conferida a largura do seletor no plano com sete classes de estilo. Testes Playwright atualizados, execução pendente por ausência do Chromium. Nenhum instalador publicado. Próxima etapa prevista — #97 e #102.

## Etapa 3 — atualização e autorização do OpenClaw (#97 e #102)

29/12/2026 · Na visão geral, selecionar atualizações mostra os possíveis efeitos junto às ações. Atualizar segue sem confirmação JavaScript. Mantidos os fluxos de revisão de migrações, remoções, avisos excepcionais de relógio e autenticação do Linux.

A instalação da integração completa mostra uma caixa inicialmente desmarcada no plano. A autorização cobre processos locais, ferramentas, skills e início automático do Gateway e do Control Room. Sem aceite, o botão Instalar orienta e direciona o foco ao campo antes do lote. A escolha é descartada ao navegar, modificar a seleção ou iniciar a instalação.

Validação com adaptador simulado no WebKit. Mint 22.3 em 1280 × 800 confirmou bloqueio, foco, descarte do aceite ao voltar e execução única após autorizar. Ubuntu 24.04 em 1440 × 900 confirmou atualização de uma e duas ferramentas. Nenhum dos fluxos disparou confirmação JavaScript. Interface compilada e 195 testes Python aprovados, incluindo correspondência entre a seleção que ativa serviços e a que exige consentimento. Playwright atualizado, execução pendente por ausência do Chromium. Sem instalação real ou novo instalador. Próxima etapa prevista — autenticação e tradução (#99).

## Etapa 4 — autenticação administrativa do APT (#99)

29/12/2026 · O DevStation informa o idioma e a operação ao iniciar a sessão APT. A política instalada em /usr/share/polkit-1/actions/io.github.oliveiraariel.devstation.beta218.policy define seis mensagens para instalação, atualização e reinstalação em português ou inglês. Cada ação identifica o executável desta versão e o primeiro argumento exato, conforme o [manual do pkexec](https://polkit.pages.freedesktop.org/polkit/pkexec.1.html). O auxiliar rejeita divergência entre o pedido e a operação anunciada antes de chamar o APT. Todas as ações exigem auth_admin, sem retenção de autorização.

A senha continua exclusivamente na janela do sistema. O painel de instalação orienta onde digitá-la. Título, botões e eventuais detalhes técnicos adicionais dependem do agente gráfico. O escopo é o auxiliar apt-session, sem alterar mensagens globais nem outras operações administrativas.

Validação em raízes isoladas do Mint 22.3 e Ubuntu 24.04.3. XML validado contra os dois DTDs. Em barramento de teste, polkitd e pkaction reconheceram as seis ações e mensagens em ambos os ambientes. WebKit com adaptador simulado confirmou a transmissão de pt e en na atualização. Passaram 197 testes Python, 128 Rust do núcleo e 2 do desktop. Interface compilada. Pendente verificar o diálogo completo no Mint e Ubuntu com idiomas do aplicativo e do sistema iguais e diferentes, bem como cancelamento e autenticação real.

Pacote experimental compilado internamente. O ciclo dpkg com banco isolado confirmou presença, integridade e remoção da política, reinstalação e expurgo. Sem publicação de instalador. Próxima etapa prevista — rodapé do plano (#101).

## Etapa 5 — rodapé do plano de instalação (#101)

29/12/2026 · Removidos os deslocamentos fixos de 14 e 40 pixels. O plano reserva uma linha para a barra de ações e limita a rolagem à área acima dela. Quando há uma operação em segundo plano, a faixa de atividade tem espaço reservado. A revisão mantém a escolha do Oracle e o consentimento do OpenClaw na área rolável.

Interface compilada e 197 testes Python aprovados. No WebKit com adaptador simulado, conferidos os planos OpenClaw e Estudos com SQL Developer em 1280 × 800 (Mint) e 1440 × 900 (Ubuntu). Nas sete classes de estilo, incluindo Windows 98, a borda inferior ficou alinhada durante a rolagem e o último item permaneceu acessível. Conferidas presença e largura disponível dos controles de Oracle e OpenClaw. Também validado um plano curto de SQLite com foco programático e redimensionamento de 1280 × 800 para 1100 × 680.

Adicionado teste de regressão Playwright. A descoberta listou 100 testes. Execução pendente por ausência do Chromium. A conferência em sessões gráficas completas e a entrega ficam para a etapa 6. Nenhum instalador publicado.

## Etapa 6 — entrega experimental

29/12/2026 · Devstation 2.18.0-beta.1, pacote devstation-beta-2-18 2.18.0~beta.1 amd64. Compilado a partir de 96816e271ea203f8afe2cc9ae8b1229d70669d54. A revisão de entrega acrescenta a documentação. Os arquivos ZIP e DEB foram disponibilizados na conversa.

Em uma VM descartável, extraia o ZIP e execute “Instalar Devstation Beta 2.18” ou use o DEB diretamente. Escolha apenas uma forma de instalação. Para testar a edição Lite, use um ambiente sem volume Oracle anterior. A seleção não converte um banco existente.

### Evidências finais

- 197 testes Python, 128 Rust do núcleo, 2 Rust do desktop e 3 verificações de integração Adaptive com transporte simulado passaram. Compilados frontend, CLI e aplicativo Tauri. AppStream e atalhos validados.
- ZIP com lançador de modo 0755, RUN e conteúdo interno conferidos. O DEB embutido é idêntico ao testado. Ciclo dpkg isolado com preservação de pacote legado e dados de teste.
- APT local com dependências preparadas em raízes isoladas de Mint 22.3 e Ubuntu 24.04.3. Em cada sistema, instalação, reinstalação, remoção, nova instalação e expurgo sem versão anterior e em coexistência com a Beta 2.17. Arquivo de teste preservado, política removida e CLI 2.17 funcional após expurgo da 2.18. APT executado como root do namespace, sem fontes externas, com avisos de grupo de log.
- Abertura das janelas do instalador e do aplicativo em Xvfb nos dois sistemas. Avisos de aceleração gráfica e recurso de ícone GTK. O Polkit reconheceu as seis mensagens. WebKit com chamadas simuladas confirmou seleção obrigatória, autorização, atualização e geometria do rodapé nas duas resoluções do plano.

### Homologação em aberto

Sem Podman e com menos de 2 GiB disponíveis, não foi possível instalar Oracle localmente. Em Mint e Ubuntu com sessão completa, validar Lite e Completo separadamente, confirmar edição pelo Podman, verificar OpenJDK 17, abrir o SQL Developer pelo atalho e consultar SELECT COUNT(*) FROM employees como HR. Esperam-se 107 registros em instalação nova. Repetir após reiniciar a VM. Registrar eventual código Oracle sem credenciais. Conferir a janela real de senha nos dois idiomas, atalhos, gerenciador de aplicativos e instalação integral do OpenClaw. A suíte Playwright não foi executada por ausência do Chromium.

### SHA-256

```
29750232cd20d2c19a808efb3b506c5f4143d0441b74c838c46bf020176e53a6  Devstation-Beta-2.18.deb
e5298cf6507f79d0072468be00e78cdd17a57209176d84b7ac4eeff23e4fdcaf  Devstation-Beta-2.18.run
c313976b51d32772bdbd5f22bea20b2b6a4473f99326e9dbd877467fd8c47503  Devstation-Beta-2.18.zip
```
