# Alpha 3.7 · Fontes de versões

Ao iniciar e ao atualizar a leitura, a interface consulta primeiro o cache e inicia as buscas públicas. A varredura local aguarda no máximo 2,5 segundos. A consulta continua em segundo plano se a rede demorar. Reconectar também aciona uma busca.

## Cobertura e limites

Dos 145 itens, 123 têm consultas remotas configuradas no novo módulo. Outros 21 usam o APT local. A cobertura indica rotas cadastradas, sem garantia de resposta. Oracle HR é um esquema sem versão própria. O APT continua prioritário, inclusive para o Python do sistema. A consulta de versões não executa apt update. Os dados externos não substituem pacotes, assinaturas ou hashes do instalador.

Oracle SQL Developer Desktop usa o nome do RPM. A extensão usa o catálogo do Visual Studio Marketplace. O Oracle Database Free tenta as etiquetas do registro e a página de downloads da Oracle como referência. Uma versão nova do banco ou do Desktop não libera troca automática. As demais famílias incluem npm, PyPI, Maven, NuGet, Flathub, crates.io, RubyGems, Go, Packagist e GitHub.

## Recuperação e privacidade

As consultas externas usam uma lista fixa independente dos programas instalados. A pesquisa tenta alternativas cadastradas e redirecionamentos HTTPS restritos. Para as páginas Oracle também procura links de download dentro do domínio autorizado. Uma mudança fora da lista de confiança requer revisão. Nenhuma URL obtida é usada para baixar executáveis pelo instalador.

O arquivo ~/.local/share/ai-devstation/public-sources-v1.json guarda a última resposta, origem e horário. Resultados anteriores podem ser exibidos por 30 dias com identificação de cache e não autorizam atualizações. Após um dia a ordem de busca volta a priorizar a origem inicial. A busca complementar usa até dez consultas simultâneas e orçamento de 16 segundos. Erros isolados não interrompem o inventário.

## Validação

119 testes Rust, 74 Python e 59 de interface. Ensaios isolados com formatos simulados, links movidos, redirecionamento recusado, expiração e instalação gráfica. A rede do ambiente de compilação não permitiu validar os serviços externos de ponta a ponta. Conferir no Mint os indicadores de origem e horário nas linhas expandidas.
