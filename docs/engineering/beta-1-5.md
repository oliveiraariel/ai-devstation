# AI DevStation Beta 1.5

15/12/2026 · Linux x86_64 · 1.5.0-beta.1 · [SHA-256](../../packaging/beta-1-5/SHA256SUMS)

## Instalação

Feche a versão anterior. Extraia o ZIP e execute **Instalar AI DevStation Beta 1.5** com sua conta comum. Em Perfil, escolha Estudos e use **Revisar seleção** à direita de Salvar como novo ou no rodapé. Clique em Instalar e confira o plano. Autorize o Oracle somente na VM de estudos isolada.

O perfil padrão inclui 10 ferramentas e dependências. Use o VS Code para Python. Para SQL, clique em Abrir Oracle HR na Visão geral e abra a conexão hr no Oracle SQL Developer Desktop. O laboratório de exercícios locais foi retirado. Os arquivos existentes permanecem na pasta pessoal. SQLite e a extensão Oracle para VS Code permanecem disponíveis no catálogo. Perfis personalizados são preservados.

## Recuperação do APT

A Beta 1.4 interrompia o plano inteiro quando um repositório falhava. Após uma falha parcial recuperável, esta versão mostra o aviso, simula o plano com os índices aceitos pelo APT e identifica ferramentas sem versão resolvida. A aprovação continua vinculada à seleção e à revisão das versões. Uma consulta parcial não recebe o selo de atualização bem-sucedida de seis horas.

Se o Linux recusar a autorização ou se houver erro identificado de certificado ou assinatura, a instalação é interrompida. Uma fonte inacessível ainda pode impedir o download de pacotes. Os testes de instalação usaram uma raiz temporária e índices locais Ubuntu 24.04. A execução completa do perfil no Linux Mint da captura continua pendente.
