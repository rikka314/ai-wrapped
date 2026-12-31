"""Build a separate copy for a new HTTPS host. No login, upload or WeChat API."""
import argparse
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
HOME = 'https://rikka314.github.io/ai-wrapped/'
GUIDE = 'https://raw.githubusercontent.com/rikka314/ai-wrapped/main/docs/prompt.txt'


def address(value):
    # This value also appears inside JS literals, markup and QR codes.
    label = r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?'
    if len(value) > 200 or not re.fullmatch(
        rf'https://(?:{label}\.)+[A-Za-z]{{2,63}}(?:/[A-Za-z0-9_-]+)*/?', value
    ):
        raise argparse.ArgumentTypeError('请使用简短的 HTTPS 站点地址，不含参数或片段。')
    return value.rstrip('/') + '/'


def build(home, dest):
    dest = dest.resolve()
    if dest.exists() or ROOT in [dest, *dest.parents]:
        raise SystemExit('请指定仓库外尚不存在的目录。')
    # Use an explicit asset list. Never carry over local keys, reports or verification files.
    files = [
        'SKILL.md', 'README.md', 'agents/openai.yaml', 'docs/.nojekyll',
        'docs/media/mark.svg', 'docs/site.js', 'docs/style.css',
        'docs/studio/index.html', 'docs/studio/app.js', 'docs/studio/style.css',
        'miniprogram/.gitignore', 'miniprogram/README.md', 'miniprogram/verify.cjs',
        'miniprogram/project.config.json', 'miniprogram/src/app.js', 'miniprogram/src/app.json',
        'miniprogram/src/site.js', 'miniprogram/src/cover.png', 'miniprogram/src/sitemap.json',
        'miniprogram/src/pages/index/index.js', 'miniprogram/src/pages/index/index.wxml',
    ]
    for pattern in ('assets/book.*', 'references/*.md', 'scripts/*.py', 'scripts/*.mjs',
                    'web/*.html', 'web/*.py', 'web/*.js', 'web/*.cjs', 'web/guide.txt'):
        files.extend(str(p.relative_to(ROOT)) for p in ROOT.glob(pattern))
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest.parent) as temp:
        out = Path(temp) / 'ai-wrapped'
        for name in files:
            src, target = ROOT / name, out / name
            target.parent.mkdir(parents=True, exist_ok=True)
            if src.suffix == '.png':
                shutil.copyfile(src, target)
            else:
                text = src.read_text(encoding='utf8')
                text = text.replace(HOME, home).replace(GUIDE, home + 'prompt.txt')
                target.write_text(text, encoding='utf8')
        (out / 'docs/media').mkdir(exist_ok=True)
        for task in ('web/qr.py', 'web/site.py', 'web/demo.py'):
            subprocess.run([sys.executable, '-B', task], cwd=out, check=True)
        subprocess.run(['node', 'web/artwork.cjs'], cwd=out, check=True)
        subprocess.run(['node', 'miniprogram/verify.cjs'], cwd=out, check=True)
        for name in ('docs/index.html', 'docs/share.js', 'docs/prompt.txt',
                     'docs/demo/index.html', 'miniprogram/src/site.js'):
            if home not in (out / name).read_text(encoding='utf8'):
                raise ValueError(f'{name} 缺少年报首页地址')
        out.rename(dest)
    print(f'请只将 {dest / "docs"} 内的文件部署至 {home}')
    print(f'分享卡位于 {dest / "docs/media/share.png"}，小程序工程可选。')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('home', type=address)
    parser.add_argument('dest', type=Path)
    args = parser.parse_args()
    build(args.home, args.dest)
