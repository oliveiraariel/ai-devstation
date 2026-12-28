# Devstation — regras obrigatórias de trabalho e versionamento

Estas regras se aplicam a todo o repositório. Leia também [CONTINUIDADE.md](docs/CONTINUIDADE.md), [STATUS.md](STATUS.md) e [CHANGELOG.md](CHANGELOG.md).

## Partida e autorização

- O GitHub (`oliveiraariel/ai-devstation`) é a fonte de verdade do código. Antes de modificar, confira a revisão remota, a versão mais recente, as branches `release/beta-*`, as PRs, pendências e o estado local. Não reinicie o trabalho a partir de um ZIP quando a revisão correspondente estiver no GitHub.
- Aguarde a autorização do responsável para iniciar uma alteração de software. Preserve alterações e versões anteriores. Não confunda uma entrega experimental com homologação ou autorização da etapa seguinte.

## Cada alteração de software entregue deve ser uma nova versão

1. Atribua o próximo número Beta sequencial disponível (por exemplo, após Beta 1.7, Beta 1.8). Nunca substitua o conteúdo de uma versão já entregue nem republique uma correção como se fosse o mesmo número.
2. Crie o trabalho a partir do commit da última versão, não de uma referência obsoleta. Registre a versão interna correspondente (por exemplo, `1.8.0-beta.1`) de forma consistente nos manifestos, lockfiles, interface, scripts de empacotamento e instalador. Faça a alteração, os testes pertinentes e a documentação no mesmo conjunto de commits.
3. Registre um descritivo específico em `docs/engineering/beta-X-Y.md` e acrescente uma entrada em `CHANGELOG.md`, com data, mudanças, correções, pendências, evidências verificadas e estado de compilação/homologação. Atualize `README.md` e `STATUS.md`.
4. Faça commit com mensagem identificando a versão e publique uma referência nova `release/beta-X-Y` no GitHub. Preserve todas as referências anteriores; não use force push nem modifique uma entrega histórica. Verifique o SHA remoto e a relação com a versão anterior. Use tags e releases também quando o acesso e os artefatos permitirem, sem sobrescrever tags existentes.
5. Mantenha `main` alinhada à última entrega de fontes publicada, preservando commits documentais divergentes por integração revisada e sem reescrever histórico. Caso haja conflitos ou proteção de branch, abra PR e identifique claramente o que aguarda integração.
6. Só descreva o instalador como disponível depois de compilar, verificar a versão e a integridade e publicar o artefato correto. Registre os limites dos testes. Se não puder compilar, publique os fontes versionados e marque explicitamente o binário como pendente. Nunca fabrique checksum, assinatura ou homologação.
7. Entregue o nome da versão, o link da referência remota/commit e do registro de mudanças, os resultados de validação e o estado real do pacote. Biblioteca e ZIP são cópias de entrega, não o histórico primário.

Mudanças não entregues podem ser preservadas em commits de trabalho ou PR em rascunho, sem alterar a versão histórica. O versionamento de uma entrega deve ser concluído antes de iniciar outra.

## Empacotamento nativo a partir da Beta 1.8

- Entregar .deb nativo amd64 com o nome de produto `Devstation (Beta X.Y)`, identidade de pacote `devstation-beta-X-Y`, versão Debian correspondente, binários, lançador, ícone, desktop entry e metainfo AppStream exclusivos por versão. Não voltar ao ZIP pessoal como instalação padrão, nem substituir arquivos de outra versão.
- Manter a identidade interna de armazenamento (Tauri e dados ai-devstation) por compatibilidade, salvo migração explícita e testada. Não executar versões simultaneamente.
- Não criar atalhos/autostart ou modificar o HOME por scripts de manutenção de pacotes. APT/dpkg deve controlar a instalação, reinstalação, remoção e purge; remover um pacote não remove ferramentas gerenciadas, projetos, perfis, histórico, bancos ou versões diferentes. Nunca purgar versões antigas silenciosamente.
- Validar metadados e manifesto, testar ciclo dpkg isolado e, quando houver runner descartável, o ciclo APT real. O nome visível no Mintinstall pode ser derivado do nome técnico do pacote; não alterar o gerenciador de sistema para forçar o título nem declarar homologação visual sem teste real. Documentar como atualizar a lista de pacotes.

## Validação e segurança

- Execute os testes pertinentes (incluindo `python3 -m unittest discover -s tests -p 'test_*.py'`; Rust e interface quando o ambiente permitir).
- A homologação exige verificação real nos alvos Mint/Ubuntu; não inferir funcionamento real de simulação.
- O repositório é público. Não enviar chaves privadas, credenciais, tokens, logs sensíveis ou conteúdo pessoal.

## Planejamento de cada versão

Assim que o responsável definir uma nova versão, registre o plano em português em `docs/engineering/beta-X-Y.md` no GitHub antes da implementação. Inclua data, base, decisões, escopo, itens adiados, etapas, critérios de aceite, testes e próxima ação. Vincule o arquivo em STATUS.md. Preserve planos anteriores e atualize o plano da versão a cada decisão, etapa ou parada segura com evidências e pendências. Confirme a leitura remota e forneça o link. Planejamento não autoriza implementar nem publicar.
