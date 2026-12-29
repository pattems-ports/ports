# pattems-ports/ports

FreeBSD ports maintained by Pattems, with automated update checks. The
categories sit at the top level, so the repository can serve as a
poudriere overlay:

```sh
poudriere ports -c -p pattems -m git+https -U https://github.com/pattems-ports/ports.git -B main
poudriere bulk -j <jail> -p <tree> -O pattems <origin>
```

`main` holds each port as it should be in the ports tree: the same as
FreeBSD ports main, or newer when an update has been merged here but not
committed there yet, plus new ports that aren't in the tree yet.

New ports that add a user (UIDs/GIDs) can't be built from the overlay
alone, because poudriere reads UIDs and GIDs from the main tree. Run
`tools/tree-edits.py <origin> <ports tree>` on that tree first; it also
adds the port to its category Makefile. The workflows do the same on
every tree they use, and the ports patch carries those edits.

## How it works

- **`updates.toml`** lists the ports and where their releases come from.
- **`check.yml`** (daily, and by hand) runs `tools/check.py`:
  - imports a newly listed port from ports main;
  - replaces our copy with ports main's when ports main has caught up with
    it or moved past it (`sync.tsv` records the ports-main tree of the
    last sync);
  - starts `port-update.yml` for every port with a newer upstream release;
  - lists what is waiting to be filed, and fails when an earlier update run
    failed.
- **`port-update.yml`** (inputs: origin, version) bumps the port, runs
  `make makesum` and portlint on FreeBSD, makes the ports patch with
  `git format-patch` against git.FreeBSD.org main, testports it with
  `-b latest` on the releases FreeBSD's packages are built on (15.1 and
  14.4 as of 2026-12, read from the package repos by
  `tools/ci/builders.sh`), on the tree those packages were built from
  (`tools/ci/testport.sh`, which also runs on any FreeBSD machine with
  poudriere), runs `make test` there if the port has a test target
  (`tools/ci/porttest.sh`: poudriere testport doesn't), lists the direct
  dependents (not built), and opens a pull
  request with the results and a draft for Bugzilla. The patch is attached
  to a release named `<cat>-<port>-<version>`.

Nothing is sent to Bugzilla or upstream. After review: merge the PR, file
it, then record `filed = { version = "...", bug = ... }` in `updates.toml`.

To try the pipeline without a new release, run `port-update.yml` by hand
with `test` ticked and the port's current version: everything runs on
FreeBSD, and the PR body and ports patch go to the run summary instead of
a branch, release and PR.

To file a port that is up to date here but not filed yet (a new port, or
one whose update was merged without filing), run `port-update.yml` by
hand with `file` ticked and the current version: the same runs, the
patch on a release, and the PR body (with the Bugzilla draft) in an issue
`File <origin> <version>`. Record `filed` in a commit that says `Closes #N`.
The daily check links that issue from its "To file" line.

To pause a port, set `hold = "reason"` in its `updates.toml` entry: new
versions are reported but not updated, and a port that isn't filed yet
stays off the "To file" list.
