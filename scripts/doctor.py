"""Read-only environment check. Never opens a profile, report, export or network URL."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ROOT = Path(__file__).resolve().parent.parent
BUNDLE = (
    'SKILL.md', 'agents/openai.yaml', 'references/chatgpt.md', 'references/workflow.md',
    'references/story.md', 'references/inspiration.md', 'assets/mark.svg', 'assets/share.js',
    'assets/book.html', 'assets/book.css', 'assets/book.js',
    'assets/cover.html', 'assets/covers.css', 'assets/monthly.html', 'assets/exchange.html', 'assets/exchange.css',
    'assets/letter.html', 'assets/postcard.html',
    *(f'scripts/{name}.py' for name in (
        'run', 'doctor', 'design', 'draft', 'dialogue', 'analyze', 'art', 'build', 'chatgpt_import', 'codex_collect', 'devices',
        'excerpts', 'play', 'receive', 'static_card', 'story_seed')),
    *(f'scripts/{name}.mjs' for name in ('browser', 'interaction', 'postcard', 'print')),
)


def inspect(tz, html_only=False):
    missing = [name for name in BUNDLE if not (ROOT / name).is_file()]
    fixes = []
    if missing:
        fixes.append('Unpack the complete ai-wrapped folder, including assets and references.')
    if sys.version_info < (3, 10):
        fixes.append('Run with Python 3.10 or newer.')
    try:
        ZoneInfo(tz)
    except (ZoneInfoNotFoundError, ValueError):
        fixes.append('Check the IANA zone name or install tzdata in the working environment.')
    if not missing:
        try:
            from static_card import _qr
            _qr()
        except (OSError, ValueError):
            fixes.append('Restore assets/share.js from the same Skill release.')
    result = dict(python=sys.version.split()[0], timezone=tz, missing=missing,
                  html_ready=not fixes, archive_zstd=False, renderer='skipped', fixes=fixes)
    try:
        from compression import zstd
        result['archive_zstd'] = bool(zstd)
    except ImportError:
        pass
    if not html_only and not missing:
        node = shutil.which('node')
        if not node:
            result['renderer'] = 'node_unavailable'
            fixes.append('Provide Node.js or use --html-only for offline HTML and metrics.')
        else:
            try:
                probe = subprocess.run([node, str(ROOT / 'scripts/browser.mjs'), '--check'],
                                       capture_output=True, timeout=30, check=True)
                if probe.stdout.strip() != b'OK':
                    raise ValueError('Unexpected render check')
                result['renderer'] = 'ready'
            except (subprocess.SubprocessError, OSError, ValueError):
                result['renderer'] = 'unavailable'
                fixes.append('Check Playwright and Chrome/Chromium, or set absolute PW_MODULE_PATH and CHROME_PATH. HTML-only is available if html_ready is true.')
    return result


def check(args):
    status = inspect(args.tz, args.html_only)
    print(json.dumps(status, ensure_ascii=False, indent=2))
    if status['fixes']:
        raise SystemExit(1)
