# AI DevStation Beta 1.0

15/12/2026 · Linux x86_64 · Versão interna 1.0.0-beta.1

[Auditoria por ferramenta](beta-1-0.csv) · [SHA-256 do ZIP](../../packaging/beta-1-0/SHA256SUMS)

Extraia o ZIP em uma pasta local, feche a versão anterior e execute **Instalar AI DevStation Beta 1.0** como seu usuário. Confirme a instalação pessoal. Use uma máquina virtual descartável com snapshot. A homologação de produção segue pendente.

## Cobertura

O catálogo tem 145 itens. Há 123 com consultas externas configuradas, 21 dependentes exclusivamente do índice APT e o esquema HR sem versão independente. O relatório descreve capacidades previstas no canal indicado para uma instalação gerenciada. Cada operação depende de nova revisão local. Uma referência mais recente pode pertencer a outro canal. Nenhuma página consultada autoriza a execução de um pacote.

Foram abertas fontes ou páginas alternativas de 119 itens e consultados os repositórios dos quatro restantes, incluindo um privado. Isso não verifica a resposta de cada API na máquina do usuário. No ensaio gráfico isolado o indicador de versões remotas e locais registrou 0 de 144. A extração completa em rede permanece pendente.

## Mudanças

- A Visão geral filtra ações por origem, proteção e registro de instalação. Uma referência sem suporte de atualização fica fora das atualizações executáveis.
- Deno, Bun, pnpm e Yarn incluem npm no planejamento. uv inclui venv. A leitura reconhece formatos de versões anteriores de Node e uv, revisões Git e metadados de projetos.
- O plano de manutenção isola falhas de resolução APT. Cópias conflitantes em APT e Flatpak impedem ações ambíguas. Uma atualização da extensão Oracle precisa demonstrar avanço de versão.
- Há 12 guias e uma instalação orientada adicional para MySQL Workbench, com consulta ao fabricante. O Control Room requer acesso prévio ao repositório. Helm, kubectl e Valkey têm guia alternativo na ausência de candidato.
- As proteções preservam o Python do sistema e certificados contra remoção. A manutenção de projetos exige integridade e pode resolver dependências novas na reinstalação. Não existe reversão geral de pacotes. A remoção do Oracle gerenciado preserva o volume e a desativação do HR bloqueia a conta. Faça backup independente antes de testar migração.

## Evidências e pendências

- 119 testes Rust, 87 Python e 61 Playwright. O teste tests/test_beta_catalog.py percorre 145 planos com respostas controladas, rejeita manutenção sem evidência e protege itens anteriores na remoção de perfil.
- Simulação apt-get -s --no-remove install com índice de lançamento Ubuntu 24.04 amd64, main e universe, base vazia. 40 de 43 planos resolvidos. As revisões registradas no CSV pertencem ao índice de teste.
- ZIP verificado, cancelamento e instalação gráfica em Xvfb, atualização de 3.7 com arquivos fictícios preservados, reinstalação e remoção do pacote Debian em ambiente isolado. A chave de conferência é específica deste artefato.
- Pendentes os ciclos reais das 145 ferramentas, Mint 22.3 Cinnamon, Ubuntu alvo, serviços e migração Oracle com dados. Esta Beta é experimental.
