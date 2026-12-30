# Beta 2.20 · Abertura do Oracle HR

30/12/2026 · Base 190d5d9 (Beta 2.19). Relato na 2.18 Lite de abertura lenta, aviso de reconexão e NullPointerException em NavigatorHook ao carregar a árvore. Tabela visível após reabertura. Registro depois de reiniciar ainda sem confirmação.

1. Comparar 2.16 (antes da Lite), 2.17, 2.18 e 2.19 e reproduzir falhas de espera e concorrência no atalho.
2. Coordenar as aberturas, aguardar serviço e login, preservar perfis, dados e atalhos personalizados. Manter Lite e completa. Adiar #109, #110 e #112.
3. Validar com serviços simulados e testes de pacote. Aceite real em ambas as edições exige abrir uma única janela após reinício, sem avisos nem erro Java, consultar 107 funcionários e o registro confirmado por COMMIT sem repetir a criação.

Próxima ação planejada é reproduzir atrasos do banco e cliques repetidos. Sem homologação antecipada.

## Entrega experimental · 30/12/2026

A Beta 2.17 (ebb22b7) selecionou outra imagem, registrou a edição e passou a recuperá-la com o volume. A 2.18 alterou o provisionamento e a 2.19 acrescentou o espaço dedicado. O código de hr_connect.py e shortcuts.py era idêntico de 2.16 a 2.19. O volume existente pode prevalecer sobre a edição escolhida.

No cenário de tests/test_hr220.py, executamos o atalho de cada versão com dois processos, diretório temporário, Podman simulado, primeiro login recusado por ORA-12514, diálogo GTK substituído e scripts que contam partidas. Nas versões 2.16 a 2.19 o segundo processo encontrou o bloqueio do lote e o primeiro perdeu a oportunidade de repetir o login. Após fechar os avisos ambos chamaram devstation-launch. A 2.20 chamou sqldeveloper.sh uma única vez após login e verificação das sete tabelas.

A abertura agora aguarda FREEPDB1 em leitura e escrita, repete erros transitórios dentro do prazo, interrompe ao rejeitar credenciais e compartilha um bloqueio de abertura. O menu gerenciado e o atalho usam o mesmo auxiliar depois de reaplicar Estudos com atalhos. Scripts personalizados são preservados. O cliente sem HR continua disponível.

336 testes passaram (206 Python, 128 Rust, 2 desktop). Build TypeScript/Tauri, AppStream, integridade ZIP, dpkg e APT em raízes isoladas Mint 22.3 e Ubuntu 24.04.3, incluindo reinstalação, remoção, coexistência com 2.16 e preservação de arquivos de teste.

Próximo passo de homologação é usar Abrir Oracle HR na Visão geral da 2.20 com o cliente fechado, consultar HR.TESTE_PERSISTENCIA e HR.EMPLOYEES após reiniciar. Repetir nas duas edições em ambientes separados. Sem Podman e Oracle reais no executor. Os testes não reproduziram o NavigatorHook.java:254 nem provaram que os avisos têm a mesma origem. Manter investigação aberta.

### SHA-256
~~~
dc463b509d810b027af9a058070ef38bdcf540a64c3f1fb21c0f67d67ceac352  Devstation-Beta-2.20.deb
d50fe211770ef063348a3d6174b27ff20219d58cf53cc9c2da9b53a71a96efe6  Devstation-Beta-2.20.run
a23b4a9bcf6cba716c33159f45e1ced78e99c857033157c83865f3605317837d  Devstation-Beta-2.20.zip
~~~
