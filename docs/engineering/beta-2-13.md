# DevStation Beta 2.13 em desenvolvimento

26/12/2026 · [Plano de oito etapas](beta-2-13-plano.md) · Etapa 2

## Consultar sessões

Na Visão geral, no painel OpenClaw Workspace, use **Consultar sessões**. A leitura local funciona inclusive com o Gateway indisponível. O painel conta registros por agente, incluindo arquivados. Os totais de arquivamento e vínculo com projetos podem se sobrepor. São contagens de sessões, não de mensagens ou projetos distintos. A consulta considera o diretório padrão do usuário Linux e os bancos SQLite de agentes presentes no disco, inclusive agentes fora da seleção atual. Ela não abre transcrições, move dados nem altera filtros.

Se houver registros, abra Sessões no OpenClaw, selecione Todas, retire filtros, alterne o agente e verifique Projetos. Se o banco estiver vazio ou ausente, confira se o Gateway roda no mesmo computador, com o mesmo usuário e o mesmo diretório de estado. O alerta de ambiente alternativo cobre variáveis visíveis ao DevStation. Um serviço iniciado com outras variáveis pode usar outra base. Índices antigos, esquemas incompatíveis e falhas de leitura exigem verificação separada. Não apague a instalação anterior.

## Atualizar skills

No perfil gerenciado da Beta 2.12, use Reparar após encerrar tarefas em execução. O DevStation compara o conteúdo com a revisão conhecida, valida a nova cópia e troca diretórios de forma atômica no Linux. A versão anterior fica em `workspace/skills-2.12.saved`. Em caso de interrupção entre a troca e a gravação do marcador, repita Reparar. Divergências locais ou falta de suporte à troca bloqueiam a substituição. Não remova manualmente os arquivos. A proteção cobre a troca das skills. Ela não desfaz outras operações de manutenção do perfil.

[Skill 1.1.2](https://github.com/oliveiraariel/ariel-agent-skills/pull/46) e registro atualizados juntos. Os destinos de documentação do projeto agora são descritos como exemplos. A revisão verificada e seu SHA-256 constam em `desktop/src-tauri/src/workspace.py`. Instalações legadas em workspace-2.9 continuam isoladas.

## Evidências e limites

- O verificador do OpenClaw 2026.12.16 apontou duas referências ausentes antes da correção e zero depois, nas 25 skills do repositório. Os validadores de registro e Bridge passaram. A diferença para as 27 entradas observadas no notebook exige inventário naquela máquina.
- Em HOME temporário, o Gateway criou uma sessão do Orquestrador. Após reiniciar e aguardar o bloqueio da instância anterior expirar, o Gateway arquivou a sessão e criou outra do Executor. A leitura do DevStation encontrou duas sessões, uma arquivada, nos dois bancos. O vínculo a projetos foi testado com dados sintéticos. Houve avisos de inicialização do catálogo de modelos no ambiente isolado. Nenhuma inferência ou recuperação de mensagens pessoais foi realizada.
- Instalação limpa das skills e migração da árvore real da 2.12 com download Git da revisão d7d8a58 produziram o mesmo digest. Testes de alteração local, link simbólico, falha de gravação e retomada passaram.
- 147 testes Python, 119 Rust e 78 Playwright aprovados. Interface compilada e testada em prévia, com integração nativa simulada. A CLI foi compilada em desenvolvimento. O ambiente não dispõe de webkit2gtk-4.1 para o aplicativo Tauri. Compilação final, instaladores e homologação de instalação e atualização completas em Mint e Ubuntu permanecem na etapa 8.
