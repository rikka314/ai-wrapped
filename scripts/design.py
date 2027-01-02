"""Get the public paper-flight layout before reading private content.

One fixed public GET, no redirects, cookies, profile, query, report or personal data.
Never execute code from a site. Layouts are pinned and the named ink/paper colours
can be tuned by the publisher within the contrast limits of this release.
"""
import hashlib
from http.client import HTTPException
import html
from pathlib import Path
import re
import sys
from urllib import request

HOME = 'https://rikka314.github.io/ai-wrapped/'
ASSETS = Path(__file__).resolve().parents[1] / 'assets'
FILES = ('book.html','cover.html','monthly.html','exchange.html','exchange.css','letter.html','postcard.html','book.css','covers.css')
COVERS = {'dawn': '晨光', 'dusk': '晚霞', 'night': '星夜'}
LIMIT = 768 * 1024
START = '<template id="ai-wrapped-paper-flight-v1">'
END = '</template>'


def cover_name(value):
    """The fragment selects a local style. It never changes the network destination."""
    if value in (HOME, HOME+'#start'):
        return 'dawn'
    name = value.removeprefix(HOME + '#cover-')
    if name not in COVERS:
        raise ValueError('Expected a listed cover or the official showcase cover URL')
    return name


def bundled():
    return {name:(ASSETS/name).read_text(encoding='utf-8') for name in FILES}


def revision(parts):
    return hashlib.sha256(b'\0'.join(parts[name].encode('utf8') for name in FILES)).hexdigest()[:16]


def package(parts):
    # <template> is inert. Escaped sources remain accessible to HTTP clients
    # and never add a second set of IDs or styles to the landing page.
    blocks = [f'<pre data-file="{name}">{html.escape(parts[name],quote=False)}</pre>' for name in FILES]
    return '\n'.join([START,*blocks,END])


COLORS=('paper','ink','red','strong','cobalt','light','sky','yellow','coral')
COLOR_PATTERN=re.compile(r'--('+'|'.join(COLORS)+r'):(#[a-f0-9]{6});')


def palette(style):
    pairs=COLOR_PATTERN.findall(style)
    if tuple(k for k,_ in pairs)!=COLORS:
        raise ValueError('Missing or unexpected colour variables')
    named=dict(pairs)
    # Keep essential reading contrasts even if the website changes its palette.
    def luminance(key):
        rgb=bytes.fromhex(named[key][1:])
        def linear(x):
            x/=255
            return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
        return sum(w*linear(x) for w,x in zip((.2126,.7152,.0722),rgb))
    for light,dark in [('paper','ink'),('paper','strong'),('light','cobalt'),('yellow','cobalt'),('coral','ink')]:
        if (luminance(light)+.05)/(luminance(dark)+.05)<4.5:
            raise ValueError('Template colour contrast too low')
    return named


def extract(page):
    if page.count(START) != 1:
        raise ValueError('Missing or ambiguous layout')
    body,sep,_ = page.split(START,1)[1].partition(END)
    if not sep:
        raise ValueError('Incomplete template')
    pairs = re.findall(r'<pre data-file="([a-z.]+)">(.*?)</pre>',body,re.S)
    if tuple(name for name,_ in pairs) != FILES:
        raise ValueError('Unexpected template structure')
    actual = {name:html.unescape(value) for name,value in pairs}
    expected=bundled()
    latest=palette(actual['book.css'])
    # Interpolate only validated hex colours. Every other byte, including all
    # markup, links, styles and placeholders, must belong to the local release.
    expected['book.css']=COLOR_PATTERN.sub(lambda m:'--'+m[1]+':'+latest[m[1]]+';',expected['book.css'])
    if actual != expected:
        raise ValueError('Templates differ from this Skill release')
    return actual


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def fetch():
    client = request.build_opener(NoRedirect())
    req = request.Request(HOME,headers={'Accept':'text/html','User-Agent':'AI-Wrapped-Template/1'})
    with client.open(req,timeout=7) as reply:
        if reply.status != 200 or reply.geturl() != HOME:
            raise ValueError('Unexpected template endpoint')
        page = reply.read(LIMIT+1)
    if len(page)>LIMIT:
        raise ValueError('Page too large')
    return page.decode('utf8')


def load(mode='auto'):
    if mode not in ('auto','offline','required'):
        raise ValueError('Unsupported layout mode')
    if mode != 'offline':
        try:
            parts = extract(fetch())
            print(f'Template: {HOME} • paper-flight {revision(parts)}',file=sys.stderr)
            return parts
        except (OSError, ValueError, EOFError, HTTPException) as e:
            if mode == 'required':
                raise ValueError('Could not verify the public template. Check the network and Skill release.') from e
            print('Public layout unavailable or different. Using the bundled template.',file=sys.stderr)
    parts = bundled()
    print(f'Template: offline • paper-flight {revision(parts)}',file=sys.stderr)
    return parts
