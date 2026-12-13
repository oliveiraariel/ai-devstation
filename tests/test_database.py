"""Ensaios em arquivos temporários. Executar da raiz com unittest discover."""
from contextlib import closing
from pathlib import Path
import re
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from migrations import database as m


def seed(db):
    db.executescript("""
    BEGIN;
    INSERT INTO Estacao VALUES (1,'host','Estação','local'), (2,'outro','Outra','local');
    INSERT INTO Inventario VALUES (1,1,10,'Mint','22.3','x86_64','Cinnamon','total',1);
    INSERT INTO Ferramenta VALUES (1,'node','Node','runtime','base');
    INSERT INTO Oferta VALUES (1,1,'24','Linux','teste','r1','ok','local');
    INSERT INTO Instalacao VALUES (1,1,1,NULL,'local','/A','gerenciada',1,NULL,1);
    INSERT INTO Observacao VALUES (1,1,1,1,'presente','24','/A',10,'confirmada',1);
    INSERT INTO Servico VALUES (1,1,'gateway','usuario',1,NULL,1),(2,1,'painel','usuario',1,NULL,1);
    INSERT INTO Vinculo VALUES (1,1,1,1,'runtime','/A','resolvido',1),(2,1,2,1,'runtime','/A','resolvido',1);
    INSERT INTO Perfil VALUES (1,'ia','v1','IA','publicado');
    INSERT INTO PerfilFerramenta VALUES (1,1);
    INSERT INTO Plano VALUES (1,1,1,'preparar','guiado',10);
    INSERT INTO Revisao VALUES (1,1,1,11,'confirmada',NULL,1);
    INSERT INTO Passo VALUES
        (1,1,1,1,'verificar','node','validar','local','base','direta','a'),
        (2,1,NULL,NULL,'ajustar','caminho','corrigir','local','base','direta','b'),
        (3,1,NULL,NULL,'restaurar','caminho','repor','local','base','direta','c');
    INSERT INTO Dependencia VALUES (2,1),(3,2);
    INSERT INTO Verificacao VALUES (1,1,'node','saude','base',1,'saude');
    INSERT INTO PassoVerificacao VALUES (1,1);
    INSERT INTO Decisao VALUES (1,1,NULL,NULL,12,'operador','plano','r1','concedida',NULL,NULL,'d1');
    INSERT INTO Execucao VALUES (1,1,13,'guiado','em_curso',NULL,NULL,'e1');
    INSERT INTO Tentativa VALUES (1,1,1,14,15,'ok',NULL,1),(2,1,2,16,17,'ok',NULL,1),(3,1,3,18,NULL,NULL,NULL,1);
    INSERT INTO Evidencia VALUES (1,1,1,15,'aprovado','node','24','local',NULL,1);
    INSERT INTO Copia VALUES (1,2,16,'ajuste',10,'ok','ativa','teste',NULL,'c1');
    INSERT INTO CopiaInstalacao VALUES (1,1);
    INSERT INTO Restauracao VALUES (3,1);
    INSERT INTO Relatorio VALUES (1,1,18,'parcial',10,1);
    COMMIT;
    """)


def rows(db):
    names = db.execute("SELECT name FROM sqlite_schema WHERE type='table' ORDER BY name")
    return {name: db.execute(f'SELECT * FROM "{name}" ORDER BY rowid').fetchall()
            for name, in names}


