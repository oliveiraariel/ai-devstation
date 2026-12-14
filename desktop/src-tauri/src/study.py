"""Create and validate a private, disposable beginner project."""
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import tempfile
import venv


def create(home):
    root = Path(tempfile.mkdtemp(prefix="DevStation-Estudos-", dir=home))
    try:
        venv.EnvBuilder(with_pip=False).create(root / ".venv")
        (root / ".vscode").mkdir()
        (root / ".vscode/settings.json").write_text(
            '{"python.defaultInterpreterPath":"${workspaceFolder}/.venv/bin/python"}\n')
        (root / ".gitignore").write_text(".venv/\n__pycache__/\n*.db\n")
        (root / "algoritmo.py").write_text("""# Experimente mudar as notas. Quantos alunos foram aprovados?
notas = [8, 5, 9]
for nota in notas:
    if nota >= 6:
        print(nota, "Aprovado")
    else:
        print(nota, "Revisar")
print("Média", sum(notas) / len(notas))
""")
        (root / "consulta.sql").write_text("""-- Experimente filtrar com WHERE a.nota >= 6 antes do ORDER BY.
SELECT a.nome, t.curso, a.nota
FROM alunos a JOIN turmas t ON t.id = a.turma
ORDER BY a.nota DESC;
""")
        (root / "consultar.py").write_text("""from pathlib import Path
import sqlite3
pasta = Path(__file__).parent
with sqlite3.connect((pasta / 'aulas.db').resolve().as_uri() + '?mode=ro', uri=True) as banco:
    for linha in banco.execute((pasta / 'consulta.sql').read_text()):
        print(*linha)
""")
        db = sqlite3.connect(root / "aulas.db")
        try:
            db.executescript("""CREATE TABLE turmas(id INTEGER PRIMARY KEY, curso TEXT);
              CREATE TABLE alunos(id INTEGER PRIMARY KEY, nome TEXT, nota REAL, turma INTEGER REFERENCES turmas(id));
              INSERT INTO turmas VALUES(1,'Algoritmos'),(2,'SQL');
              INSERT INTO alunos VALUES(1,'Ana',8,1),(2,'Bia',5,2),(3,'Caio',9,2);""")
            db.commit()
        finally:
            db.close()
        (root / "LEIA-ME.txt").write_text("""Primeiros exercícios
Abra esta pasta no VS Code. O Python e o SQLite integrado bastam para estes exemplos.
1. Leia algoritmo.py e tente prever a média e o número de aprovados.
2. No terminal integrado execute .venv/bin/python algoritmo.py
3. Abra consulta.sql e observe a ligação entre alunos e turmas.
4. Execute .venv/bin/python consultar.py
5. Inclua o filtro indicado no comentário, salve e execute novamente.
Os dados são fictícios. A consulta abre aulas.db somente para leitura.
O ambiente .venv é local e foi criado sem pip. Nenhum pacote foi baixado.
""")
        for script, proof in [("algoritmo.py", "Média"), ("consultar.py", "Caio SQL")]:
            output = subprocess.check_output([root / ".venv/bin/python", "-I", root / script],
                                             timeout=10, encoding="utf-8")
            if proof not in output:
                raise RuntimeError("validation")
        return root.name
    except Exception:
        shutil.rmtree(root, ignore_errors=True)
        raise


if __name__ == "__main__":
    if os.geteuid() == 0:
        raise SystemExit(1)
    os.umask(0o077)
    print(create(Path.home()))
