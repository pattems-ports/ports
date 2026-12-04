#!/usr/bin/env python3
"""Daily check of every port in updates.toml.

    check.py [--dry-run] [--main DIR]

Compares three things per origin: our copy (this repository's main), the
same port on FreeBSD ports main (a sparse clone of git.FreeBSD.org, made
in DIR when it isn't there yet), and the newest upstream release.
sync.tsv records the ports-main tree of each origin as of our last sync.

- Our copy is missing: import it from ports main.
- Our copy is the same as ports main: in sync.
- Ports main changed since the last sync (or there was none yet), and its
  version is at least ours: replace our copy with ports main's (our filed
  update or new port was committed, or someone else changed the port).
- No sync yet and ours is newer: pending, with ports main as the base.
- Not in ports main: a new port, pending.
- Ports main changed since the last sync, but ours is newer: our pending
  update needs a rebase on ports main's change (a warning).
- Ports main unchanged since the last sync, ours differs: an update waiting
  to be filed, or filed (updates.toml: filed = {version, bug}).
- Upstream is newer than ours: start port-update.yml for it, unless the
  port is held, a run for that version is going or ran already. A failed
  run makes this check fail until port-update.yml is rerun by hand.

Syncs are committed one per origin and pushed before anything is started.
With --dry-run nothing is committed, pushed or started.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python3 -I
import portlib  # noqa: E402

MAIN_URL = 'https://git.FreeBSD.org/ports.git'
SYNC = os.path.join(portlib.ROOT, 'sync.tsv')


def git(*args, cwd=portlib.ROOT, check=True):
    r = subprocess.run(['git', *args], cwd=cwd, capture_output=True, text=True)
    if check and r.returncode:
        raise SystemExit(f'git {" ".join(args)}: {r.stderr.strip()}')
    return r.stdout.strip() if r.returncode == 0 else None


def gh(*args):
    return subprocess.run(['gh', *args], capture_output=True, text=True, check=True).stdout


def clone_main(path, origins):
    if not os.path.isdir(os.path.join(path, '.git')):
        os.makedirs(path)
        git('init', '-q', cwd=path)
        git('config', 'core.autocrlf', 'false', cwd=path)  # ports files are LF
        git('remote', 'add', 'origin', MAIN_URL, cwd=path)
        git('fetch', '-q', '--depth', '1', '--filter=blob:none', 'origin', 'main', cwd=path)
        git('sparse-checkout', 'set', '--no-cone', *[f'/{o}/' for o in origins], cwd=path)
        git('checkout', '-q', 'FETCH_HEAD', cwd=path)
    return git('rev-parse', '--short=12', 'HEAD', cwd=path)


def read_sync():
    out = {}
    if os.path.exists(SYNC):
        for line in portlib.read(SYNC).splitlines():
            if line and not line.startswith('#'):
                origin, tree, commit = line.split('\t')[:3]
                out[origin] = (tree, commit)
    return out


def write_sync(sync):
    lines = ['# origin\tports-main tree\tports-main commit (written by tools/check.py)']
    lines += [f'{o}\t{t}\t{c}' for o, (t, c) in sorted(sync.items())]
    portlib.write(SYNC, '\n'.join(lines) + '\n')


def makefile_info(path):
    return portlib.port_info(portlib.read(os.path.join(path, 'Makefile')))


def earlier_runs(origin, version):
    """'status/conclusion' of earlier port-update runs for origin+version."""
    title = f'Port update {origin} {version}'
    runs = json.loads(gh('run', 'list', '--repo', os.environ['GITHUB_REPOSITORY'],
                         '--workflow', 'port-update.yml', '--limit', '200',
                         '--json', 'displayTitle,status,conclusion'))
    return [f'{r["status"]}/{r["conclusion"]}' for r in runs if r['displayTitle'] == title]


def pr_state(branch):
    r = subprocess.run(['gh', 'pr', 'view', branch, '--repo', os.environ['GITHUB_REPOSITORY'],
                        '--json', 'state,url'], capture_output=True, text=True)
    return json.loads(r.stdout) if r.returncode == 0 else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--main', default=os.path.join(os.environ.get('RUNNER_TEMP', '/tmp'),
                                                   'ports-main'))
    args = ap.parse_args()
    cfg = portlib.load_config()
    main_commit = clone_main(args.main, list(cfg))
    sync = read_sync()
    rows, errors, warnings, to_file, dispatch = [], [], [], [], []

    # Pass 1: our copy against ports main.
    for origin in cfg:
        ours_path = os.path.join(portlib.ROOT, origin)
        main_path = os.path.join(args.main, origin)
        main_tree = git('rev-parse', f'HEAD:{origin}', cwd=args.main, check=False)
        ours_tree = git('rev-parse', f'HEAD:{origin}', check=False)
        if main_tree is None and ours_tree is None:
            errors.append(f'{origin}: neither here nor in ports main')
            continue
        if main_tree is None:
            state = 'new port (not in ports main)'
        elif ours_tree is None or ours_tree == main_tree or (
                sync.get(origin, (None,))[0] != main_tree
                and portlib.info_key(makefile_info(main_path))
                >= portlib.info_key(makefile_info(ours_path))):
            if ours_tree is None:
                state, msg = 'imported from ports main', 'Import from ports main'
            elif ours_tree == main_tree:
                state, msg = 'in sync', None
            else:
                state, msg = 'synced with ports main', 'Sync with ports main'
            if msg and not args.dry_run:
                shutil.rmtree(ours_path, ignore_errors=True)
                shutil.copytree(main_path, ours_path)
            if sync.get(origin, (None,))[0] != main_tree:
                sync[origin] = (main_tree, main_commit)
            if msg and not args.dry_run:
                write_sync(sync)
                git('add', '-A', origin, 'sync.tsv')
                git('commit', '-q', '-m', f'{origin}: {msg}\n\nports main {main_commit}')
        elif origin not in sync:
            # Added here ahead of ports main (e.g. with an update filed
            # already): ports main as it is now is the base.
            sync[origin] = (main_tree, main_commit)
            state = 'pending'
        elif sync[origin][0] != main_tree:
            state = 'pending, ports main changed since'
            warnings.append(f'{origin}: ports main changed since the sync at '
                            f'{sync[origin][1]}; rebase the pending update on it')
        else:
            state = 'pending'
        if state.startswith('pending') or state.startswith('new port'):
            ours_v = portlib.pkg_version(makefile_info(ours_path))
            filed = cfg[origin].get('filed') or {}
            if filed.get('version') == makefile_info(ours_path)[0]:
                state += f', filed as bug {filed.get("bug")}'
            elif cfg[origin].get('hold'):
                state += ', held, not to be filed yet'
            else:
                to_file.append(f'{origin} {ours_v}')
        rows.append([origin, state])

    if not args.dry_run:
        write_sync(sync)
        if git('status', '--porcelain', 'sync.tsv'):
            git('add', 'sync.tsv')
            git('commit', '-q', '-m', f'sync.tsv: ports main {main_commit}')
        if git('rev-list', '--count', '@{u}..HEAD') != '0':
            for _ in range(3):
                if subprocess.run(['git', 'push', '-q'], cwd=portlib.ROOT).returncode == 0:
                    break
                git('pull', '-q', '--rebase')
            else:
                raise SystemExit('push failed')

    # Pass 2: upstream against our copy (as it is now, after the syncs).
    table = []
    for origin, state in rows:
        ours_path = os.path.join(portlib.ROOT, origin)
        main_path = os.path.join(args.main, origin)
        c = cfg[origin]
        ours = makefile_info(ours_path) if os.path.isdir(ours_path) else makefile_info(main_path)
        main_v = (portlib.pkg_version(makefile_info(main_path))
                  if os.path.isdir(main_path) else '-')
        try:
            up = portlib.latest(c)
        except Exception as e:  # noqa: BLE001 - report every source failure
            errors.append(f'{origin}: upstream lookup failed: {e}')
            up = '?'
        if up != '?' and portlib.vkey(up) > portlib.vkey(ours[0]):
            branch = f'update/{origin.replace("/", "-")}-{up}'
            if c.get('hold'):
                state += f'; {up} held: {c["hold"]}'
            elif args.dry_run:
                state += f'; would start the {up} update'
            else:
                runs = earlier_runs(origin, up)
                if not runs:
                    dispatch.append((origin, up))
                    state += f'; started the {up} update'
                elif any(s in r for r in runs for s in ('queued', 'in_progress', 'waiting',
                                                         'pending', 'requested')):
                    state += f'; {up} update running'
                elif any(r == 'completed/success' for r in runs):
                    pr = pr_state(branch)
                    if pr and pr['state'] == 'OPEN':
                        state += f'; {up} update waiting for review ({pr["url"]})'
                    else:
                        state += f'; {up} update PR closed without merging'
                        warnings.append(f'{origin}: the {up} PR was closed without merging; '
                                        f'add ignore or hold in updates.toml')
                else:
                    state += f'; {up} update FAILED'
                    errors.append(f'{origin}: Port update {origin} {up} ran and failed; '
                                  f'rerun port-update.yml by hand after fixing it')
        table.append([origin, portlib.pkg_version(ours), main_v, up, state])

    for origin, version in dispatch:
        gh('workflow', 'run', 'port-update.yml', '--repo', os.environ['GITHUB_REPOSITORY'],
           '--ref', 'main', '-f', f'origin={origin}', '-f', f'version={version}')

    out = [f'Ports main: {main_commit}', '',
           '| Origin | Here | Ports main | Upstream | State |', '|---|---|---|---|---|']
    out += ['| ' + ' | '.join(r) + ' |' for r in table]
    if to_file:
        # With the open "File <origin> <version>" issue of a file run, if any.
        try:
            issues = json.loads(gh('issue', 'list', '--repo', os.environ['GITHUB_REPOSITORY'],
                                   '--state', 'open', '--limit', '200',
                                   '--json', 'title,url'))
        except subprocess.CalledProcessError:
            issues = []
        items = []
        for entry in to_file:
            origin = entry.split(' ')[0]
            url = next((i['url'] for i in issues if i['title'].startswith(f'File {origin} ')),
                       None)
            items.append(f'{entry} ([issue]({url}))' if url else
                         f'{entry} (no file run yet: port-update.yml with file)')
        out += ['', '**To file:** ' + ', '.join(items)]
    for w in warnings:
        out.append(f'\n**Warning:** {w}')
        print(f'::warning::{w}')
    for e in errors:
        out.append(f'\n**Error:** {e}')
        print(f'::error::{e}')
    print('\n'.join(out))
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as f:
            f.write('\n'.join(out) + '\n')
    sys.exit(1 if errors else 0)


if __name__ == '__main__':
    main()
