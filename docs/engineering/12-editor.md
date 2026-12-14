# Etapa 13 · Cenário B · VS Code para o usuário

[Homologação](12.md) · [Critérios](trace.json) · [Ensaios](12-editor-evidencias.txt)

**Resultado parcial em 13/12/2026.** Instalação e versão exercitadas em diretório descartável. A abertura do documento falhou no ambiente de ensaio. CA-017 e CA-018 continuam sem aceite nos alvos. A entrega segue bloqueada.

## Experimento no aplicativo Linux

Usar uma sessão gráfica de usuário comum em máquina de teste descartável com snapshot. Os alvos planejados são Mint 22.3 Cinnamon e Ubuntu 24.04 GNOME x86-64. Exigem Python 3.11 ou posterior em /usr/bin/python3, GnuPG, curl, dpkg-deb, bibliotecas gráficas do editor e acesso à Microsoft. Reservar pelo menos seis vezes o tamanho do download na pasta pessoal. A implementação usa o layout padrão de ~/.local e requer um caminho pessoal sem espaços nem caracteres especiais. Não é um pacote de distribuição do AI DevStation.

1. Em Ferramentas → Seleção avulsa, marque somente VS Code. Revise a seleção, conclua a revisão e abra a instalação.
2. Escolha **Consultar instalação real**. Confira a versão, os destinos e a soma SHA-256. Cancelar antes da confirmação não instala o editor.
3. Escolha **Confirmar instalação e teste** ou **Testar sem reinstalar**. A consulta é repetida e uma revisão divergente é recusada.
4. Na janela isolada do VS Code, preserve as duas primeiras linhas, escreva OK na terceira e salve em até três minutos. Use somente o arquivo descartável. O teste fecha essa janela automaticamente. Confira o resultado e consulte o histórico local em Visão geral.
5. Repita a consulta para conferir a preservação do editor. Se a versão funcionar e o teste falhar, examine a sessão gráfica e as dependências. Não desative o sandbox do editor.

No terminal, `ai-devstation editor` fornece a prévia. Use `ai-devstation editor --confirm REV` com a revisão exibida para aprovar esta operação. O modificador `--json` expõe o resultado estruturado. O HTML é uma simulação e não possui a ponte nativa.

## Decisão de implementação

A instalação é local ao usuário. Essa escolha atende ao cenário isolado sem serviço administrativo. O [adaptador](../../src/editor/provider.py) é incorporado ao binário Rust e executado por Python em modo isolado. Não executa scripts de instalação do pacote e não registra o editor no dpkg. Não fornece atualizações automáticas, instalação de dependências do sistema, ajustes de AppArmor, desinstalação ou instalação para todos os usuários. A política de APT e o escopo dos demais itens continuam inalterados.

O programa cruza a versão publicada no canal estável da Microsoft com o repositório [oficial do VS Code](https://code.visualstudio.com/docs/setup/linux). A assinatura de InRelease deve corresponder à impressão digital BC528686B50D79E339D3721CEB3E94ADBE1229CF. O adaptador recusa metadados com mais de 30 dias ou mais de cinco minutos no futuro. Confere a soma e o tamanho do índice e do pacote code amd64 antes de extrair o conteúdo em diretório temporário. Uma troca de chave exige revisão do adaptador.

O binário fica em ~/.local/share/ai-devstation/vscode. A publicação cria o vínculo ~/.local/bin/code e o arquivo ~/.local/share/applications/ai-devstation-code.desktop. Terminais antigos podem precisar de nova sessão para encontrar ~/.local/bin. A rotina preserva a instalação Microsoft padrão em /usr/share/code e a instalação criada pelo aplicativo. Outros formatos e conflitos identificados bloqueiam a operação. A consulta de uma instalação existente informa a soma do executável local, sem atestar sua origem.

O [coordenador](../../src/executor/editor.rs) restringe plataforma, reserva o diário e separa falha de instalação, falha de verificação e aprovação. Consulta de versão, arquivo temporário com marcador e gravação fazem parte do teste. Apenas a prova de gravação com o marcador original e OK permite aprovação. O comando de consulta não abre o editor. Se houver interrupção após publicar um arquivo, revisar o histórico e os destinos antes de nova tentativa. A recuperação automática de uma instalação parcial ainda não foi homologada.

## Evidências e limites

- Debian 13 x86-64 em contêiner, Xvfb e pasta pessoal temporária. A CLI recusou o alvo fora da matriz. O adaptador foi exercitado separadamente em isolamento, sem alterar a estação do operador.
- A assinatura, o índice, o pacote, a criação do atalho e a versão 1.150.0 foram conferidos. A segunda consulta reconheceu o executável local e indicou zero bytes de download.
- A janela do editor informou EPERM ao abrir o socket local. O arquivo não pôde ser editado e o prazo expirou. A prova positiva de gravação usou um substituto controlado. Não há comprovação de sucesso gráfico real.
- Os testes da UI usam respostas simuladas da ponte. Faltam a execução completa pela janela nativa e a repetição em cada desktop previsto. Esta rodada não conta entre as oito combinações finais.
