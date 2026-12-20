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
# source -> the key naming the project there
SOURCES = {'pypi': 'name', 'github': 'repo'}
USER_RE = re.compile(r'^[a-z_][a-z0-9_-]*$')


def load_config():
    """updates.toml: {origin: {source, name|repo, ...}}."""
    with open(os.path.join(ROOT, 'updates.toml'), 'rb') as f:
        cfg = tomllib.load(f)
    for origin, c in cfg.items():
        if not ORIGIN_RE.match(origin):
            raise SystemExit(f'updates.toml: bad origin {origin!r}')
        if c.get('source') not in SOURCES:
            raise SystemExit(f'updates.toml: {origin}: source must be one of {list(SOURCES)}')
        if not c.get(SOURCES[c['source']]):
            raise SystemExit(f'updates.toml: {origin}: no {SOURCES[c["source"]]}')
        rx = c.get('review_exclude', [])
        if not isinstance(rx, list) or any(
                not isinstance(p, str) or not p or p.startswith('/') or '..' in p
                or re.search(r'\s', p) for p in rx):
            raise SystemExit(f'updates.toml: {origin}: review_exclude must be a list of '
                             f'paths inside the port')
        lv = c.get('lock_versions', {})
        if not isinstance(lv, dict) or any(
                not re.fullmatch(r'[A-Z][A-Z0-9_]*', k) or not isinstance(p, str)
                or not re.fullmatch(r'(@[a-z0-9._-]+/)?[a-z0-9._-]+', p) for k, p in lv.items()):
            raise SystemExit(f'updates.toml: {origin}: lock_versions must map Makefile '
                             f'variables to npm package names')
        pv = c.get('package_json_versions', {})
        if not isinstance(pv, dict) or any(
                not re.fullmatch(r'[A-Z][A-Z0-9_]*', k) or not isinstance(p, str)
                or not re.fullmatch(r'[A-Za-z0-9_-]+', p) for k, p in pv.items()):
            raise SystemExit(f'updates.toml: {origin}: package_json_versions must map Makefile '
                             f'variables to top-level package.json keys')
        u = c.get('user')
        if u is not None:
            if not USER_RE.match(u.get('name', '')):
                raise SystemExit(f'updates.toml: {origin}: user needs a valid name')
            if 'uid' in u and not (isinstance(u['uid'], int) and 400 <= u['uid'] < 1000):
                raise SystemExit(f'updates.toml: {origin}: user uid must be a number '
                                 f'from 400 to 999')
            for k in ('gecos', 'home'):
                if ':' in u.get(k, '') or '\n' in u.get(k, ''):
                    raise SystemExit(f'updates.toml: {origin}: bad user {k}')
    return cfg


def write(path, text):
    """Write with LF line endings on every system (ports files are LF)."""
    with open(path, 'w', newline='') as f:
        f.write(text)


def read(path):
    with open(path, newline='') as f:
        return f.read()


def http_json(url):
    headers = {'User-Agent': 'pattems-ports-check', 'Accept': 'application/json'}
    if url.startswith('https://api.github.com/') and os.environ.get('GH_TOKEN'):
        headers['Authorization'] = f'Bearer {os.environ["GH_TOKEN"]}'
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def github_releases(repo):
    """Published, non-prerelease release tags of a GitHub repository."""
    rels = http_json(f'https://api.github.com/repos/{repo}/releases?per_page=100')
    return [r['tag_name'] for r in rels if not r['draft'] and not r['prerelease']]


def tag(c, version):
    """The upstream tag of a version (github source)."""
    return c.get('tag_prefix', '') + version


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
    elif c['source'] == 'github':
        prefix = c.get('tag_prefix', '')
        cands = [t[len(prefix):] for t in github_releases(c['repo'])
                 if t.startswith(prefix) and VERSION_RE.match(t[len(prefix):])]
        cands = [v for v in cands if not (ignore and ignore.search(v))]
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
    if c['source'] == 'github':
        return f'https://github.com/{c["repo"]}/releases/tag/{tag(c, version)}'
    return None


def emit(values):
    """key=value lines on stdout, and in $GITHUB_OUTPUT when set."""
    lines = ''.join(f'{k}={v}\n' for k, v in values.items())
    print(lines, end='')
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a') as f:
            f.write(lines)
