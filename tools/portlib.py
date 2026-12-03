"""Helpers shared by check.py, port-update.py and pr-body.py."""
import json
import os
import re
import tomllib
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIGIN_RE = re.compile(r'^[a-z0-9-]+/[A-Za-z0-9][A-Za-z0-9._+-]*$')
VERSION_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._+-]*$')
# PEP 440 pre-releases and dev releases (post-releases are fine).
PYPI_PRE = re.compile(r'(?i)(\d(a|b|c|rc|alpha|beta|pre|preview)\d*|dev\d*)')
SOURCES = ('pypi',)


def load_config():
    """updates.toml: {origin: {source, name, ...}}."""
    with open(os.path.join(ROOT, 'updates.toml'), 'rb') as f:
        cfg = tomllib.load(f)
    for origin, c in cfg.items():
        if not ORIGIN_RE.match(origin):
            raise SystemExit(f'updates.toml: bad origin {origin!r}')
        if c.get('source') not in SOURCES:
            raise SystemExit(f'updates.toml: {origin}: source must be one of {SOURCES}')
        if not c.get('name'):
            raise SystemExit(f'updates.toml: {origin}: no name')
    return cfg


def write(path, text):
    """Write with LF line endings on every system (ports files are LF)."""
    with open(path, 'w', newline='') as f:
        f.write(text)


def read(path):
    with open(path, newline='') as f:
        return f.read()


def http_json(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'pattems-ports-check',
                                               'Accept': 'application/json'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def var(makefile, name):
    m = re.search(rf'^{name}=[ \t]*(\S+)[ \t]*$', makefile, re.M)
    return m.group(1) if m else None


def set_var(makefile, name, value):
    return re.sub(rf'^({name}=[ \t]*)\S+', lambda m: m.group(1) + value, makefile,
                  count=1, flags=re.M)


def version_var(makefile):
    """DISTVERSION or PORTVERSION: whichever the Makefile sets."""
    for name in ('DISTVERSION', 'PORTVERSION'):
        v = var(makefile, name)
        if v is not None:
            if '$' in v:
                raise ValueError(f'{name} is not a literal: {v}')
            return name, v
    raise ValueError('no DISTVERSION or PORTVERSION')


def port_info(makefile):
    """(version, revision, epoch) of a port Makefile."""
    _, v = version_var(makefile)
    return v, int(var(makefile, 'PORTREVISION') or 0), int(var(makefile, 'PORTEPOCH') or 0)


def pkg_version(info):
    v, rev, epoch = info
    return v + (f'_{rev}' if rev else '') + (f',{epoch}' if epoch else '')


def vkey(version):
    """Sort key: numbers compare as numbers, letters sort before the end
    of a version (1.0a1 < 1.0 < 1.0.1)."""
    key = []
    for tok in re.findall(r'\d+|[A-Za-z]+', version):
        key.append((2, int(tok)) if tok.isdigit() else (0, tok.lower()))
    key.append((1,))
    return key


def info_key(info):
    v, rev, epoch = info
    return (epoch, vkey(v), rev)


def pypi(name, version=None):
    path = f'{name}/{version}' if version else name
    return http_json(f'https://pypi.org/pypi/{path}/json')


def latest(c):
    """Newest upstream version for one updates.toml entry."""
    ignore = re.compile(c['ignore']) if c.get('ignore') else None
    if c['source'] == 'pypi':
        releases = pypi(c['name'])['releases']
        cands = [v for v, files in releases.items()
                 if files and not all(f.get('yanked') for f in files)
                 and not PYPI_PRE.search(v) and not (ignore and ignore.search(v))]
    else:
        raise ValueError(c['source'])
    if not cands:
        raise ValueError('no releases')
    return max(cands, key=vkey)


def changes_url(c, version):
    if c.get('changes'):
        return c['changes'].format(version=version)
    if c['source'] == 'pypi':
        try:
            urls = pypi(c['name'], version)['info'].get('project_urls') or {}
        except urllib.error.URLError:
            urls = {}
        for k, u in urls.items():
            if re.search(r'(?i)change|release|history|news', k):
                return u
        return f'https://pypi.org/project/{c["name"]}/{version}/'
    return None


def emit(values):
    """key=value lines on stdout, and in $GITHUB_OUTPUT when set."""
    lines = ''.join(f'{k}={v}\n' for k, v in values.items())
    print(lines, end='')
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a') as f:
            f.write(lines)
