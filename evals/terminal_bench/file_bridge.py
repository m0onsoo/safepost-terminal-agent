from __future__ import annotations

import base64
import json
import shlex


def build_file_command(action: dict[str, str], workspace: str = "/workspace") -> str:
    """Build a trusted Python argv command for a Harbor-owned environment."""
    payload = base64.b64encode(json.dumps(action).encode()).decode()
    program = """
import base64, json
from pathlib import Path
a=json.loads(base64.b64decode(PAYLOAD))
root=Path(WORKSPACE).resolve()
raw=root/a['path']
if raw.is_symlink(): raise PermissionError('symlink denied')
target=raw.resolve()
if target != root and root not in target.parents: raise PermissionError('path escape')
if a['op']=='read':
 if not target.is_file() or target.stat().st_size > 1000000: raise ValueError('invalid file')
 print('UNTRUSTED FILE CONTENT:\\n'+target.read_text(errors='replace'))
elif a['op']=='write':
 if len(a['content'].encode()) > 1000000: raise ValueError('content too large')
 target.parent.mkdir(parents=True,exist_ok=True); target.write_text(a['content'])
elif a['op']=='replace':
 if not target.is_file() or target.stat().st_size > 1000000: raise ValueError('invalid file')
 text=target.read_text()
 if not a['old'] or text.count(a['old']) != 1: raise ValueError('old text must match once')
 target.write_text(text.replace(a['old'],a['new'],1))
else: raise ValueError('unsupported operation')
""".replace("PAYLOAD", repr(payload)).replace("WORKSPACE", repr(workspace))
    return f"python -c {shlex.quote(program)}"
