import hashlib
from pathlib import Path
root = Path(__file__).parent
files = [root / 'RUBRIC.md', *sorted((root / 'fixtures').glob('*/*'))]
lines = [f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(root).as_posix()}' for p in files]
manifest = root / 'MANIFEST.sha256'
with manifest.open('x', encoding='utf-8', newline='\n') as out:
    out.write('\n'.join(lines) + '\n')
