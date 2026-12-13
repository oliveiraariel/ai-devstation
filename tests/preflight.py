"""Diagnóstico local da matriz DEC-01. Não emite resultados de homologação."""
import hashlib
import json
import os
import platform
import sys
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGETS = {
    "mint-22.3": ("linuxmint", "22.3", "cinnamon"),
    "ubuntu-24.04": ("ubuntu", "24.04", "gnome"),
}


def target(os_id, version, arch, desktop):
    names = {x.lower().removeprefix("x-") for x in desktop.split(":")}
    if arch == "x86_64":
        for key, (system, release, session) in TARGETS.items():
            if (system, release) == (os_id, version) and session in names:
                return key
    return None


def matrix(trace):
    ids = [x["criterion"] for x in trace]
    if sorted(ids) != [f"CA-{i:03d}" for i in range(1, 50)]:
        raise ValueError("Matriz incompleta ou duplicada")
    return {
        "criteria": {x["criterion"]: x["scenario"] for x in trace},
        "required_runs": [".".join(k) for k in product(TARGETS, ("A", "B"), ("manual", "automatic"))],
        "variations": ["O1", "M"],
    }


def fingerprint(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def measure(samples, limit):
    """Usar apenas com uma série real em milissegundos. Timeout é falha."""
    if len(samples) != 20 or any(type(x) is not int or x < 0 for x in samples):
        raise ValueError("Série incompleta ou sem resposta")
    p95 = sorted(samples)[18]
    return {"p95_ms": p95, "within_limit": p95 <= limit}


def main():
    release = platform.freedesktop_os_release()
    host = (release.get("ID"), release.get("VERSION_ID"), platform.machine(),
            os.getenv("XDG_CURRENT_DESKTOP", ""))
    result = matrix(json.loads((ROOT / "docs/engineering/trace.json").read_text()))
    result.update(kind="preflight", target=target(*host), arch=host[2],
                  os=host[0], release=host[1], hashes={})
    if len(sys.argv) != 3:
        sys.exit("Uso: python3 tests/preflight.py CAMINHO_CLI CAMINHO_DESKTOP")
    for key, filename in zip(("cli", "desktop"), sys.argv[1:]):
        path = Path(filename)
        if path.is_file() and os.access(path, os.X_OK):
            result["hashes"][key] = fingerprint(path)
    print(json.dumps(result, indent=2))
    return 0 if result["target"] and len(result["hashes"]) == 2 else 2


if __name__ == "__main__":
    sys.exit(main())
