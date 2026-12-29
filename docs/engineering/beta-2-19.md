# Beta 2.19 · Recuperação do Oracle HR

29/12/2026 · Base Beta 2.18 (9445dc3). Reteste da #100 com 10 de 11 itens concluídos e erro hr_storage. O motivo interno ainda é desconhecido.

1. Distinguir consulta inválida de ausência de espaço elegível no FREEPDB1. Preferir USERS ou padrão permanente online de usuário. Na ausência, provisionar espaço dedicado limitado no volume gerenciado, sem substituir arquivos ou alterar o padrão do banco.
2. Testar retomada, falha segura, mensagens e preservação de contas. Compilar e validar pacote.
3. Aceite em Mint com Oracle real Lite e completo deve confirmar login HR, 107 funcionários, persistência após reinício e nova execução sem perda de dados.

Próxima ação prevista é implementar a etapa 1. Fora deste reparo ficam #109 e #110. Não considerar simulação como homologação.

## Entrega experimental · 29/12/2026

Etapas 1 e 2 executadas. A consulta retorna DS_NONE apenas se não houver candidato. Somente esse resultado autoriza criar DS_HR_<identificador do volume> com arquivo Oracle Managed Files de 16 MiB, crescimento de 8 MiB até 128 MiB e cota de 100 MiB. Destino definido apenas na sessão do FREEPDB1. Confirmação por nova consulta antes de criar HR. Não reutilizar arquivo existente. Um retorno inválido interrompe a operação.

201 testes Python, 128 do núcleo Rust e 2 do desktop passaram. Compilação nativa, verificação do ZIP, dpkg isolado e quatro ciclos APT isolados (Mint e Ubuntu, instalação limpa e coexistência com 2.18) passaram.

Etapa 3 pendente. Sem Oracle real neste ambiente. A mensagem da VM não comprova ausência de USERS. Para retomar, fechar a versão anterior, manter a VM e o volume, abrir a 2.19 e repetir Estudos com a edição original. Verificar a conexão HR e SELECT COUNT(*) FROM employees antes e depois de reiniciar. Manter #100 aberta.

### SHA-256
~~~
ff03ca9cfe5c7c3a3f17227d33a047c31d799ca0821e10fa16c87606dabad452  Devstation-Beta-2.19.deb
33339aae9b946fa61f7017004397332b409e534617defe0f39881e86aee124d0  Devstation-Beta-2.19.run
01036d38db01c92d04cc5cd9f419445eb9f8ec2d275d0c2a7ec35c5122735a99  Devstation-Beta-2.19.zip
~~~
