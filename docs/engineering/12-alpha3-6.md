# Alpha 3.6 · Python do sistema

A Alpha 3.5 podia comparar a saída de python3 --version com o feed do python.org, embora a manutenção consultasse apenas o metapacote python3. Uma revisão da distribuição pode manter a mesma versão do interpretador.

O inventário e o plano agora consultam python3 e os pacotes da série apontada por /usr/bin/python3, inclusive o interpretador minimal. A comparação considera a revisão Debian completa. A página oficial aparece nos detalhes. Reinstalar fixa as versões presentes. O programa mantém a proteção contra remoção do Python do sistema.

Validação em ambiente isolado com 119 testes Rust, 69 Python e 58 Playwright. Simulação APT com índice local de teste e metapacote inalterado, revisão de 3.12.3-1ubuntu0.9 para 3.12.3-1ubuntu0.18 junto com curl. Teste gráfico da atualização 3.5 para 3.6 e do cancelamento. Pendente aplicação real no Mint 22.3.
