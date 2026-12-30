# Devstation Beta 2.22 — plano de trabalho
30/12/2026 · Base Beta 2.21 · 461f9ab2c26fc771893b94f21ef23c71f04369e5 · Sem pacote ou homologação.

## Decisões e critérios de aceite
1. Inventário e manutenção do OpenClaw. Reproduzir 2026.12.16 → 2026.12.24 com dados controlados, testar remoção, resíduos e cópias preservadas. Só oferecer atualização para instalação válida com destino aplicável. Separar referência pública do canal compatível. Preservar dados e instalação externa.
2. Perfis. Distinguir seleção, histórico e inventário. Mostrar contagem e estados instalado, parcial, incompleto, ausente e em verificação. Reparar somente faltantes sem remover dependências compartilhadas.
3. Progresso em todas as operações e estilos. Testar zoom, resoluções, temas claros e escuros disponíveis, janela normal e maximizada. Status inteiros, sem cortes, sobreposição ou quebra interna, rodapé alinhado e barras adaptáveis (#110).
4. Autenticação. Validar no Mint instalação inicial e remoção de perfil em português (#109, #112), eliminar confirmações redundantes (#115, #116), manter consentimento informado para acesso local, início automático e custos. Explicar contas pessoais, compartilhadas e GitHub, reutilizar autenticação válida.
5. OpenClaw + Subagentes. Um Orquestrador permanente, delegação sob demanda com skills, retorno e observabilidade no Adaptive e Control Room. Validar migração sem perda de configurações e sem Executor ou Revisor permanentes por padrão.
6. Regressão e entrega. Preservar Oracle completo, testar HR, reconexão e persistência após reinício. Rodar Python, Rust, interface e ciclo do pacote versionado em Mint/Ubuntu. Registrar evidências e limites antes de disponibilizar instalador.

Adiamentos — backup e restauração, múltiplos workspaces, agentes independentes (#117) e configuração avançada de provedores. Lite continua fora do escopo.

## Etapa 1 — inventário e manutenção
Em HOME temporário com arquivos reais do pacote 2026.12.16, a remoção normal arquivou o pacote e o inventário registrou ausência. Ao excluir apenas o link executável, a 2.21 ainda indicou presença. Após o ajuste, o estado ficou indeterminado sem ações automáticas. Isso não identifica o estado da VM original.

O catálogo consultava latest enquanto a instalação solicitava sempre 2026.12.16. Agora essa versão é a referência de manutenção gerenciada. Uma versão npm superior aparece para consulta. O plano rejeita troca pela mesma versão na atualização e impede downgrade. Não houve homologação de 2026.12.24.

Passaram 211 testes Python, incluindo seis novos com npm simulado e arquivos locais, 128 testes Rust, TypeScript e build Vite. Sem download real do npm, execução do Gateway ou validação gráfica em Mint. Identidade do pacote continua na base até o fechamento da versão.

Próxima ação — etapa 2, indicadores e reparação de perfis.
