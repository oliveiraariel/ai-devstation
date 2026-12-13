"""Verificação documental. Não abre barramento, rede, banco ou processo externo."""
import json
from pathlib import Path

from jsonschema import Draft202012Validator

schema = json.loads(Path(__file__).with_name("messages.schema.json").read_text(encoding="utf8"))
Draft202012Validator.check_schema(schema)
validator = Draft202012Validator(schema)


def message(kind, **payload):
    return dict(version=1, kind=kind, request="req-1", payload=payload)


preview = dict(inventory="i1", mode="guided", items=["editor"])
state = dict(execution="e1", revision="r1", stream="s1", sequence=1,
             state="em_curso", checks={"editor": "passed", "login": "pending"})
operation = dict(execution="e1", revision="r1", step="p1", attempt="a1",
                 operation="apt.install", item="editor", digest="a" * 64)
valid = [
    message("preview", **preview),
    message("preview", inventory="i1", mode="automatic", profile="essential"),
    message("apply", revision="r1", decision="d1"),
    message("cancel", execution="e1"),
    message("refresh", execution="e1"),
    message("status", **state),
    message("status", **dict(state, checks={}, state="encerrada")),
    message("status", **state, step="p1", attempt="a1", task="t1"),
    message("system", **operation),
    message("error", code="DENIED"),
]
invalid = [
    dict(valid[0], version=2),
    dict(valid[0], kind="unknown"),
    dict(valid[0], request="id\n"),
    dict(valid[0], token="synthetic"),
    message("preview", **dict(preview, items=[])),
    message("preview", **dict(preview, items=["a", "a"])),
    message("preview", **preview, profile="essential"),
    message("apply", revision="r1"),
    message("apply", revision="r1", decision="d1", elevated=True),
    message("cancel"),
    message("status", **dict(state, state="success")),
    message("status", **dict(state, sequence=0)),
    message("status", **dict(state, checks={"a": "unknown"})),
    message("status", **state, task="t1"),
    message("system", **dict(operation, operation="shell")),
    message("system", **dict(operation, digest="invalid")),
    message("system", **operation, args=["extra"]),
    message("system", **dict(operation, item="/tmp/item")),
    message("error", code="BUSY", details="synthetic"),
]
for example in valid:
    validator.validate(example)
for index, example in enumerate(invalid):
    if validator.is_valid(example):
        raise ValueError(f"Invalid example accepted at index {index}")

states = [item["properties"]["payload"]["properties"]["state"]["enum"]
          for item in schema["oneOf"] if item["properties"]["kind"].get("const") == "status"][0]
sql = (Path(__file__).resolve().parents[3] / "migrations/001_base.sql").read_text(encoding="utf8")
execution = sql.split("CREATE TABLE Execucao (")[1].split(") STRICT;")[0]
if "estado IN " + str(tuple(states)) not in execution:
    raise ValueError("Execution states diverge from SQLite schema")
print(f"OK: {len(valid)} valid, {len(invalid)} invalid, {len(states)} SQLite states")