class Physical(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / 'local.db'
        self.db = m.connect(self.path)
        self.addCleanup(self.db.close)
        m.migrate(self.db, 1)
        seed(self.db)
        self.sql = self.db.execute

    def reject(self, statement):
        with self.assertRaises(sqlite3.IntegrityError):
            self.sql(statement)

    def test_logical_dictionary(self):
        m.migrate(self.db, 2)
        doc = (m.ROOT.parent / 'docs/engineering/07.md').read_text(encoding='utf8')
        names = set()
        count = 0
        for line in doc.splitlines():
            if not re.match(r'^\| \w+ \| (?:id|\w+_id),? ', line):
                continue
            name, pk, fk, attrs, uk, _ = map(str.strip, line.strip('|').split('|'))
            names.add(name)
            fields = [x for x in attrs.split(', ') if x != '—']
            expected = {}
            for item in fk.split(', '):
                if item != '—':
                    key, ref = item.split(' → ')
                    expected[key.rstrip('?')] = ref
                    fields.append(key)
            count += len(expected)
            info = self.sql(f'PRAGMA table_info({name})').fetchall()
            self.assertEqual([c[1] for c in info if c[5]], pk.split(', '))
            self.assertEqual({c[1] for c in info}, set(pk.split(', ')) | {f.rstrip('?') for f in fields})
            self.assertEqual({c[1] for c in info if not c[3] and not c[5]},
                             {f[:-1] for f in fields if f.endswith('?')})
            self.assertEqual({c[3]: c[2] for c in self.sql(f'PRAGMA foreign_key_list({name})')}, expected)
            if uk != '—':
                keys = [[x[2] for x in self.sql(f'PRAGMA index_info({i[1]})')]
                        for i in self.sql(f'PRAGMA index_list({name})') if i[2] and not i[4]]
                self.assertIn(uk.split(', '), keys)
        self.assertEqual((len(names), count), (24, 40))
        self.assertEqual(names, set(rows(self.db)))

    def test_clean_and_upgrade(self):
        before = rows(self.db)
        self.assertTrue(all(before.values()))
        m.migrate(self.db)
        m.migrate(self.db)
        self.assertEqual(dict(before, ExecutionLog=[], ExecutionEvent=[]), rows(self.db))
        with closing(m.connect(self.root / 'clean')) as clean:
            m.migrate(clean)
            self.assertEqual(m.schema(clean), m.schema(self.db))
            self.assertEqual(m.validate(clean), 3)
        with self.assertRaises(ValueError):
            m.migrate(self.db, 1)

    def test_failed_migration_is_atomic(self):
        before = rows(self.db)
        bad = self.root / 'bad.sql'
        bad.write_text("DELETE FROM Relatorio;\nCREATE TABLE erro(;\n")
        with patch.object(m, 'SCRIPTS', (m.SCRIPTS[0], bad)):
            with self.assertRaises(sqlite3.OperationalError):
                m.migrate(self.db, 2)
        self.assertEqual(m.validate(self.db), 1)
        self.assertEqual(before, rows(self.db))

    def test_foreign_database_and_drift(self):
        with closing(m.connect(':memory:')) as other:
            other.execute('CREATE TABLE unrelated(x)')
            with self.assertRaises(ValueError):
                m.migrate(other)
        self.sql('DROP TRIGGER protege_copia')
        with self.assertRaises(ValueError):
            m.migrate(self.db)

    def test_backup_restore(self):
        before = rows(self.db)
        source = self.root / 'copy'
        digest = m.backup(self.db, source)
        m.migrate(self.db)
        self.sql('DELETE FROM Relatorio')
        with self.assertRaises(FileExistsError):
            m.restore(source, digest, self.path)
        with closing(m.connect(m.restore(source, digest, self.root / 'recovered'))) as recovered:
            self.assertEqual(m.validate(recovered), 1)
            self.assertEqual(rows(recovered), before)
            m.migrate(recovered)
            self.assertEqual(rows(recovered), dict(before, ExecutionLog=[], ExecutionEvent=[]))
        source.write_bytes(source.read_bytes()[:256])
        with self.assertRaises(ValueError):
            m.restore(source, digest, self.root / 'damaged')
        self.assertFalse((self.root / 'damaged').exists())

    def test_dependencies(self):
        self.reject('INSERT INTO Dependencia VALUES (1,3)')
        self.reject('INSERT INTO Dependencia VALUES (1,1)')
        self.reject('INSERT INTO Dependencia VALUES (2,1)')
        self.reject('INSERT INTO Dependencia VALUES (2,99)')
        self.reject('UPDATE Dependencia SET requisito_id=3 WHERE dependente_id=2')

    def test_station_and_history(self):
        self.reject("INSERT INTO Instalacao VALUES (2,1,1,NULL,'local','/A','externa',2,NULL,2)")
        self.sql("INSERT INTO Instalacao VALUES (2,2,1,NULL,'local','/A','externa',2,NULL,1)")
        self.reject("INSERT INTO Vinculo VALUES (3,1,1,2,'runtime','/A','resolvido',2)")
        self.reject('DELETE FROM Instalacao WHERE id=1')
        self.reject("UPDATE Evidencia SET resultado='falhou'")
        self.reject("INSERT INTO Evidencia VALUES (2,2,1,16,'aprovado','x',NULL,'x',NULL,1)")
        self.sql("INSERT INTO Observacao VALUES (2,1,1,NULL,'desconhecido',NULL,NULL,11,'incerta',2)")

    def test_consent(self):
        self.sql("INSERT INTO Decisao VALUES (2,1,1,1,12,'titular','cota','teste','concedida',20,NULL,'d2')")
        self.reject('UPDATE Decisao SET consumida_em=20 WHERE id=2')
        self.sql('UPDATE Decisao SET consumida_em=14 WHERE id=2')
        self.reject('UPDATE Decisao SET consumida_em=NULL WHERE id=2')
        self.reject("INSERT INTO Decisao VALUES (3,1,1,1,12,'operador','cota','teste','concedida',20,NULL,'d3')")

    def test_retention(self):
        self.reject('DELETE FROM Copia')
        self.reject("UPDATE Copia SET protecao='descartada', localizador=NULL, descarte_em=20")
        self.sql('DELETE FROM Relatorio')
        self.assertEqual(self.sql('SELECT protecao FROM Copia').fetchone(), ('ativa',))
        self.assertEqual(self.sql('SELECT count(*) FROM Tentativa').fetchone(), (3,))

    def test_writer_conflict(self):
        with closing(m.connect(self.path)) as second:
            second.execute('PRAGMA busy_timeout=0')
            self.sql('BEGIN IMMEDIATE')
            with self.assertRaises(sqlite3.OperationalError) as error:
                second.execute('BEGIN IMMEDIATE')
            self.assertEqual(error.exception.sqlite_errorcode, sqlite3.SQLITE_BUSY)
            self.db.rollback()
            m.migrate(second)

    def test_query_plan(self):
        m.migrate(self.db)
        self.sql("""WITH RECURSIVE n(i) AS (VALUES(2) UNION ALL SELECT i+1 FROM n WHERE i<10000)
                    INSERT INTO Evidencia SELECT i,1,1,i+15,'aprovado','node','24','local',NULL,i FROM n""")
        query = 'SELECT id FROM Evidencia WHERE verificacao_id=1 ORDER BY instante DESC,id DESC LIMIT 1'
        self.assertEqual(self.sql(query).fetchone(), (10000,))
        self.assertIn('ix_evidencia_recente', str(self.sql('EXPLAIN QUERY PLAN '+query).fetchall()))
        self.assertEqual(m.validate(self.db), 3)

    def test_time_windows(self):
        self.sql('UPDATE Instalacao SET fim=30 WHERE id=1')
        self.reject("INSERT INTO Instalacao VALUES (2,1,1,NULL,'local','/A','externa',25,35,2)")
        self.sql("INSERT INTO Instalacao VALUES (2,1,1,NULL,'local','/A','externa',30,NULL,2)")
        self.reject('UPDATE Instalacao SET fim=NULL WHERE id=1')
        self.reject("UPDATE Tentativa SET resultado='outro' WHERE id=1")

    def test_completed_recovery(self):
        self.reject("UPDATE Copia SET protecao='elegivel'")
        self.sql("UPDATE Tentativa SET fim=19, resultado='ok' WHERE id=3")
        self.sql("UPDATE Copia SET protecao='elegivel'")
        self.sql("UPDATE Copia SET protecao='descartada', localizador=NULL, descarte_em=20")
        self.reject('INSERT INTO Restauracao VALUES (1,1)')
        self.reject("UPDATE Copia SET protecao='ativa', localizador='x', descarte_em=NULL")

    def test_unknown_version_and_disabled_fk(self):
        self.sql('PRAGMA foreign_keys=OFF')
        with self.assertRaises(ValueError):
            m.migrate(self.db)
        self.sql('PRAGMA foreign_keys=ON')
        self.sql('PRAGMA user_version=99')
        with self.assertRaises(ValueError):
            m.migrate(self.db)

    def test_killed_writer(self):
        import subprocess
        import sys
        # Saída abrupta antes do COMMIT força recuperação pelo diário do SQLite.
        before = rows(self.db)
        result = subprocess.run([sys.executable, '-c', """
import sqlite3, os, sys
db = sqlite3.connect(sys.argv[1])
db.execute('BEGIN IMMEDIATE')
db.execute('DELETE FROM Relatorio')
db.execute('PRAGMA user_version=2')
os._exit(17)
""", str(self.path)], check=False)
        self.assertEqual(result.returncode, 17)
        with closing(m.connect(self.path)) as reopened:
            self.assertEqual(m.validate(reopened), 1)
            self.assertEqual(rows(reopened), before)
