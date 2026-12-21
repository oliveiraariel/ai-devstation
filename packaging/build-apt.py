"""Build the privileged helper with only the shared status parser and static catalog."""
import ast
import json
from pathlib import Path
import runpy
import sys

root = Path(sys.argv[1])
source = Path('desktop/src-tauri/src/install.py')
module = runpy.run_path(str(source))
catalog = {item:module['system_names'](item) for item in module['ROUTES']}
(root/'apt-catalog.json').write_text(json.dumps(catalog,sort_keys=True))
text = source.read_text()
shared = [ast.get_source_segment(text,n) for n in ast.parse(text).body
          if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in ('Stop','apt_reason','stream_operation')]
assert len(shared)==3
dest = root/'apt-session'
dest.write_text(Path('packaging/apt-session.py').read_text()+
                '\nAPT_OPTIONS = '+repr(module['APT_OPTIONS'])+'\n'+'\n\n'.join(shared)+'''
if __name__ == '__main__':
    try:
        session()
    except Stop as error:
        send(error=str(error))
    except Exception:
        send(error='apt_apply')
''')
dest.chmod(0o755)
