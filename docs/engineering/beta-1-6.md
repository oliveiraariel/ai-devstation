# Beta 1.6 · 19/12/2026 · Em teste

Base utilizada — AI-DevStation-Beta-1.5-Fontes.zip e [pendências da 1.5](beta-1-5-pendencias.md) recuperadas de main. Este registro atualiza o estado daquele documento. A homologação continua pendente.

## Escopo e acompanhamento

1. Atalhos — política central em shortcuts.py para apps Flatpak do catálogo, VS Code e SQL Developer gerenciados. Comandos compatíveis exigem opção adicional. Uma operação confirmada reconcilia atalhos de terminal antigos pelo nome e checksum. Atalhos editados são preservados. Validar confiança no Cinnamon e GNOME.
2. Dependências — o plano mantém vínculos. Requisitos implícitos detectados aparecem desmarcados e protegidos. O executor reavalia o estado antes de instalar e preserva itens presentes. O usuário ainda pode selecionar diretamente uma ferramenta no catálogo. A classificação individual de incompatibilidades depende do provedor.
3. Oracle — validação do volume, FREEPDB1 em leitura e escrita, consulta de serviços do listener, tentativas limitadas para erros transitórios, login HR e sete tabelas. Scripts embarcados mantidos. Não foi possível reproduzir a falha original com banco real. Esquema parcial exige intervenção.
4. Acesso local — o atalho de área de trabalho gerenciado chama auxiliar independente do DevStation, verifica o banco e prepara a conexão hr antes de abrir. O executável original e atalhos externos não são alterados. Se houver conflito no perfil, verificar manualmente. Validar em primeiro uso, após reiniciar e offline.
5. Pós-instalação — verificação diferenciada para comandos com teste conhecido, SQL Developer, Oracle e HR. Sem teste automático, o resultado indica instalação e teste manual. Ainda falta validar todo o catálogo em máquinas reais.
6. Horário — antes da instalação, compara duas respostas HTTPS do Ubuntu e Mint com tolerância de cinco minutos e consulta sincronização local quando necessário. Não altera o relógio. Falta de rede por si só não indica data incorreta. Diagnóstico separado para índices futuros. Testar restauração de snapshot.
7. Interface — cartões mais compactos, duas fileiras e revisão visíveis na prévia em 1280 × 728.
8. Zoom — controle apenas na janela principal.
9. Evidências — 119 testes Rust e 107 Python aprovados. Compilação TypeScript, Vite, Tauri e CLI x86-64. Build em Debian 13 com metadados pkg-config locais para bibliotecas de execução. Prévia em Chromium headless. O servidor X de teste não abriu o socket neste ambiente. Sem teste da janela nativa, instalação real de perfis em Mint/Ubuntu, autenticação gráfica ou Podman real. Não declarar homologação.
10. Desinstalador pessoal — menu e Preferências, confirmação separada após fechar a aplicação. Remoção opcional de versões anteriores e linhas do histórico de operações. Preferências podem ser restauradas pelo aplicativo. Preserva perfis, recibos, projetos, ferramentas, credenciais e volumes. Instalação, reaplicação e remoção do ZIP testadas em HOME temporário pela rotina Python, incluindo validação desktop-file-validate e preservação de atalho particular.

## Verificação manual prioritária

- Extrair o ZIP pessoal e executar Instalar AI DevStation Beta 1.6 como usuário comum. Não misturar com instalação de sistema.
- Revisar Estudos, instalar, autorizar APT e conferir estado de cada item. Reaplicar e verificar a preservação. Testar relógio incorreto sem desativar autenticação de repositórios.
- Fechar o cliente, reabrir pelo atalho, testar hr no serviço FREEPDB1 e executar SELECT COUNT(*) FROM employees. Em uma base inicial sem alterações, conferir 107 registros.
- Testar desinstalação em ambiente descartável com e sem histórico e versões antigas.

SHA-256 do ZIP pessoal — 45cccea57f3e63396edd8fef746dc76ca3b818c9b543a356b234358d17d47d34
