-- 001: base relacional. Executar dentro da transação do migrador.

CREATE TABLE Estacao (
    id INTEGER PRIMARY KEY CHECK (id > 0),
    referencia TEXT NOT NULL CHECK (length(trim(referencia)) > 0),
    nome TEXT NOT NULL CHECK (length(trim(nome)) > 0),
    contexto TEXT NOT NULL CHECK (length(trim(contexto)) > 0),
    UNIQUE (referencia)
) STRICT;

CREATE TABLE Inventario (
    id INTEGER PRIMARY KEY CHECK (id > 0),
    estacao_id INTEGER NOT NULL REFERENCES Estacao(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    instante INTEGER NOT NULL CHECK (instante >= 0),
    distribuicao TEXT CHECK (length(trim(distribuicao)) > 0),
    versao TEXT CHECK (length(trim(versao)) > 0),
    arquitetura TEXT CHECK (length(trim(arquitetura)) > 0),
    desktop TEXT CHECK (length(trim(desktop)) > 0),
    cobertura TEXT NOT NULL CHECK (length(trim(cobertura)) > 0),
    sequencia INTEGER NOT NULL CHECK (sequencia > 0),
    UNIQUE (estacao_id, sequencia)
) STRICT;

CREATE TABLE Ferramenta (
    id INTEGER PRIMARY KEY CHECK (id > 0),
    codigo TEXT NOT NULL CHECK (length(trim(codigo)) > 0),
    nome TEXT NOT NULL CHECK (length(trim(nome)) > 0),
    finalidade TEXT NOT NULL CHECK (length(trim(finalidade)) > 0),
    categoria TEXT NOT NULL CHECK (length(trim(categoria)) > 0),
    UNIQUE (codigo)
) STRICT;

CREATE TABLE Oferta (
    id INTEGER PRIMARY KEY CHECK (id > 0),
    ferramenta_id INTEGER NOT NULL REFERENCES Ferramenta(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    versao TEXT NOT NULL CHECK (length(trim(versao)) > 0),
    plataforma TEXT NOT NULL CHECK (length(trim(plataforma)) > 0),
    origem TEXT NOT NULL CHECK (length(trim(origem)) > 0),
    revisao_catalogo TEXT NOT NULL CHECK (length(trim(revisao_catalogo)) > 0),
    integridade TEXT NOT NULL CHECK (length(trim(integridade)) > 0),
    procedencia TEXT NOT NULL CHECK (length(trim(procedencia)) > 0),
    UNIQUE (ferramenta_id, versao, plataforma, origem, revisao_catalogo)
) STRICT;

CREATE TABLE Instalacao (
    id INTEGER PRIMARY KEY CHECK (id > 0),
    estacao_id INTEGER NOT NULL REFERENCES Estacao(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    ferramenta_id INTEGER NOT NULL REFERENCES Ferramenta(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    tentativa_origem_id INTEGER REFERENCES Tentativa(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    origem TEXT NOT NULL CHECK (length(trim(origem)) > 0),
    caminho TEXT NOT NULL CHECK (length(trim(caminho)) > 0),
    gestao TEXT NOT NULL CHECK (gestao IN ('externa', 'gerenciada')),
    inicio INTEGER NOT NULL CHECK (inicio >= 0),
    fim INTEGER CHECK (fim >= 0),
    geracao INTEGER NOT NULL CHECK (geracao > 0),
    UNIQUE (estacao_id, caminho, geracao),
    CHECK (fim >= inicio)
) STRICT;

CREATE TABLE Observacao (
    id INTEGER PRIMARY KEY CHECK (id > 0),
    inventario_id INTEGER NOT NULL REFERENCES Inventario(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    ferramenta_id INTEGER NOT NULL REFERENCES Ferramenta(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    instalacao_id INTEGER REFERENCES Instalacao(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    estado TEXT NOT NULL CHECK (estado IN ('presente', 'ausente', 'desconhecido')),
    versao TEXT CHECK (length(trim(versao)) > 0),
    caminho TEXT CHECK (length(trim(caminho)) > 0),
    instante INTEGER NOT NULL CHECK (instante >= 0),
    certeza TEXT NOT NULL CHECK (length(trim(certeza)) > 0),
    ordem INTEGER NOT NULL CHECK (ordem > 0),
    UNIQUE (inventario_id, ordem),
    CHECK (estado <> 'ausente' OR instalacao_id IS NULL)
) STRICT;

CREATE TABLE Servico (
    id INTEGER PRIMARY KEY CHECK (id > 0),
    estacao_id INTEGER NOT NULL REFERENCES Estacao(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    nome TEXT NOT NULL CHECK (length(trim(nome)) > 0),
    escopo TEXT NOT NULL CHECK (length(trim(escopo)) > 0),
    inicio INTEGER NOT NULL CHECK (inicio >= 0),
    fim INTEGER CHECK (fim >= 0),
    geracao INTEGER NOT NULL CHECK (geracao > 0),
    UNIQUE (estacao_id, escopo, nome, geracao),
    CHECK (fim >= inicio)
) STRICT;

CREATE TABLE Vinculo (
    id INTEGER PRIMARY KEY CHECK (id > 0),
    inventario_id INTEGER NOT NULL REFERENCES Inventario(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    servico_id INTEGER NOT NULL REFERENCES Servico(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    instalacao_id INTEGER REFERENCES Instalacao(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    funcao TEXT NOT NULL CHECK (length(trim(funcao)) > 0),
    caminho TEXT CHECK (length(trim(caminho)) > 0),
    resolucao TEXT NOT NULL CHECK (resolucao IN ('resolvido', 'desconhecido')),
    posicao INTEGER NOT NULL CHECK (posicao > 0),
    UNIQUE (inventario_id, servico_id, funcao, posicao),
    CHECK ((resolucao = 'resolvido') = (instalacao_id IS NOT NULL))
) STRICT;

CREATE TABLE Perfil (
    id INTEGER PRIMARY KEY CHECK (id > 0),
    codigo TEXT NOT NULL CHECK (length(trim(codigo)) > 0),
    versao TEXT NOT NULL CHECK (length(trim(versao)) > 0),
    nome TEXT NOT NULL CHECK (length(trim(nome)) > 0),
    estado TEXT NOT NULL CHECK (estado IN ('rascunho', 'publicado', 'retirado')),
    UNIQUE (codigo, versao)
) STRICT;

CREATE TABLE Plano (
    id INTEGER PRIMARY KEY CHECK (id > 0),
    estacao_id INTEGER NOT NULL REFERENCES Estacao(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    perfil_id INTEGER REFERENCES Perfil(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    objetivo TEXT NOT NULL CHECK (length(trim(objetivo)) > 0),
    modo_inicial TEXT NOT NULL CHECK (length(trim(modo_inicial)) > 0),
    criado_em INTEGER NOT NULL CHECK (criado_em >= 0)
) STRICT;

CREATE TABLE Revisao (
    id INTEGER PRIMARY KEY CHECK (id > 0),
    plano_id INTEGER NOT NULL REFERENCES Plano(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    inventario_id INTEGER NOT NULL REFERENCES Inventario(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    instante INTEGER NOT NULL CHECK (instante >= 0),
    estado TEXT NOT NULL CHECK (estado IN ('em_elaboracao', 'em_revisao', 'confirmada', 'superada')),
    motivo TEXT CHECK (length(trim(motivo)) > 0),
    numero INTEGER NOT NULL CHECK (numero > 0),
    UNIQUE (plano_id, numero)
) STRICT;

CREATE TABLE Passo (
    id INTEGER PRIMARY KEY CHECK (id > 0),
    revisao_id INTEGER NOT NULL REFERENCES Revisao(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    oferta_id INTEGER REFERENCES Oferta(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    instalacao_id INTEGER REFERENCES Instalacao(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    acao TEXT NOT NULL CHECK (length(trim(acao)) > 0),
    alvo TEXT NOT NULL CHECK (length(trim(alvo)) > 0),
    efeito TEXT NOT NULL CHECK (length(trim(efeito)) > 0),
    privilegio TEXT NOT NULL CHECK (length(trim(privilegio)) > 0),
    categoria TEXT NOT NULL CHECK (length(trim(categoria)) > 0),
    selecao TEXT NOT NULL CHECK (length(trim(selecao)) > 0),
    codigo TEXT NOT NULL CHECK (length(trim(codigo)) > 0),
    UNIQUE (revisao_id, codigo)
) STRICT;

CREATE TABLE Verificacao (
    id INTEGER PRIMARY KEY CHECK (id > 0),
    revisao_id INTEGER NOT NULL REFERENCES Revisao(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    objetivo TEXT NOT NULL CHECK (length(trim(objetivo)) > 0),
    condicao TEXT NOT NULL CHECK (length(trim(condicao)) > 0),
    categoria TEXT NOT NULL CHECK (length(trim(categoria)) > 0),
    obrigatoria INTEGER NOT NULL CHECK (obrigatoria IN (0, 1)),
    codigo TEXT NOT NULL CHECK (length(trim(codigo)) > 0),
    UNIQUE (revisao_id, codigo)
) STRICT;

CREATE TABLE Decisao (
    id INTEGER PRIMARY KEY CHECK (id > 0),
    revisao_id INTEGER NOT NULL REFERENCES Revisao(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    passo_id INTEGER REFERENCES Passo(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    execucao_id INTEGER REFERENCES Execucao(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    instante INTEGER NOT NULL CHECK (instante >= 0),
    papel TEXT NOT NULL CHECK (length(trim(papel)) > 0),
    finalidade TEXT NOT NULL CHECK (length(trim(finalidade)) > 0),
    alcance TEXT NOT NULL CHECK (length(trim(alcance)) > 0),
    resposta TEXT NOT NULL CHECK (resposta IN ('concedida', 'recusada')),
    expira_em INTEGER CHECK (expira_em >= 0),
    consumida_em INTEGER CHECK (consumida_em >= 0),
    referencia TEXT NOT NULL CHECK (length(trim(referencia)) > 0),
    UNIQUE (referencia),
    CHECK (expira_em >= instante),
    CHECK (consumida_em >= instante),
    CHECK (consumida_em < expira_em),
    CHECK (consumida_em IS NULL OR resposta = 'concedida'),
    CHECK (finalidade <> 'cota' OR (passo_id IS NOT NULL AND execucao_id IS NOT NULL AND papel = 'titular'))
) STRICT;

CREATE TABLE Execucao (
    id INTEGER PRIMARY KEY CHECK (id > 0),
    revisao_id INTEGER NOT NULL REFERENCES Revisao(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    inicio INTEGER NOT NULL CHECK (inicio >= 0),
    modo TEXT NOT NULL CHECK (length(trim(modo)) > 0),
    estado TEXT NOT NULL CHECK (estado IN ('aguardando', 'em_curso', 'pausada', 'cancelamento_solicitado', 'interrompida', 'encerrada')),
    fim INTEGER CHECK (fim >= 0),
    motivo TEXT CHECK (length(trim(motivo)) > 0),
    referencia TEXT NOT NULL CHECK (length(trim(referencia)) > 0),
    UNIQUE (referencia),
    CHECK ((estado = 'encerrada') = (fim IS NOT NULL)),
    CHECK ((fim IS NULL) = (motivo IS NULL)),
    CHECK (fim >= inicio)
) STRICT;

CREATE TABLE Tentativa (
    id INTEGER PRIMARY KEY CHECK (id > 0),
    execucao_id INTEGER NOT NULL REFERENCES Execucao(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    passo_id INTEGER NOT NULL REFERENCES Passo(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    inicio INTEGER NOT NULL CHECK (inicio >= 0),
    fim INTEGER CHECK (fim >= 0),
    resultado TEXT CHECK (length(trim(resultado)) > 0),
    motivo TEXT CHECK (length(trim(motivo)) > 0),
    numero INTEGER NOT NULL CHECK (numero > 0),
    UNIQUE (execucao_id, passo_id, numero),
    CHECK (fim >= inicio)
) STRICT;

CREATE TABLE Evidencia (
    id INTEGER PRIMARY KEY CHECK (id > 0),
    tentativa_id INTEGER NOT NULL REFERENCES Tentativa(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    verificacao_id INTEGER NOT NULL REFERENCES Verificacao(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    instante INTEGER NOT NULL CHECK (instante >= 0),
    resultado TEXT NOT NULL CHECK (resultado IN ('aprovado', 'falhou', 'inconclusivo')),
    alvo TEXT NOT NULL CHECK (length(trim(alvo)) > 0),
    versao TEXT CHECK (length(trim(versao)) > 0),
    contexto TEXT NOT NULL CHECK (length(trim(contexto)) > 0),
    tarefa_externa TEXT CHECK (length(trim(tarefa_externa)) > 0),
    ordem INTEGER NOT NULL CHECK (ordem > 0),
    UNIQUE (tentativa_id, verificacao_id, ordem)
) STRICT;

CREATE TABLE Copia (
    id INTEGER PRIMARY KEY CHECK (id > 0),
    tentativa_criadora_id INTEGER NOT NULL REFERENCES Tentativa(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    instante INTEGER NOT NULL CHECK (instante >= 0),
    alcance TEXT NOT NULL CHECK (length(trim(alcance)) > 0),
    tamanho INTEGER NOT NULL CHECK (tamanho >= 0),
    integridade TEXT NOT NULL CHECK (length(trim(integridade)) > 0),
    protecao TEXT NOT NULL CHECK (protecao IN ('ativa', 'elegivel', 'descartada')),
    localizador TEXT CHECK (length(trim(localizador)) > 0),
    descarte_em INTEGER CHECK (descarte_em >= 0),
    referencia TEXT NOT NULL CHECK (length(trim(referencia)) > 0),
    UNIQUE (referencia),
    CHECK ((protecao = 'descartada') = (descarte_em IS NOT NULL)),
    CHECK ((descarte_em IS NULL) = (localizador IS NOT NULL)),
    CHECK (descarte_em >= instante)
) STRICT;

CREATE TABLE Relatorio (
    id INTEGER PRIMARY KEY CHECK (id > 0),
    execucao_id INTEGER NOT NULL REFERENCES Execucao(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    instante INTEGER NOT NULL CHECK (instante >= 0),
    resumo TEXT NOT NULL CHECK (length(trim(resumo)) > 0),
    tamanho INTEGER NOT NULL CHECK (tamanho >= 0),
    edicao INTEGER NOT NULL CHECK (edicao > 0),
    UNIQUE (execucao_id, edicao)
) STRICT;

CREATE TABLE PerfilFerramenta (
    perfil_id INTEGER NOT NULL REFERENCES Perfil(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    ferramenta_id INTEGER NOT NULL REFERENCES Ferramenta(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    PRIMARY KEY (perfil_id, ferramenta_id)
) STRICT;

CREATE TABLE Dependencia (
    dependente_id INTEGER NOT NULL REFERENCES Passo(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    requisito_id INTEGER NOT NULL REFERENCES Passo(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    PRIMARY KEY (dependente_id, requisito_id),
    CHECK (dependente_id <> requisito_id)
) STRICT;

CREATE TABLE PassoVerificacao (
    passo_id INTEGER NOT NULL REFERENCES Passo(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    verificacao_id INTEGER NOT NULL REFERENCES Verificacao(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    PRIMARY KEY (passo_id, verificacao_id)
) STRICT;

CREATE TABLE Restauracao (
    tentativa_id INTEGER NOT NULL REFERENCES Tentativa(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    copia_id INTEGER NOT NULL REFERENCES Copia(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    PRIMARY KEY (tentativa_id, copia_id)
) STRICT;

CREATE TABLE CopiaInstalacao (
    copia_id INTEGER NOT NULL REFERENCES Copia(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    instalacao_id INTEGER NOT NULL REFERENCES Instalacao(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    PRIMARY KEY (copia_id, instalacao_id)
) STRICT;

CREATE UNIQUE INDEX uq_instalacao_ativa ON Instalacao(estacao_id, caminho) WHERE fim IS NULL;
CREATE UNIQUE INDEX uq_servico_ativo ON Servico(estacao_id, escopo, nome) WHERE fim IS NULL;

CREATE TRIGGER fixa_Estacao BEFORE UPDATE ON Estacao
WHEN NEW.id IS NOT OLD.id
BEGIN
    SELECT RAISE(ABORT, 'identidade ou fato imutavel: Estacao');
END;

CREATE TRIGGER fixa_Inventario BEFORE UPDATE ON Inventario
WHEN NEW.id IS NOT OLD.id OR
     NEW.estacao_id IS NOT OLD.estacao_id OR
     NEW.instante IS NOT OLD.instante OR
     NEW.distribuicao IS NOT OLD.distribuicao OR
     NEW.versao IS NOT OLD.versao OR
     NEW.arquitetura IS NOT OLD.arquitetura OR
     NEW.desktop IS NOT OLD.desktop OR
     NEW.cobertura IS NOT OLD.cobertura OR
     NEW.sequencia IS NOT OLD.sequencia
BEGIN
    SELECT RAISE(ABORT, 'identidade ou fato imutavel: Inventario');
END;

CREATE TRIGGER fixa_Ferramenta BEFORE UPDATE ON Ferramenta
WHEN NEW.id IS NOT OLD.id
BEGIN
    SELECT RAISE(ABORT, 'identidade ou fato imutavel: Ferramenta');
END;

CREATE TRIGGER fixa_Oferta BEFORE UPDATE ON Oferta
WHEN NEW.id IS NOT OLD.id OR
     NEW.ferramenta_id IS NOT OLD.ferramenta_id OR
     NEW.versao IS NOT OLD.versao OR
     NEW.plataforma IS NOT OLD.plataforma OR
     NEW.origem IS NOT OLD.origem OR
     NEW.revisao_catalogo IS NOT OLD.revisao_catalogo OR
     NEW.integridade IS NOT OLD.integridade OR
     NEW.procedencia IS NOT OLD.procedencia
BEGIN
    SELECT RAISE(ABORT, 'identidade ou fato imutavel: Oferta');
END;

CREATE TRIGGER fixa_Instalacao BEFORE UPDATE ON Instalacao
WHEN NEW.id IS NOT OLD.id OR
     NEW.estacao_id IS NOT OLD.estacao_id OR
     NEW.ferramenta_id IS NOT OLD.ferramenta_id OR
     NEW.tentativa_origem_id IS NOT OLD.tentativa_origem_id OR
     NEW.inicio IS NOT OLD.inicio OR
     NEW.geracao IS NOT OLD.geracao OR
     NEW.caminho IS NOT OLD.caminho
BEGIN
    SELECT RAISE(ABORT, 'identidade ou fato imutavel: Instalacao');
END;

CREATE TRIGGER fixa_Observacao BEFORE UPDATE ON Observacao
WHEN NEW.id IS NOT OLD.id OR
     NEW.inventario_id IS NOT OLD.inventario_id OR
     NEW.ferramenta_id IS NOT OLD.ferramenta_id OR
     NEW.instalacao_id IS NOT OLD.instalacao_id OR
     NEW.estado IS NOT OLD.estado OR
     NEW.versao IS NOT OLD.versao OR
     NEW.caminho IS NOT OLD.caminho OR
     NEW.instante IS NOT OLD.instante OR
     NEW.certeza IS NOT OLD.certeza OR
     NEW.ordem IS NOT OLD.ordem
BEGIN
    SELECT RAISE(ABORT, 'identidade ou fato imutavel: Observacao');
END;

CREATE TRIGGER fixa_Servico BEFORE UPDATE ON Servico
WHEN NEW.id IS NOT OLD.id OR
     NEW.estacao_id IS NOT OLD.estacao_id OR
     NEW.inicio IS NOT OLD.inicio OR
     NEW.geracao IS NOT OLD.geracao OR
     NEW.escopo IS NOT OLD.escopo OR
     NEW.nome IS NOT OLD.nome
BEGIN
    SELECT RAISE(ABORT, 'identidade ou fato imutavel: Servico');
END;

CREATE TRIGGER fixa_Vinculo BEFORE UPDATE ON Vinculo
WHEN NEW.id IS NOT OLD.id OR
     NEW.inventario_id IS NOT OLD.inventario_id OR
     NEW.servico_id IS NOT OLD.servico_id OR
     NEW.instalacao_id IS NOT OLD.instalacao_id OR
     NEW.funcao IS NOT OLD.funcao OR
     NEW.caminho IS NOT OLD.caminho OR
     NEW.resolucao IS NOT OLD.resolucao OR
     NEW.posicao IS NOT OLD.posicao
BEGIN
    SELECT RAISE(ABORT, 'identidade ou fato imutavel: Vinculo');
END;

CREATE TRIGGER fixa_Perfil BEFORE UPDATE ON Perfil
WHEN NEW.id IS NOT OLD.id
BEGIN
    SELECT RAISE(ABORT, 'identidade ou fato imutavel: Perfil');
END;

CREATE TRIGGER fixa_Plano BEFORE UPDATE ON Plano
WHEN NEW.id IS NOT OLD.id OR
     NEW.estacao_id IS NOT OLD.estacao_id OR
     NEW.perfil_id IS NOT OLD.perfil_id
BEGIN
    SELECT RAISE(ABORT, 'identidade ou fato imutavel: Plano');
END;

CREATE TRIGGER fixa_Revisao BEFORE UPDATE ON Revisao
WHEN NEW.id IS NOT OLD.id OR
     NEW.plano_id IS NOT OLD.plano_id OR
     NEW.inventario_id IS NOT OLD.inventario_id OR
     NEW.instante IS NOT OLD.instante OR
     NEW.motivo IS NOT OLD.motivo OR
     NEW.numero IS NOT OLD.numero
BEGIN
    SELECT RAISE(ABORT, 'identidade ou fato imutavel: Revisao');
END;

CREATE TRIGGER fixa_Passo BEFORE UPDATE ON Passo
WHEN NEW.id IS NOT OLD.id OR
     NEW.revisao_id IS NOT OLD.revisao_id OR
     NEW.oferta_id IS NOT OLD.oferta_id OR
     NEW.instalacao_id IS NOT OLD.instalacao_id OR
     NEW.acao IS NOT OLD.acao OR
     NEW.alvo IS NOT OLD.alvo OR
     NEW.efeito IS NOT OLD.efeito OR
     NEW.privilegio IS NOT OLD.privilegio OR
     NEW.categoria IS NOT OLD.categoria OR
     NEW.selecao IS NOT OLD.selecao OR
     NEW.codigo IS NOT OLD.codigo
BEGIN
    SELECT RAISE(ABORT, 'identidade ou fato imutavel: Passo');
END;

CREATE TRIGGER fixa_Verificacao BEFORE UPDATE ON Verificacao
WHEN NEW.id IS NOT OLD.id OR
     NEW.revisao_id IS NOT OLD.revisao_id OR
     NEW.objetivo IS NOT OLD.objetivo OR
     NEW.condicao IS NOT OLD.condicao OR
     NEW.categoria IS NOT OLD.categoria OR
     NEW.obrigatoria IS NOT OLD.obrigatoria OR
     NEW.codigo IS NOT OLD.codigo
BEGIN
    SELECT RAISE(ABORT, 'identidade ou fato imutavel: Verificacao');
END;

CREATE TRIGGER fixa_Decisao BEFORE UPDATE ON Decisao
WHEN NEW.id IS NOT OLD.id OR
     NEW.revisao_id IS NOT OLD.revisao_id OR
     NEW.passo_id IS NOT OLD.passo_id OR
     NEW.execucao_id IS NOT OLD.execucao_id OR
     NEW.instante IS NOT OLD.instante OR
     NEW.papel IS NOT OLD.papel OR
     NEW.finalidade IS NOT OLD.finalidade OR
     NEW.alcance IS NOT OLD.alcance OR
     NEW.resposta IS NOT OLD.resposta OR
     NEW.expira_em IS NOT OLD.expira_em OR
     NEW.referencia IS NOT OLD.referencia
BEGIN
    SELECT RAISE(ABORT, 'identidade ou fato imutavel: Decisao');
END;

CREATE TRIGGER fixa_Execucao BEFORE UPDATE ON Execucao
WHEN NEW.id IS NOT OLD.id OR
     NEW.revisao_id IS NOT OLD.revisao_id OR
     NEW.referencia IS NOT OLD.referencia
BEGIN
    SELECT RAISE(ABORT, 'identidade ou fato imutavel: Execucao');
END;

CREATE TRIGGER fixa_Tentativa BEFORE UPDATE ON Tentativa
WHEN NEW.id IS NOT OLD.id OR
     NEW.execucao_id IS NOT OLD.execucao_id OR
     NEW.passo_id IS NOT OLD.passo_id OR
     NEW.numero IS NOT OLD.numero
BEGIN
    SELECT RAISE(ABORT, 'identidade ou fato imutavel: Tentativa');
END;

CREATE TRIGGER fixa_Evidencia BEFORE UPDATE ON Evidencia
WHEN NEW.id IS NOT OLD.id OR
     NEW.tentativa_id IS NOT OLD.tentativa_id OR
     NEW.verificacao_id IS NOT OLD.verificacao_id OR
     NEW.instante IS NOT OLD.instante OR
     NEW.resultado IS NOT OLD.resultado OR
     NEW.alvo IS NOT OLD.alvo OR
     NEW.versao IS NOT OLD.versao OR
     NEW.contexto IS NOT OLD.contexto OR
     NEW.tarefa_externa IS NOT OLD.tarefa_externa OR
     NEW.ordem IS NOT OLD.ordem
BEGIN
    SELECT RAISE(ABORT, 'identidade ou fato imutavel: Evidencia');
END;

CREATE TRIGGER fixa_Copia BEFORE UPDATE ON Copia
WHEN NEW.id IS NOT OLD.id OR
     NEW.tentativa_criadora_id IS NOT OLD.tentativa_criadora_id OR
     NEW.referencia IS NOT OLD.referencia
BEGIN
    SELECT RAISE(ABORT, 'identidade ou fato imutavel: Copia');
END;

CREATE TRIGGER fixa_Relatorio BEFORE UPDATE ON Relatorio
WHEN NEW.id IS NOT OLD.id OR
     NEW.execucao_id IS NOT OLD.execucao_id OR
     NEW.instante IS NOT OLD.instante OR
     NEW.resumo IS NOT OLD.resumo OR
     NEW.tamanho IS NOT OLD.tamanho OR
     NEW.edicao IS NOT OLD.edicao
BEGIN
    SELECT RAISE(ABORT, 'identidade ou fato imutavel: Relatorio');
END;

CREATE TRIGGER fixa_PerfilFerramenta BEFORE UPDATE ON PerfilFerramenta
WHEN NEW.perfil_id IS NOT OLD.perfil_id OR
     NEW.ferramenta_id IS NOT OLD.ferramenta_id
BEGIN
    SELECT RAISE(ABORT, 'identidade ou fato imutavel: PerfilFerramenta');
END;

CREATE TRIGGER fixa_Dependencia BEFORE UPDATE ON Dependencia
WHEN NEW.dependente_id IS NOT OLD.dependente_id OR
     NEW.requisito_id IS NOT OLD.requisito_id
BEGIN
    SELECT RAISE(ABORT, 'identidade ou fato imutavel: Dependencia');
END;

CREATE TRIGGER fixa_PassoVerificacao BEFORE UPDATE ON PassoVerificacao
WHEN NEW.passo_id IS NOT OLD.passo_id OR
     NEW.verificacao_id IS NOT OLD.verificacao_id
BEGIN
    SELECT RAISE(ABORT, 'identidade ou fato imutavel: PassoVerificacao');
END;

CREATE TRIGGER fixa_Restauracao BEFORE UPDATE ON Restauracao
WHEN NEW.tentativa_id IS NOT OLD.tentativa_id OR
     NEW.copia_id IS NOT OLD.copia_id
BEGIN
    SELECT RAISE(ABORT, 'identidade ou fato imutavel: Restauracao');
END;

CREATE TRIGGER fixa_CopiaInstalacao BEFORE UPDATE ON CopiaInstalacao
WHEN NEW.copia_id IS NOT OLD.copia_id OR
     NEW.instalacao_id IS NOT OLD.instalacao_id
BEGIN
    SELECT RAISE(ABORT, 'identidade ou fato imutavel: CopiaInstalacao');
END;

-- Escopo das relações históricas. As referências ficam fixas após a inserção.
CREATE TRIGGER confere_observacao BEFORE INSERT ON Observacao
WHEN NEW.instalacao_id IS NOT NULL AND NOT EXISTS (
    SELECT 1 FROM Instalacao i JOIN Inventario v ON i.estacao_id = v.estacao_id
    WHERE i.id = NEW.instalacao_id AND v.id = NEW.inventario_id
      AND i.ferramenta_id = NEW.ferramenta_id)
BEGIN
    SELECT RAISE(ABORT, 'observacao fora do alvo');
END;

CREATE TRIGGER confere_vinculo BEFORE INSERT ON Vinculo
WHEN NOT EXISTS (
    SELECT 1 FROM Inventario v JOIN Servico s ON s.estacao_id = v.estacao_id
    WHERE s.id = NEW.servico_id AND v.id = NEW.inventario_id
      AND (NEW.instalacao_id IS NULL OR v.estacao_id =
           (SELECT estacao_id FROM Instalacao WHERE id = NEW.instalacao_id)))
BEGIN
    SELECT RAISE(ABORT, 'vinculo fora do alvo');
END;

CREATE TRIGGER confere_revisao BEFORE INSERT ON Revisao
WHEN (SELECT estacao_id FROM Plano WHERE id = NEW.plano_id)
  <> (SELECT estacao_id FROM Inventario WHERE id = NEW.inventario_id)
BEGIN
    SELECT RAISE(ABORT, 'inventario de outra estacao');
END;

CREATE TRIGGER confere_passo BEFORE INSERT ON Passo
WHEN NEW.instalacao_id IS NOT NULL AND NOT EXISTS (
    SELECT 1 FROM Revisao r JOIN Plano p ON p.id = r.plano_id
    JOIN Instalacao i ON i.estacao_id = p.estacao_id
    WHERE r.id = NEW.revisao_id AND i.id = NEW.instalacao_id
      AND (NEW.oferta_id IS NULL OR i.ferramenta_id =
           (SELECT ferramenta_id FROM Oferta WHERE id = NEW.oferta_id)))
BEGIN
    SELECT RAISE(ABORT, 'alvo do passo incompativel');
END;

CREATE TRIGGER confere_dependencia BEFORE INSERT ON Dependencia
BEGIN
    SELECT RAISE(ABORT, 'passos de revisoes diferentes')
    WHERE (SELECT revisao_id FROM Passo WHERE id = NEW.dependente_id)
       <> (SELECT revisao_id FROM Passo WHERE id = NEW.requisito_id);
    SELECT RAISE(ABORT, 'ciclo de dependencias') WHERE EXISTS (
        WITH RECURSIVE anteriores(id) AS (
            SELECT NEW.requisito_id
            UNION
            SELECT d.requisito_id FROM Dependencia d JOIN anteriores a ON d.dependente_id = a.id
        )
        SELECT 1 FROM anteriores WHERE id = NEW.dependente_id
    );
END;

CREATE TRIGGER confere_prova BEFORE INSERT ON PassoVerificacao
WHEN (SELECT revisao_id FROM Passo WHERE id = NEW.passo_id)
  <> (SELECT revisao_id FROM Verificacao WHERE id = NEW.verificacao_id)
BEGIN
    SELECT RAISE(ABORT, 'prova de outra revisao');
END;

CREATE TRIGGER confere_tentativa BEFORE INSERT ON Tentativa
WHEN (SELECT revisao_id FROM Execucao WHERE id = NEW.execucao_id)
  <> (SELECT revisao_id FROM Passo WHERE id = NEW.passo_id)
BEGIN
    SELECT RAISE(ABORT, 'tentativa de outra revisao');
END;

CREATE TRIGGER confere_evidencia BEFORE INSERT ON Evidencia
WHEN NOT EXISTS (
    SELECT 1 FROM Tentativa t JOIN PassoVerificacao pv ON pv.passo_id = t.passo_id
    WHERE t.id = NEW.tentativa_id AND pv.verificacao_id = NEW.verificacao_id)
BEGIN
    SELECT RAISE(ABORT, 'obrigacao alheia ao passo');
END;

CREATE TRIGGER confere_decisao BEFORE INSERT ON Decisao
WHEN NEW.revisao_id <> (SELECT revisao_id FROM Passo WHERE id = NEW.passo_id)
  OR NEW.revisao_id <> (SELECT revisao_id FROM Execucao WHERE id = NEW.execucao_id)
  OR NEW.consumida_em IS NOT NULL
BEGIN
    SELECT RAISE(ABORT, 'decisao fora do escopo ou pre-consumida');
END;

CREATE TRIGGER consumo_unico BEFORE UPDATE OF consumida_em ON Decisao
WHEN OLD.consumida_em IS NOT NULL
BEGIN
    SELECT RAISE(ABORT, 'decisao ja consumida');
END;

CREATE TRIGGER protege_copia BEFORE UPDATE ON Copia
WHEN OLD.protecao = 'descartada'
  OR (NEW.protecao = 'descartada' AND OLD.protecao <> 'elegivel')
BEGIN
    SELECT RAISE(ABORT, 'copia protegida ou ja descartada');
END;

CREATE TRIGGER conserva_copia BEFORE DELETE ON Copia
BEGIN
    SELECT RAISE(ABORT, 'preservar evento de descarte');
END;

CREATE VIEW alvo_tentativa AS
SELECT t.id AS tentativa_id, p.estacao_id
FROM Tentativa t JOIN Execucao e ON t.execucao_id = e.id
JOIN Revisao r ON r.id = e.revisao_id JOIN Plano p ON p.id = r.plano_id;

CREATE TRIGGER confere_origem BEFORE INSERT ON Instalacao
WHEN NEW.estacao_id <> (SELECT estacao_id FROM alvo_tentativa
                        WHERE tentativa_id = NEW.tentativa_origem_id)
BEGIN
    SELECT RAISE(ABORT, 'origem em outra estacao');
END;

CREATE TRIGGER confere_cobertura BEFORE INSERT ON CopiaInstalacao
WHEN NOT EXISTS (
    SELECT 1 FROM Copia c JOIN alvo_tentativa a ON a.tentativa_id = c.tentativa_criadora_id
    JOIN Instalacao i ON i.estacao_id = a.estacao_id
    WHERE c.id = NEW.copia_id AND i.id = NEW.instalacao_id AND c.protecao <> 'descartada')
BEGIN
    SELECT RAISE(ABORT, 'cobertura invalida');
END;

CREATE TRIGGER confere_restauracao BEFORE INSERT ON Restauracao
WHEN NOT EXISTS (
    SELECT 1 FROM Copia c JOIN alvo_tentativa a ON a.tentativa_id = c.tentativa_criadora_id
    JOIN alvo_tentativa b ON b.estacao_id = a.estacao_id
    WHERE c.id = NEW.copia_id AND b.tentativa_id = NEW.tentativa_id
      AND c.protecao <> 'descartada' AND c.tentativa_criadora_id <> NEW.tentativa_id)
BEGIN
    SELECT RAISE(ABORT, 'restauracao invalida');
END;

-- Intervalos de ocupação [inicio, fim). Ocorrências encerradas são históricas.
CREATE TRIGGER intervalo_instalacao BEFORE INSERT ON Instalacao
WHEN EXISTS (
    SELECT 1 FROM Instalacao i
    WHERE i.estacao_id = NEW.estacao_id AND i.caminho = NEW.caminho
      AND (i.fim IS NULL OR i.fim > NEW.inicio)
      AND (NEW.fim IS NULL OR NEW.fim > i.inicio))
BEGIN
    SELECT RAISE(ABORT, 'instalacao sobreposta');
END;

CREATE TRIGGER intervalo_servico BEFORE INSERT ON Servico
WHEN EXISTS (
    SELECT 1 FROM Servico s
    WHERE s.estacao_id = NEW.estacao_id AND s.nome = NEW.nome AND s.escopo = NEW.escopo
      AND (s.fim IS NULL OR s.fim > NEW.inicio)
      AND (NEW.fim IS NULL OR NEW.fim > s.inicio))
BEGIN
    SELECT RAISE(ABORT, 'servico sobreposto');
END;

CREATE TRIGGER encerra_instalacao BEFORE UPDATE OF fim ON Instalacao
WHEN OLD.fim IS NOT NULL AND NEW.fim IS NOT OLD.fim
BEGIN
    SELECT RAISE(ABORT, 'instalacao ja encerrada');
END;

CREATE TRIGGER encerra_servico BEFORE UPDATE OF fim ON Servico
WHEN OLD.fim IS NOT NULL AND NEW.fim IS NOT OLD.fim
BEGIN
    SELECT RAISE(ABORT, 'servico ja encerrado');
END;

CREATE TRIGGER retencao_copia BEFORE UPDATE OF protecao ON Copia
WHEN NEW.protecao <> 'ativa' AND EXISTS (
    SELECT 1 FROM Restauracao r JOIN Tentativa t ON t.id = r.tentativa_id
    WHERE r.copia_id = OLD.id AND (t.fim IS NULL OR t.resultado IS NULL))
BEGIN
    SELECT RAISE(ABORT, 'restauracao pendente');
END;

CREATE TRIGGER resultado_final BEFORE UPDATE ON Tentativa
WHEN OLD.resultado IS NOT NULL AND (NEW.resultado IS NOT OLD.resultado
  OR NEW.fim IS NOT OLD.fim OR NEW.motivo IS NOT OLD.motivo)
BEGIN
    SELECT RAISE(ABORT, 'resultado ja registrado');
END;
