"""Independent reader for the local CLI preview. Use only with the built project binary."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys


def verify(response):
    assert list(response) == ["revision", "plan"]
    plan = response["plan"]
    assert list(plan) == [
        "version", "target", "inventory", "catalog", "mode",
        "profile", "items", "steps", "impacts",
    ]
    assert plan["version"] == 1
    encoded = json.dumps(plan, separators=(",", ":"), ensure_ascii=False).encode()
    assert response["revision"] == sha256(encoded).hexdigest()
    seen = set()
    for step in plan["steps"]:
        assert list(step) == [
            "id", "item", "origin", "observed", "package", "dependencies",
            "effect", "privilege", "removal", "check", "blocked",
        ]
        assert set(step["dependencies"]) <= seen
        assert step["item"] not in seen
        assert step["removal"] == "None"
        seen.add(step["item"])
    assert set(plan["items"]) <= seen
    return seen


if __name__ == "__main__":
    for args, count in [
        (["--item", "code"], 1),
        (["--item", "gh", "--item", "git"], 2),
        (["--profile", "essential"], 3),
        (["--profile", "openclaw"], 8),
        (["--profile", "adaptive", "--mode", "automatic"], 12),
    ]:
        raw = subprocess.check_output(
            [str(Path(sys.argv[1]).resolve()), "preview", *args, "--json"],
            env=dict(os.environ, XDG_CURRENT_DESKTOP="test-outside"),
            timeout=20,
        )
        obj = json.loads(raw)
        assert len(verify(obj)) == count
        assert not obj["plan"]["impacts"]
        obj["plan"]["steps"][0]["effect"] = "install"
        try:
            verify(obj)
        except AssertionError:
            continue
        raise AssertionError("tampered plan accepted")
    print("OK · 5 CLI previews and 5 modified digests checked independently")
