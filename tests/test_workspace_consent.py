"""Ensure native integration and plan consent use the same tool selection."""
import ast
import json
from pathlib import Path
import re
import unittest


class Consent(unittest.TestCase):
    def test_activation_and_consent_match(self):
        source = Path("desktop/src-tauri/src/workspace.py").read_text()
        stack = next(ast.literal_eval(node.value) for node in ast.parse(source).body
                     if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "STACK")
        ui = Path("desktop/src/main.tsx").read_text()
        match = re.search(r"const requiresAccess = native && (\[[^\]]+\])\.every\(id=>chosen.includes\(id\)\)", ui)
        self.assertIsNotNone(match)
        self.assertEqual(set(json.loads(match[1])), stack)
