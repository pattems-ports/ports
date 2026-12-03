#!/usr/bin/env python3
"""Bump a port in this repository to a new upstream version.

    port-update.py <origin> <version>

Run from the repository root. Sets DISTVERSION (or PORTVERSION, whichever
the Makefile uses) and drops PORTREVISION; distinfo is left for
`make makesum` on FreeBSD. Writes commit-msg.txt, the ports commit
message, and prints key=value lines for the workflow.
"""
import os
import re
import sys
import urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python3 -I
import portlib  # noqa: E402


def main(origin, version):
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
    if portlib.vkey(version) <= portlib.vkey(old):
        raise SystemExit(f'{origin} is at {old} already; {version} is not newer')
    if c['source'] == 'pypi':
        try:
            portlib.pypi(c['name'], version)
        except urllib.error.HTTPError as e:
            raise SystemExit(f'{c["name"]} {version} is not on PyPI ({e.code})')
    mk = portlib.set_var(mk, name, version)
    mk = re.sub(r'^PORTREVISION=[ \t]*\S+\n', '', mk, flags=re.M)
    portlib.write(mk_path, mk)
    msg = [f'{origin}: Update to {version}']
    url = portlib.changes_url(c, version)
    if url:
        msg += ['', f'Changes: {url}']
    portlib.write(os.path.join(portlib.ROOT, 'commit-msg.txt'), '\n'.join(msg) + '\n')
    portlib.emit({'origin': origin, 'slug': origin.replace('/', '-'),
                  'old_version': old, 'version': version})


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2])
