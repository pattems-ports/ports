#!/usr/bin/env python3
"""Write the pull request body for a port update (port-update.yml, job pr).

    pr-body.py <results dir>

Environment: ORIGIN, VERSION, OLD, TESTPORT (the testport jobs' result),
RUN_URL, PATCH_LINE (markdown for the ports patch). Prints the body.
"""
import glob
import os
import sys
import urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python3 -I
import portlib  # noqa: E402

JAILS = (('151amd64', '15.1-RELEASE'), ('145amd64', '14.5-RELEASE'))


def text(path, default=''):
    try:
        return portlib.read(path).rstrip('\n')
    except OSError:
        return default


def requires_diff(c, old, new):
    """Lines describing how PyPI's requires_dist changed, or None."""
    if c['source'] != 'pypi':
        return None
    try:
        a, b = (portlib.pypi(c['name'], v)['info'] for v in (old, new))
    except urllib.error.URLError as e:
        return [f'(could not compare: {e})']
    out = []
    if a.get('requires_python') != b.get('requires_python'):
        out.append(f'requires_python: {a.get("requires_python")} -> {b.get("requires_python")}')
    ra, rb = set(a.get('requires_dist') or []), set(b.get('requires_dist') or [])
    out += [f'- {r}' for r in sorted(ra - rb)] + [f'+ {r}' for r in sorted(rb - ra)]
    return out


def main(results):
    e = os.environ
    origin, version, old = e['ORIGIN'], e['VERSION'], e['OLD']
    c = portlib.load_config()[origin]
    passed = e['TESTPORT'] == 'success'
    jails = ' and '.join(r.split('-')[0] for _, r in JAILS)
    deps = text(f'{results}/port/dependents.txt').split()
    diff = requires_diff(c, old, version)

    b = [f'Update of {origin} from {old} to {version}, made by '
         f'[port-update.yml]({e["RUN_URL"]}).', '']
    b.append('- `poudriere testport -b latest`: ' +
             (f'passed on {jails}' if passed else '**FAILED** (see below and the run)'))
    if deps:
        b.append(f'- Direct dependents, built with it (`bulk -t`): {", ".join(deps)}')
    if diff is not None:
        b.append('- PyPI requirements: ' + ('unchanged' if not diff else
                                            'changed, check RUN_DEPENDS:'))
    if diff:
        b += ['', '```diff', *diff, '```']
    b += ['', '```']
    for jail, _ in JAILS:
        b.append(text(f'{results}/testport-{jail}/{jail}-result.txt', f'{jail}: no result'))
        d = text(f'{results}/testport-{jail}/{jail}-deps.txt')
        if d:
            b.append(d)
        b.append('')
    b += ['portlint -AC:', text(f'{results}/port/portlint.txt', 'no portlint output'), '```']

    commit = text(f'{results}/port/commit-msg.txt').split('\n')
    if deps:
        dep_line = (f'Direct dependents built with it on both: {", ".join(deps)}.'
                    if passed else f'Direct dependents: {", ".join(deps)}.')
    else:
        dep_line = f'No ports depend on {origin}.'
    b += ['', '### Draft for Bugzilla', '',
          f'- **Summary:** {origin}: Update to {version}',
          f'- **Attachment:** {e["PATCH_LINE"]}',
          f'- **Attachment description:** {origin}: Update to {version} (git format-patch)',
          '', '```', f'Update to {version}.']
    if len(commit) > 2:
        b += ['', *commit[2:]]
    b += ['', f'Tested: poudriere testport on {" and ".join(r for _, r in JAILS)} amd64',
          f'({e["RUN_URL"]}).', dep_line, '```']
    print('\n'.join(b))


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
