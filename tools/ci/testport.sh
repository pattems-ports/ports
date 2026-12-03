#!/bin/sh
# poudriere testport of one port from this repository, with the
# dependencies from FreeBSD's latest packages (-b latest).
#
#   ORIGIN=<cat/port> JAIL=<jail> sh tools/ci/testport.sh
#
# Runs on FreeBSD with poudriere and the jail set up (port-update.yml's
# testport jobs, or a local machine). Settings, from the environment:
#   ORIGIN  the port, copied from this repository
#   JAIL    poudriere jail; its first two characters are the FreeBSD major
#           version (151amd64 -> FreeBSD:15:amd64)
#   PORTS   ports tree directory, made fresh (default $HOME/ports)
#   PTREE   poudriere ports tree name, (re)created (default ci)
#   OUT     results: testport.log, port-build.log, result.txt (default .)
#
# The tree is at the newest commit any package in FreeBSD's latest repo for
# that major version was built from (ports_top_git_hash). Packages that
# didn't change keep the commit of the build that made them, so a repo holds
# several; at the newest one every package's version matches the tree, and
# -b latest fetches them instead of rebuilding everything whose version moved
# on ports main since. Current main when no commit can be had.
set -eu
: "${ORIGIN:?}" "${JAIL:?}"
PORTS=${PORTS:-$HOME/ports}
PTREE=${PTREE:-ci}
OUT=${OUT:-.}
REPO=$(cd "$(dirname "$0")/../.." && pwd)
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)
major=$(echo "$JAIL" | cut -c1-2)

site=$OUT/packagesite.pkg
fetch -qo "$site" "https://pkg.FreeBSD.org/FreeBSD:$major:amd64/latest/packagesite.pkg" || :
hashes=$(tar -xOf "$site" packagesite.yaml 2> /dev/null |
    grep -o '"ports_top_git_hash":"[0-9a-f]*"' | cut -d'"' -f4 | sort -u) || hashes=""
rm -f "$site"
rm -rf "$PORTS"
git init -q "$PORTS"
git -C "$PORTS" remote add origin https://github.com/freebsd/freebsd-ports.git
best="" bestt=0
for h in $hashes; do
	git -C "$PORTS" fetch -q --depth 1 origin "$h" || continue
	t=$(git -C "$PORTS" log -1 --format=%ct "$h")
	if [ "$t" -gt "$bestt" ]; then best=$h bestt=$t; fi
done
if [ -n "$best" ]; then
	git -C "$PORTS" checkout -q "$best"
	tree="$JAIL: ports tree $(echo "$best" | cut -c1-12) ($(git -C "$PORTS" log -1 --format=%cs)), the newest commit of the FreeBSD:$major:amd64 latest packages ($(echo $hashes | wc -w | tr -d ' ') in the repo)"
else
	git -C "$PORTS" fetch -q --depth 1 origin main
	git -C "$PORTS" checkout -q FETCH_HEAD
	tree="$JAIL: ports tree main $(git -C "$PORTS" log -1 --format='%h %cs') (no commit of the latest packages could be fetched)"
fi
echo "$tree"

rm -rf "${PORTS:?}/$ORIGIN"
cp -R "$REPO/$ORIGIN" "$PORTS/$ORIGIN"
# UIDs/GIDs and the category Makefile, when the port needs them.
python3 -I "$REPO/tools/tree-edits.py" "$ORIGIN" "$PORTS"
if poudriere ports -l -n -q | grep -x "$PTREE" > /dev/null; then
	poudriere ports -d -p "$PTREE"
fi
poudriere ports -c -p "$PTREE" -m null -M "$PORTS"

t0=$(date +%s)
# -v: poudriere says why it doesn't fetch a package.
poudriere testport -v -j "$JAIL" -p "$PTREE" -b latest -o "$ORIGIN" > "$OUT/testport.log" 2>&1 &
pid=$!
n=0
while kill -0 $pid 2> /dev/null; do
	sleep 15
	n=$((n + 1))
	if [ $((n % 20)) -eq 0 ] && kill -0 $pid 2> /dev/null; then
		echo "$(date -u +%H:%M) $(grep -E '^\[[0-9:]+\]' "$OUT/testport.log" | tail -1 | cut -c1-120)"
	fi
done
rc=0
wait $pid || rc=$?

. /usr/local/etc/poudriere.conf
L=${POUDRIERE_DATA:-$BASEFS/data}/logs/bulk/$JAIL-$PTREE/latest/logs
# The tested port's log (fetched packages get logs too, so not the newest
# file but the one named after its package); dependencies poudriere built
# itself (it didn't fetch them) each have a "Finished" line.
pkgname=$(sed -n 's/^===>  Building packages for //p' "$OUT/testport.log" | tail -1)
log=""
[ -n "$pkgname" ] && log=$(ls "$L/$pkgname.log" 2> /dev/null || :)
[ -n "$log" ] && cp "$log" "$OUT/port-build.log"
built=$(grep -E '\] Finished ' "$OUT/testport.log" | sed 's/.*Finished \([^ ]*\) .*/\1/' | sort -u | tr '\n' ' ')
{
	echo "$JAIL: poudriere testport exit $rc after $(( ($(date +%s) - t0) / 60 )) min"
	echo "$tree"
	echo "dependencies built (not fetched): ${built:-none}"
	grep -E 'Package fetch: (Will fetch [0-9]+ packages|Skipping)' "$OUT/testport.log" |
	    sed 's/^\[[^]]*\] *//' | sort -u | head -8 || :
	grep -E 'Warning:|Error|^=> |pkg-plist issues' "$OUT/port-build.log" 2> /dev/null |
	    grep -v '^=> SHA256' | tail -15 || :
} | tee "$OUT/result.txt"
tail -15 "$OUT/testport.log"
exit $rc
