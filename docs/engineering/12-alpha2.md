# Alpha 2 · Ensaio em VM descartável

14/12/2026 · 0.1.0-alpha.2 · Etapa 13 de 15. Homologação pendente.

O ensaio com a Alpha 1.1 no Mint 22.3 Cinnamon mostrou VS Code 1.150.0 e dois registros com uma etapa aprovada cada. O banco antigo não identifica qual foi instalação ou teste. A Alpha 2 identifica o editor pelo tipo de operação salvo e conserva os registros originais. A versão e a ação ficam disponíveis para novas operações quando o provedor confirma a presença do editor. Falhas anteriores a esse ponto podem ficar sem ação e versão. O histórico não divulga caminhos ou identificadores.

## Mudanças para conferir

- #30. Menu, abertura independente do terminal e atalho criado ao abrir o aplicativo ou iniciar sessão em desktops compatíveis com XDG. A pasta precisa existir. O atalho é um link que pode exigir autorização do desktop e pode ficar quebrado após a remoção do pacote. O instalador não modifica pastas pessoais como administrador.
- #31. Lista compacta A–Z por padrão, mais sete modos, ordenação persistente e detalhes. Download APT indica somente o arquivo do pacote candidato quando disponível. Tamanhos ausentes vão ao fim. Espaço instalado e tamanhos de outros canais continuam pendentes.
- #32. Manter zoom global, revisão compacta e simulação recolhida. O histórico das simulações continua separado do SQLite.
- #34. Cinco perfis e 141 opções de planejamento. Estudos inclui Oracle SQL Developer for VS Code, VS Code, HR e dependências de banco local. Remova HR para planejar conexão externa. SQLcl e Git são opcionais. A execução de Oracle, provisionamento HR, licenças, persistência e recursos ainda precisam de validação.
- #35. Após aprovação, uma extensão de teste temporária em perfil isolado abre e salva o documento de controle. O provedor confere o conteúdo. Sucesso fecha o diálogo, atualiza o inventário e mostra o resultado na Visão geral. Falha mantém o diagnóstico. Somente VS Code tem instalação real na interface.
- Python do sistema em /usr/bin passa a considerar o pacote específico da série, por exemplo python3.12, quando há correspondência com o pacote instalado. Verificar a revisão do APT na VM.

## Procedimento de aceitação

1. Guarde um snapshot com a Alpha 1.1 e feche o aplicativo. Confira SHA256SUMS em packaging/alpha2. A assinatura usa uma chave efêmera de ensaio e não estabelece uma identidade de distribuição.
2. Em Downloads, execute `sudo apt install ./ai-devstation_0.1.0-alpha.2_amd64.deb`. Abra pelo menu e confira a versão. Verifique o atalho e o retorno do prompt em outra abertura pelo terminal.
3. Consulte o histórico antigo. Selecione somente VS Code e use Testar sem reinstalar. Aguarde a janela fechar sem digitar. Confira versão, ação, resultado e histórico após reiniciar.
4. Em uma cópia limpa, valide instalação inicial, falha, repetição e preservação dos arquivos. Verifique o perfil de estudos, troca de modos, opções de zoom e teclado. Repetir em Ubuntu 24.04 GNOME.
5. Para voltar ao ambiente anterior, restaure o snapshot.

## Evidências locais

119 testes Rust, 23 Python e 44 Playwright passaram. Sonda JavaScript exercitada com API de editor simulada, inclusive recusa de documento alterado. Atalho e processo desacoplado testados com caminhos substituídos e pseudoterminal. Pacote instalado, reinstalado e removido via dpkg em raiz temporária com cópia de teste de propriedade do usuário e dependências ignoradas. Janela aberta em Xvfb 1280 × 800 com caminhos ajustados à extração. Estes ensaios não comprovam execução real da extensão no VS Code, resolução de dependências pelo Mint ou homologação em Cinnamon e GNOME.
