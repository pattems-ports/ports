#!/usr/bin/env python3
"""Bump a port in this repository to a new upstream version.

    port-update.py [--test] <origin> <version>

Run from the repository root. Sets DISTVERSION (or PORTVERSION, whichever
the Makefile uses) and drops PORTREVISION; distinfo is left for
`make makesum` on FreeBSD. For a USES=npm port with a github source,
files/packagejsons is refreshed from the release's source tarball (the
same paths). Writes commit-msg.txt (the ports commit message for an
update) and commit-msg-new.txt (for a port not in the ports tree yet),
and prints key=value lines for the workflow.

--test: <version> must be the port's current version; the Makefile is left
as it is (a test run of port-update.yml).
"""
import io
import json
import os
import re
import sys
import tarfile
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python3 -I
import portlib  # noqa: E402


def check_exists(c, version):
    try:
        if c['source'] == 'pypi':
            portlib.pypi(c['name'], version)
        elif c['source'] == 'github':
            portlib.http_json(f'https://api.github.com/repos/{c["repo"]}/releases/tags/'
                              f'{portlib.tag(c, version)}')
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise SystemExit(f'{version} is not released on {c["source"]}')
        raise SystemExit(f'cannot check {version} on {c["source"]}: HTTP {e.code} {e.reason}')


def refresh_packagejsons(c, version, port):
    """Copy files/packagejsons/<path> from the release tarball's <path>."""
    pj = os.path.join(port, 'files', 'packagejsons')
    if not os.path.isdir(pj):
        return []
    if c['source'] != 'github':
        raise SystemExit('files/packagejsons needs a github source to refresh from')
    want = sorted(os.path.relpath(os.path.join(d, f), pj).replace(os.sep, '/')
                  for d, _, files in os.walk(pj) for f in files)
    url = f'https://codeload.github.com/{c["repo"]}/tar.gz/refs/tags/{portlib.tag(c, version)}'
    req = urllib.request.Request(url, headers={'User-Agent': 'pattems-ports-update'})
    with urllib.request.urlopen(req, timeout=600) as r:
        data = r.read()
    found = {}
    with tarfile.open(fileobj=io.BytesIO(data)) as t:
        for m in t.getmembers():
            rel = m.name.split('/', 1)[1] if '/' in m.name else ''
            if m.isfile() and rel in want:
                found[rel] = t.extractfile(m).read()
    missing = [w for w in want if w not in found]
    if missing:
        raise SystemExit(f'not in the {version} tarball: {" ".join(missing)}')
    for rel, content in found.items():
        with open(os.path.join(pj, rel), 'wb') as f:
            f.write(content)
    return want


def lock_version(port, pkg):
    """The version of npm package <pkg> in files/packagejsons' lockfile."""
    pj = os.path.join(port, 'files', 'packagejsons')
    pnpm = os.path.join(pj, 'pnpm-lock.yaml')
    npm = os.path.join(pj, 'package-lock.json')
    if os.path.exists(pnpm):
        # packages section: "  next@16.4.2:" (pnpm 9+), "  /next@16.4.2:" (older)
        found = set(re.findall(rf'^  /?{re.escape(pkg)}@([0-9][^:(\s]*):$',
                               portlib.read(pnpm), re.M))
    elif os.path.exists(npm):
        found = {v['version'] for k, v in json.loads(portlib.read(npm)).get('packages', {}).items()
                 if k.endswith(f'node_modules/{pkg}') and 'version' in v}
    else:
        raise SystemExit('lock_versions: no pnpm-lock.yaml or package-lock.json '
                         'in files/packagejsons')
    if len(found) != 1:
        raise SystemExit(f'lock_versions: {pkg} has {len(found)} versions in the lockfile '
                         f'({" ".join(sorted(found))}), expected one')
    return found.pop()


