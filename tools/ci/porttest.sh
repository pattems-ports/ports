#!/bin/sh
# make test of one port from this repository, after tools/ci/testport.sh
# (poudriere 3.4 testport builds, installs and checks the plist, but never
# runs the port's test target).
#
#   ORIGIN=<cat/port> JAIL=<jail> sh tools/ci/porttest.sh
#
# Same settings as testport.sh (ORIGIN, JAIL, PORTS, PTREE, OUT), and the
# poudriere ports tree testport.sh made. Starts a fresh instance of the
# jail on that tree, installs the port's fetch, extract, patch, build, lib,
# run and test dependencies from FreeBSD's latest packages, fetches the
# distfiles with network access and runs make test without it, the way
# poudriere builds. Results in OUT: test.log, test-result.txt.
#
# Exits 0 whether the tests pass or not (test-result.txt says which, for the
# PR body); non-zero only if the jail couldn't be set up.
set -eu
: "${ORIGIN:?}" "${JAIL:?}"
PORTS=${PORTS:-$HOME/ports}
PTREE=${PTREE:-ci}
OUT=${OUT:-.}
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)
res=$OUT/test-result.txt
log=$OUT/test.log
: > "$log"
major=$(echo "$JAIL" | cut -c1-2)

M=$JAIL-$PTREE
poudriere jail -k -j "$JAIL" -p "$PTREE" > /dev/null 2>&1 || :
poudriere jail -s -j "$JAIL" -p "$PTREE" >> "$log" 2>&1
trap 'poudriere jail -k -j "$JAIL" -p "$PTREE" >> "$log" 2>&1 || :' EXIT
net() { jexec "$M-n" env -i PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin HOME=/root "$@"; }
nonet() { jexec "$M" env -i PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin HOME=/root "$@"; }

# No do-test target (no TEST_TARGET, no USE_PYTHON=pytest etc.): nothing to run.
if ! nonet make -C "/usr/ports/$ORIGIN" -n do-test > /dev/null 2>&1; then
	echo "$JAIL: make test: the port has no test target" | tee "$res"
	exit 0
fi

# Point the jail's own ports repo at latest. 14.x calls it FreeBSD, 15.x
# FreeBSD-ports; a repo under any other name would leave quarterly enabled
# beside it.
repo=FreeBSD
if net grep -q '^FreeBSD-ports:' /etc/pkg/FreeBSD.conf; then
	repo=FreeBSD-ports
fi
net mkdir -p /usr/local/etc/pkg/repos
net sh -c "echo '$repo: { url: \"pkg+https://pkg.FreeBSD.org/FreeBSD:$major:amd64/latest\", mirror_type: \"srv\", enabled: yes }' > /usr/local/etc/pkg/repos/FreeBSD.conf"
net env ASSUME_ALWAYS_YES=yes pkg bootstrap -f >> "$log" 2>&1

# Dependency origins (pattern:origin[@flavor][:target]) -> package names.
deps=$(net make -C "/usr/ports/$ORIGIN" -V FETCH_DEPENDS -V EXTRACT_DEPENDS \
    -V PATCH_DEPENDS -V BUILD_DEPENDS -V LIB_DEPENDS -V RUN_DEPENDS -V TEST_DEPENDS |
    tr ' ' '\n' | cut -s -d: -f2 | sort -u)
pkgs=""
for d in $deps; do
	o=${d%@*} f=""
	[ "$o" = "$d" ] || f=${d#*@}
	p=$(net make -C "/usr/ports/$o" ${f:+FLAVOR=$f} -V PKGBASE 2> /dev/null) || continue
	pkgs="$pkgs $p"
done
echo "=== dependencies:$pkgs" >> "$log"
missing=""
# shellcheck disable=SC2086
if ! net env ASSUME_ALWAYS_YES=yes pkg install -y $pkgs >> "$log" 2>&1; then
	# One at a time, to name the ones FreeBSD's packages lack; make builds
	# those from source below, with network access.
	for p in $pkgs; do
		net env ASSUME_ALWAYS_YES=yes pkg install -y "$p" >> "$log" 2>&1 || missing="$missing $p"
	done
fi

t0=$(date +%s)
rc=0
net make -C "/usr/ports/$ORIGIN" depends test-depends checksum >> "$log" 2>&1 || rc=$?
if [ $rc -eq 0 ]; then
	echo "=== make test (no network)" >> "$log"
	nonet make -C "/usr/ports/$ORIGIN" test >> "$log" 2>&1 || rc=$?
fi
{
	echo "$JAIL: make test exit $rc after $(( ($(date +%s) - t0) / 60 )) min"
	[ -z "$missing" ] || echo "not in FreeBSD's packages, built from source:$missing"
	# pytest's summary line, else the end of the log.
	s=$(grep -E '^=+ .*(passed|failed|error|no tests ran).* =+$' "$log" | tail -1)
	if [ -n "$s" ]; then echo "$s"; else tail -5 "$log"; fi
} | tee "$res"
exit 0
