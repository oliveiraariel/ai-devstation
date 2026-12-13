# Alpha 1 · Ensaio de instalação da etapa 13

Teste em VM descartável de Linux Mint 22.3 Cinnamon ou Ubuntu 24.04 GNOME, amd64. Faça um snapshot antes. Não substitua um ambiente de trabalho existente. O pacote de ensaio reúne janela e CLI para uma única instalação, sem serviço privilegiado. A separação dos pacotes de produção prevista na ADR-07 permanece pendente. Não há publicação estável nem atualização automática.

## Conferência e uso

Na pasta do arquivo, confira a soma com o valor recebido separadamente. Para conferir também a assinatura experimental, use os arquivos de [verificação](../../packaging/alpha1/) desta revisão, na mesma pasta. A chave é exclusiva deste ensaio, sem uma cadeia de confiança de produção.

```sh
base64 -d SHA256SUMS.sig.b64 > SHA256SUMS.sig
openssl pkeyutl -verify -pubin -inkey alpha1.pem -rawin -in SHA256SUMS -sigfile SHA256SUMS.sig && sha256sum -c SHA256SUMS
```

Prossiga apenas depois das duas verificações. Revise a lista de dependências do APT antes de confirmar. Interrompa se forem propostas remoções.

```sh
sudo apt install ./ai-devstation_0.1.0-alpha.1_amd64.deb
ai-devstation --version
```

Abra **AI DevStation** no menu como usuário comum ou execute `ai-devstation-desktop`. Confira o sistema e as versões em Visão geral, alterne perfis e reabra a janela para conferir preferências. O pacote não executa instalações do catálogo ao abrir. Para testar a única instalação gráfica real desta Alpha, siga o [cenário B](12-editor.md) em uma VM sem VS Code. Registre a abertura, edição, salvamento e reabertura de um arquivo, além de eventuais erros. O restante do catálogo serve para planejamento.

Para remover a janela e a CLI, feche o programa e execute `sudo apt remove ai-devstation`. Preferências, histórico, dependências e um eventual VS Code do usuário podem permanecer. Restaure o snapshot para desfazer o ensaio completo.

## Construção e testes

Use os pré-requisitos de compilação da [interface](../../desktop/README.md), Python 3.11+, desktop-file-utils, dpkg-dev e ferramentas GNU no Linux x86-64. Na raiz execute como usuário comum.

```sh
(cd desktop && npm ci)
bash packaging/build-deb.sh
bash packaging/test-deb.sh
apt-get -s install ./target/packages/ai-devstation_0.1.0-alpha.1_amd64.deb
```

O nome externo usa SemVer. O campo Version contém `0.1.0~alpha.1` para ordenar antes de 0.1.0 no APT. As somas assinadas identificam apenas o artefato entregue. Uma nova compilação pode gerar bytes diferentes.

## Evidências e limites


- Regressão em Debian 13 x86-64 em 13/12/2026. Passaram 118 testes Rust, 23 Python e 41 Playwright. O HTML continua sem executor real.
- Pacote original com seis arquivos, sem scripts de manutenção. Assinatura experimental Ed25519 da lista de somas e SHA-256 verificados. Atalho validado por desktop-file-validate.
- APT simulado contra índices assinados do Ubuntu Noble main e universe amd64 com estado vazio e sem recomendações. A resolução chegou à configuração da Alpha. Os símbolos externos obrigatórios da janela (596) e CLI (156) constam nas bibliotecas diretas extraídas do Noble. Misturar as bibliotecas do Noble com as transitivas do Debian deixou dependências incompatíveis. O teste estático não comprova execução no Ubuntu.
- O contêiner recusa atribuir propriedade a root. Usamos `TEST_USER_OWNED=1 bash packaging/test-deb.sh` para reempacotar uma cópia com dono local. Em raiz temporária com dependências ignoradas no dpkg, passaram instalação, reinstalação, conferência dos arquivos contra o manifesto original, versão da CLI, roteiro do editor e remoção mantendo o arquivo pessoal de controle.
- O lançamento via GIO usou o atalho e o executável extraídos do pacote original em Xvfb no Debian. A janela exibiu o inventário local. Houve aviso de restrição de interfaces de rede. Integração nos menus Cinnamon e GNOME, instalação administrativa e uso completo do editor continuam pendentes. Homologação em 0/8.
