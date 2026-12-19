# AI DevStation Beta 1.4

15/12/2026 · Linux x86_64 · 1.4.0-beta.1 · [SHA-256](../../packaging/beta-1-4/SHA256SUMS)

## Instalação

Feche a Beta 1.3, extraia o ZIP e execute **Instalar AI DevStation Beta 1.4** na conta de usuário. No Linux instalado, escolha o perfil ou as ferramentas e clique em **Instalar**.

Enquanto o DevStation consulta o sistema, a janela exibe a seleção e suas dependências. Se houver pacotes APT ausentes sem atualização bem-sucedida nas últimas seis horas, a consulta aos repositórios começa automaticamente. O Linux controla a autenticação. O aplicativo não coleta a senha. A atualização do índice só consulta os repositórios, sem atualizar todos os pacotes instalados.

Depois da consulta, o aplicativo recalcula o plano. A revisão normal de pacotes e a autorização do Oracle continuam disponíveis. Se a consulta falhar, a seleção permanece visível. Corrija o problema indicado e use **Tentar novamente**. O aplicativo não repete indefinidamente a autenticação.

## Exercícios opcionais

Na tela do plano, quando Python 3 e SQLite estiverem selecionados, use **Criar exercícios de Python e SQLite na pasta pessoal**. Abra a pasta indicada em VS Code e leia LEIA-ME.txt. Execute no terminal integrado da pasta

```bash
.venv/bin/python algoritmo.py
.venv/bin/python consultar.py
```

Altere as notas do primeiro programa ou inclua WHERE a.nota >= 6 antes de ORDER BY em consulta.sql e repita a execução correspondente. O segundo programa consulta aulas.db em modo de leitura. Cada pasta é independente do Oracle HR e do SQL Developer.
