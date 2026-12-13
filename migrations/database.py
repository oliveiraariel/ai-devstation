"""Ferramentas da etapa física. Usar com escritores parados e cópias em diretório privado."""
import hashlib
from pathlib import Path
import sqlite3
from contextlib import closing

ROOT = Path(__file__).resolve().parent
SCRIPTS = (ROOT / '001_base.sql', ROOT / '002_consultas.sql', ROOT / '003_historico.sql')
APP = 0x41494453


def connect(path):
    db = sqlite3.connect(path, isolation_level=None, timeout=2)
    db.execute('PRAGMA foreign_keys=ON')
    db.execute('PRAGMA recursive_triggers=ON')
    db.execute('PRAGMA trusted_schema=OFF')
    if db.execute('PRAGMA foreign_keys').fetchone() != (1,):
        db.close()
        raise RuntimeError('foreign_keys indisponível')
    return db


def schema(db):
    return db.execute("""SELECT type,name,sql FROM sqlite_schema
                         WHERE name NOT LIKE 'sqlite_%' ORDER BY type,name""").fetchall()


def version(db):
    return db.execute('PRAGMA user_version').fetchone()[0]


def validate(db):
    current = version(db)
    if not 0 <= current <= len(SCRIPTS):
        raise ValueError('versão desconhecida')
    if db.execute('PRAGMA application_id').fetchone()[0] != (APP if current else 0):
        raise ValueError('identidade incompatível')
    with closing(connect(':memory:')) as reference:
        for script in SCRIPTS[:current]:
            reference.executescript(script.read_text(encoding='utf8'))
        if schema(db) != schema(reference):
            raise ValueError('esquema divergente')
    if db.execute('PRAGMA integrity_check').fetchall() != [('ok',)]:
        raise ValueError('integridade inválida')
    if db.execute('PRAGMA foreign_key_check').fetchone():
        raise ValueError('referência inválida')
    return current


def apply_sql(db, sql):
    # executescript faria COMMIT implícito. Preservar a transação já aberta.
    statement = ''
    for line in sql.splitlines(keepends=True):
        statement += line
        if sqlite3.complete_statement(statement):
            db.execute(statement)
            statement = ''
    if statement.strip():
        raise ValueError('migração incompleta')


def migrate(db, target=len(SCRIPTS)):
    if db.in_transaction or db.execute('PRAGMA foreign_keys').fetchone() != (1,):
        raise ValueError('usar conexão livre com integridade referencial ativa')
    db.execute('BEGIN IMMEDIATE')
    try:
        current = validate(db)
        if not current <= target <= len(SCRIPTS) or target < 1:
            raise ValueError('destino inválido ou regressivo')
        for index in range(current, target):
            apply_sql(db, SCRIPTS[index].read_text(encoding='utf8'))
            db.execute(f'PRAGMA application_id={APP}')
            db.execute(f'PRAGMA user_version={index + 1}')
        validate(db)
        db.commit()
    except BaseException:
        db.rollback()
        raise


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(65536), b''):
            digest.update(chunk)
    return digest.hexdigest()


def reserve(path):
    path = Path(path)
    if any(Path(str(path) + tail).exists() for tail in ('-wal', '-shm', '-journal')):
        raise FileExistsError('arquivos auxiliares presentes')
    path.touch(mode=0o600, exist_ok=False)
    return path


def backup(db, destination):
    if db.in_transaction or not validate(db):
        raise ValueError('origem não preparada')
    path = reserve(destination)
    try:
        with closing(connect(path)) as copy:
            db.backup(copy)
            validate(copy)
        return sha256(path)
    except BaseException:
        path.unlink(missing_ok=True)
        raise


def restore(source, expected, destination):
    # Copiar e verificar os mesmos bytes, sem tocar no banco em uso.
    path = reserve(destination)
    try:
        with Path(source).open('rb') as src, path.open('wb') as out:
            for chunk in iter(lambda: src.read(65536), b''):
                out.write(chunk)
        if sha256(path) != expected:
            raise ValueError('hash divergente')
        with closing(connect(path)) as db:
            if not validate(db):
                raise ValueError('cópia vazia')
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    return path
