#!/usr/bin/env python3
"""Make the edits a port needs outside its own directory, in a ports tree.

    tree-edits.py <origin> <ports tree>

From updates.toml, regenerated against the given tree every time:
- the `user` table: the user and group in UIDs and GIDs. Its `uid` (the
  number already filed) when that is still free in both files; otherwise
  the lowest number from 400 up that is free in both and not the `uid` of
  another port here;
- the category Makefile: `SUBDIR += <port>`, when the port isn't listed.
Each edit is skipped when the tree already has it, so for a committed
port this does nothing. Prints uid=<number> for a user that is in the
tree after the run (added or already there), and the files it changed as
changed=<path> lines.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python3 -I
import portlib  # noqa: E402

FIRST_ID = 400


def entries(lines):
    """{name: id} of the non-comment lines of UIDs or GIDs."""
    out = {}
    for line in lines:
        if line and not line.startswith('#'):
            f = line.split(':')
            out[f[0]] = int(f[2])
    return out


def insert_sorted(lines, new, new_id):
    """Replace the '# free: <id>' marker, or insert new before the first
    entry with a larger id."""
    for i, line in enumerate(lines):
        if re.match(rf'^#\s*free:\s*{new_id}\s*$', line):
            return lines[:i] + [new] + lines[i + 1:]
    for i, line in enumerate(lines):
        if line and not line.startswith('#') and int(line.split(':')[2]) > new_id:
            return lines[:i] + [new] + lines[i:]
    return lines + [new]


def add_user(tree, u, reserved=()):
    """(number, changed files, taken): taken is the filed uid when main
    has given it to someone else since. reserved: the numbers filed for
    other ports here."""
    up, gp = os.path.join(tree, 'UIDs'), os.path.join(tree, 'GIDs')
    uids, gids = (portlib.read(p).split('\n') for p in (up, gp))
    ue, ge = entries(uids), entries(gids)
    name, changed, taken = u['name'], [], None
    n = ue.get(name, ge.get(name))
    if n is None:
        used = set(ue.values()) | set(ge.values())
        if u.get('uid') is not None and u['uid'] not in used:
            n = u['uid']
        else:
            taken = u.get('uid')
            n = FIRST_ID
            while n in used or n in reserved:
                n += 1
    if name not in ue:
        line = (f'{name}:*:{n}:{n}::0:0:{u.get("gecos", name)}:'
                f'{u.get("home", "/nonexistent")}:/usr/sbin/nologin')
        portlib.write(up, '\n'.join(insert_sorted(uids, line, n)))
        changed.append('UIDs')
    if name not in ge:
        portlib.write(gp, '\n'.join(insert_sorted(gids, f'{name}:*:{n}:', n)))
        changed.append('GIDs')
    return n, changed, taken


def add_subdir(tree, origin):
    cat, port = origin.split('/')
    path = os.path.join(tree, cat, 'Makefile')
    lines = portlib.read(path).split('\n')
    sub = re.compile(r'^\s*SUBDIR\s*\+=\s*(\S+)\s*$')
    idx = [(i, m.group(1)) for i, line in enumerate(lines) if (m := sub.match(line))]
    if not idx:
        raise SystemExit(f'{cat}/Makefile has no SUBDIR += lines')
    if any(p == port for _, p in idx):
        return []
    at = next((i for i, p in idx if p > port), idx[-1][0] + 1)
    indent = re.match(r'^(\s*)', lines[idx[0][0]]).group(1)
    lines.insert(at, f'{indent}SUBDIR += {port}')
    portlib.write(path, '\n'.join(lines))
    return [f'{cat}/Makefile']


def main(origin, tree):
    cfg = portlib.load_config()
    c = cfg.get(origin)
    if c is None:
        raise SystemExit(f'{origin} is not in updates.toml')
    changed = add_subdir(tree, origin)
    if c.get('user'):
        reserved = {o['user']['uid'] for k, o in cfg.items()
                    if k != origin and o.get('user', {}).get('uid') is not None}
        n, ch, taken = add_user(tree, c['user'], reserved)
        changed += ch
        print(f'uid={n}')
        if taken is not None:
            print(f'uid_taken={taken}')
    for p in changed:
        print(f'changed={p}')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2])
