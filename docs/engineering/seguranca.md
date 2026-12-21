# DOC-14 · Segurança e privacidade · ERS 0.1

> [Auditoria da Beta 2.9](auditoria-2-9.md) · Na Beta 2.9, revisar também a sessão privilegiada por operação [APT](beta-2-8.md), o vínculo ao volume [HR](beta-2-5.md) e as unidades de usuário [OpenClaw](beta-2-9.md). O token local fica em arquivo privado. A remoção pode preservar credenciais. Não anexar arquivos de conta, recibos brutos ou cópias dos bancos a relatos públicos. Validar novamente o Gateway após a alteração de telemetria.

[Especificação](03.md) · [Critérios](trace.json)

O operador controla alterações locais. O titular da conta consente com acessos externos. A interface comum permanece sem elevação. A autorização administrativa se restringe à ação e ao alvo apresentados. Catálogo, rede, saída dos instaladores e histórico não concedem autoridade.

| Risco | Controle e comportamento em falha | Verificação |
|---|---|---|
| Origem ou plano mudou | Validar origem e integridade antes de aplicar. Rejeitar revisão inconsistente, sem executar comandos livres do catálogo. Mudança requer nova prévia | RF-01, RF-03, RF-05 |
| Permissão indevida ou concorrência | Verificar alvo, ação permitida e consentimento antes de modificar. Em recusa ou ocupação, não repetir automaticamente | RF-07, RNF-07 |
| Perda de dados e falha de serviço | Preservar projetos, Python do sistema, credenciais e vínculos ativos. Bloquear limpeza com inventário incerto ou cópia obrigatória inválida | RF-09, RF-17, RF-18, RNF-09 |
| Exposição de conta ou cobrança | Fluxo oficial do provedor. Nunca pedir senha no aplicativo ou registrar tokens. Confirmar explicitamente cada teste com cota ou custo | RF-13, RF-15, RNF-02 |
| Sucesso indevido | Reconciliar versão e alvo. Rejeitar evidência antiga ou de outra execução | RF-11, RF-14, RF-16, RF-20 |

## Ciclo de dados

- **Inventário e relatórios** · Guardar localmente apenas metadados necessários à execução e auditoria. Restringir ao usuário e ocultar nome pessoal, caminhos privados, parâmetros sensíveis e conteúdo bruto de comandos ao compartilhar. Não enviar telemetria automática.
- **Autenticação** · Usar autorização do provedor sem copiar credenciais para catálogo, Git, histórico, backups ou exportações. Quando não for possível separar configuração e segredo, impedir a operação destrutiva dependente da cópia.
- **Recuperação** · Antes da mudança, identificar itens elegíveis, destino protegido, espaço, integridade e limites. Restaurar só após conferir a cópia e confirmar o alvo. Verificar o resultado. Se falhar, conservar material e sinalizar recuperação pendente.
- **Retenção** · Aplicar DEC-03. Listar itens, tamanho e dependências antes da exclusão. Excluir apenas itens encerrados selecionados e autorizados. Sem espaço, oferecer gestão manual sem descarte silencioso.

Riscos residuais incluem ferramentas externas que alteram o alvo durante a execução e indisponibilidade do provedor. Diante de incerteza, interromper a ação afetada e exigir nova leitura. Engenharia detalhará as fronteiras na arquitetura. Qualidade verificará os controles com dados sintéticos e máquinas descartáveis.
