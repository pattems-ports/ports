#!/usr/bin/env python3
"""Write the pull request body for a port update (port-update.yml, job pr).

    pr-body.py <results dir>

Environment: ORIGIN, VERSION, OLD, TESTPORT (the testport jobs' result),
RUN_URL, PATCH_LINE (markdown for the ports patch), FILE (true: a file
run, the body of an issue). Prints the body.
"""
import os
import re
import sys
import urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python3 -I
import portlib  # noqa: E402

def jails(results):
    """(jail, release) of the testport jobs, from their artifacts
    (testport-151amd64 -> 15.1-RELEASE), newest first."""
    out = []
    for d in sorted(os.listdir(results), reverse=True):
        m = re.fullmatch(r'testport-((\d\d)(\d+)amd64)', d)
        if m:
            out.append((m.group(1), f'{m.group(2)}.{m.group(3)}-RELEASE'))
    return out


def tests(results, tested):
    """make test (tools/ci/porttest.sh) per jail: (bullet line or None,
    True if it ran and passed on every jail, {jail: test-result.txt})."""
    res = {j: text(f'{results}/testport-{j}/{j}-test-result.txt') for j, _ in tested}
    res = {j: t for j, t in res.items() if t}
    if not res:
        return None, False, res
    if all('no test target' in t for t in res.values()):
        return '- `make test`: the port has no test target', False, res
    rel = dict(tested)
    ok = [j for j, t in res.items() if 'make test exit 0 ' in t]
    bad = [j for j in res if j not in ok]
    if not bad and len(ok) == len(tested):
        m = re.search(r'(\d+ passed[^=]*?) in [\d.]+s', res[ok[0]])
        return ('- `make test`: passed on ' + ' and '.join(rel[j].split('-')[0] for j in ok)
                + (f' ({m.group(1).strip().rstrip(",")})' if m else '')), True, res
    rels = lambda js: ' and '.join(rel[j].split('-')[0] for j in js)  # noqa: E731
    parts = []
    if bad:
        parts.append(f'**FAILED** on {rels(bad)} (see below and the run)')
    if ok:
        parts.append(f'passed on {rels(ok)}')
    notrun = [j for j, _ in tested if j not in res]
    if notrun:
        parts.append(f'not run on {rels(notrun)} (testport failed)')
    return '- `make test`: ' + '; '.join(parts), False, res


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
    tested = jails(results)
    on = ' and '.join(r.split('-')[0] for _, r in tested)
    deps = text(f'{results}/port/dependents.txt').split()
    diff = requires_diff(c, old, version)

    made = f'made by [port-update.yml]({e["RUN_URL"]})'
    if e.get('FILE') == 'true':
        b = [f'{origin} {version}, up to date here, for filing; {made}. Record the bug '
             f'(and attachments) as `filed` in updates.toml, which closes this issue.', '']
    else:
        b = [f'Update of {origin} from {old} to {version}, {made}.', '']
    if env_file(f'{results}/port/port-info.env').get('new_port') == '1':
        b[0] += ' Not in the ports tree yet: the ports patch adds it.'
    b.append('- `poudriere testport -b latest`: ' +
             (f'passed on {on}' if passed else '**FAILED** (see below and the run)'))
    test_line, tests_passed, test_res = tests(results, tested)
    if test_line:
        b.append(test_line)
    if deps:
        b.append(f'- Direct dependents (not built): {", ".join(deps)}')
    if diff is not None:
        b.append('- PyPI requirements: ' + ('unchanged' if not diff else
                                            'changed, check RUN_DEPENDS:'))
    if diff:
        b += ['', '```diff', *diff, '```']
    b += ['', '```']
    for jail, _ in tested:
        b.append(text(f'{results}/testport-{jail}/{jail}-result.txt', f'{jail}: no result'))
        if jail in test_res:
            b.append(test_res[jail])
        b.append('')
    b += ['portlint -AC:', text(f'{results}/port/portlint.txt', 'no portlint output'), '```']

    info = env_file(f'{results}/port/port-info.env')
    new_port = info.get('new_port') == '1'
    uid = info.get('uid')
    filed = c.get('filed') or {}
    commit = text(f'{results}/port/commit-msg.txt').split('\n')
    if deps:
        dep_line = f'Direct dependents: {", ".join(deps)}.'
    elif not new_port:
        dep_line = f'No ports depend on {origin}.'
    else:
        dep_line = ''
    how = 'poudriere testport and make test' if tests_passed else 'poudriere testport'
    tested_lines = [f'Tested: {how} on {" and ".join(r for _, r in tested)} amd64',
                    f'({e["RUN_URL"]}).'] + ([dep_line] if dep_line else [])
    what = f'{origin} {version}' if new_port else f'{origin}: Update to {version}'
    b += ['', '### Draft for Bugzilla', '']
    if filed.get('bug'):
        att = filed.get('attachment')
        att = [att] if isinstance(att, int) else list(att or [])
        obs = ''
        if att:
            obs = (', obsoleting attachment' + ('s ' if len(att) > 1 else ' ')
                   + ', '.join(str(a) for a in att))
        b.append(f'- **Attach to bug {filed["bug"]}**{obs} (filed at {filed.get("version")})')
    else:
        comment = mk_comment(f'{results}/port/{origin}/Makefile')
        b.append(f'- **Summary:** [NEW PORT] {origin}: {comment}' if new_port
                 else f'- **Summary:** {origin}: Update to {version}')
    b += [f'- **Attachment:** {e["PATCH_LINE"]}',
          f'- **Attachment description:** {what} (git format-patch)']
    if e.get('REVIEW_LINE'):
        excluded = ', '.join(c.get('review_exclude', []))
        b += [f'- **Second attachment, for review:** {e["REVIEW_LINE"]}',
              f'- **Its description:** {what}, without {excluded} (for review; '
              f'the full patch is the one to commit)']
    b += ['', '```']
    if new_port:
        b.append(f'New port: {origin} {version}.' if not filed.get('bug')
                 else f'Updated patch: {origin} {version}, against current main.')
        if filed.get('bug') and filed.get('version') != version and len(commit) > 2:
            b += ['', f'Since {filed.get("version")}:', *commit[2:], '']
        if uid:
            who = f'The {c["user"]["name"]} user and group'
            if str(c['user'].get('uid')) == uid:
                b.append(f'{who} keep UID/GID {uid}, as filed (still free on main).')
            elif info.get('uid_taken'):
                b.append(f'{who} move to UID/GID {uid}: the {info["uid_taken"]} filed '
                         f'earlier has been taken on main since.')
            else:
                b.append(f'{who} get UID/GID {uid}, the first number from 400 free in '
                         f'both UIDs and GIDs on main as of today.')
    else:
        b.append(f'Update to {version}.')
        if len(commit) > 2:
            b += ['', *commit[2:]]
    b += ['', *tested_lines, '```']
    print('\n'.join(b))


def env_file(path):
    out = {}
    for line in text(path).split('\n'):
        if '=' in line:
            k, v = line.split('=', 1)
            out[k] = v
    return out


def mk_comment(path):
    m = re.search(r'^COMMENT=[ \t]*(.+?)[ \t]*$', text(path), re.M)
    return m.group(1) if m else '(COMMENT)'


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