def package_json_version(port, key):
    """A top-level version value in files/packagejsons/package.json, without a
    leading "v" (e.g. "clientReactRelease": "v1.0.1" -> 1.0.1)."""
    path = os.path.join(port, 'files', 'packagejsons', 'package.json')
    if not os.path.exists(path):
        raise SystemExit('package_json_versions: no files/packagejsons/package.json')
    value = json.loads(portlib.read(path)).get(key)
    if not isinstance(value, str):
        raise SystemExit(f'package_json_versions: package.json has no string {key!r}')
    value = value[1:] if value.startswith('v') else value
    if not portlib.VERSION_RE.match(value):
        raise SystemExit(f'package_json_versions: {key} is {value!r}, not a version')
    return value


def main(origin, version, test=False):
    cfg = portlib.load_config()
    if origin not in cfg:
        raise SystemExit(f'{origin} is not in updates.toml')
    if not portlib.VERSION_RE.match(version):
        raise SystemExit(f'bad version {version!r}')
    c = cfg[origin]
    port = os.path.join(portlib.ROOT, origin)
    mk_path = os.path.join(port, 'Makefile')
    if not os.path.exists(mk_path):
        raise SystemExit(f'{origin} is not in this repository yet (check.yml imports it)')
    mk = portlib.read(mk_path)
    name, old = portlib.version_var(mk)
    if test:
        if version != old:
            raise SystemExit(f'--test: {origin} is at {old}, not {version}')
    elif portlib.vkey(version) <= portlib.vkey(old):
        raise SystemExit(f'{origin} is at {old} already; {version} is not newer')
    check_exists(c, version)
    if not test:
        mk = portlib.set_var(mk, name, version)
        mk = re.sub(r'^PORTREVISION=[ \t]*\S+\n', '', mk, flags=re.M)
        portlib.write(mk_path, mk)
    refreshed = refresh_packagejsons(c, version, port)
    # Makefile variables that follow the release: a package in the lockfile
    # (a distfile that must match it, e.g. NEXT_VERSION for
    # @next/swc-wasm-nodejs), or a version pinned in package.json (e.g.
    # CLIENT_VERSION for audiobookshelf's clientReactRelease).
    follow = [(var, lock_version(port, pkg), f'{pkg} in the lockfile', 'lock_versions')
              for var, pkg in c.get('lock_versions', {}).items()]
    follow += [(var, package_json_version(port, key), f'{key} in package.json',
                'package_json_versions')
               for var, key in c.get('package_json_versions', {}).items()]
    bumped = []
    if follow:
        mk = portlib.read(mk_path)
        for var, want, src, setting in follow:
            have = portlib.var(mk, var)
            if have is None:
                raise SystemExit(f'{setting}: the Makefile sets no {var}')
            if want != have:
                if test:
                    raise SystemExit(f'--test: {var} is {have}, {src} says {want}')
                mk = portlib.set_var(mk, var, want)
                bumped.append(f'- {var}: {have} -> {want} ({src})')
        portlib.write(mk_path, mk)
    url = portlib.changes_url(c, version)
    msg = [f'{origin}: Update to {version}']
    if url:
        msg += ['', f'Changes: {url}']
    if refreshed or bumped:
        msg.append('')
    if refreshed:
        msg.append('- Update files/packagejsons from the release')
    msg += bumped
    portlib.write(os.path.join(portlib.ROOT, 'commit-msg.txt'), '\n'.join(msg) + '\n')
    descr = portlib.read(os.path.join(port, 'pkg-descr')).strip()
    portlib.write(os.path.join(portlib.ROOT, 'commit-msg-new.txt'),
                  f'{origin}: New port\n\n{descr}\n')
    portlib.emit({'origin': origin, 'slug': origin.replace('/', '-'),
                  'old_version': old, 'version': version,
                  # commas: port-info.env is sourced by sh
                  'review_exclude': ','.join(c.get('review_exclude', []))})


if __name__ == '__main__':
    argv = sys.argv[1:]
    test = argv[:1] == ['--test']
    if test:
        argv = argv[1:]
    if len(argv) != 2:
        raise SystemExit(__doc__)
    main(argv[0], argv[1], test)
