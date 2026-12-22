"""Write an honest checkpoint from existing history, never invent a SHA."""
import subprocess
from pathlib import Path

history = subprocess.run(['git', 'log', '--reverse', '--date=iso-strict', '--format=%h|%aI|%s|%b'], capture_output=True, text=True, check=False)
rows = ['# Commit log', '', 'Generated from real local history at the previous checkpoint. Run `git log --oneline` for the current tip.', '', 'No commits have been pushed.', '']
for number, line in enumerate(filter(None, history.stdout.splitlines()), 1):
    if '|' in line:
        rows.append(f'{number:03d}. {line}')
Path('COMMIT_LOG.md').write_text('\n'.join(rows)+'\n')
