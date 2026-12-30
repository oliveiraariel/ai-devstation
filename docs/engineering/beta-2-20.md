# Beta 2.20 · Abertura do Oracle HR

30/12/2026 · Base 190d5d9 (Beta 2.19). Relato na 2.18 Lite de abertura lenta, aviso de reconexão e NullPointerException em NavigatorHook ao carregar a árvore. Tabela visível após reabertura. Registro depois de reiniciar ainda sem confirmação.

1. Comparar 2.16 (antes da Lite), 2.17, 2.18 e 2.19 e reproduzir falhas de espera e concorrência no atalho.
2. Coordenar as aberturas, aguardar serviço e login, preservar perfis, dados e atalhos personalizados. Manter Lite e completa. Adiar #109, #110 e #112.
3. Validar com serviços simulados e testes de pacote. Aceite real em ambas as edições exige abrir uma única janela após reinício, sem avisos nem erro Java, consultar 107 funcionários e o registro confirmado por COMMIT sem repetir a criação.

Próxima ação planejada é reproduzir atrasos do banco e cliques repetidos. Sem homologação antecipada.
