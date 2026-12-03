#!/bin/sh
# Which FreeBSD release FreeBSD's latest packages are built on, per major
# version: the jails to test on, so poudriere -b latest can fetch every
# dependency (a package built on an older minor release can have other
# dependencies than the same port on a newer one, e.g. glib's libinotify
# before 14.5's native inotify, and poudriere then rebuilds it).
#
#   sh tools/ci/builders.sh 15 14
#
# Prints, for $GITHUB_OUTPUT:
#   jails=["151amd64","144amd64"]       (JSON, for a job matrix)
#   create=<jail> <release>;...         (for poudriere jail -c)
# The release is the most common FreeBSD_version annotation in the major
# version's latest packagesite (e.g. 1404000 -> 14.4-RELEASE).
set -eu
[ $# -gt 0 ] || { echo "usage: builders.sh <major> ..." >&2; exit 2; }
untar() {
	if tar --version 2> /dev/null | grep -q GNU; then
		tar --zstd -xOf - packagesite.yaml
	else
		tar -xOf - packagesite.yaml
	fi
}
jails="" create=""
for major in "$@"; do
	v=$(curl -sSfL "https://pkg.FreeBSD.org/FreeBSD:$major:amd64/latest/packagesite.pkg" | untar |
	    grep -o '"FreeBSD_version":"[0-9]*"' | cut -d'"' -f4 |
	    sort | uniq -c | sort -rn | head -1 | awk '{print $2}')
	case "$v" in
	"$major"[0-9][0-9][0-9][0-9][0-9]) ;;
	*) echo "FreeBSD:$major:amd64: no FreeBSD_version found ($v)" >&2; exit 1 ;;
	esac
	minor=$(( (v / 1000) % 100 ))
	jail="$major${minor}amd64"
	jails="$jails${jails:+,}\"$jail\""
	create="$create${create:+;}$jail $major.$minor-RELEASE"
	echo "FreeBSD:$major:amd64 latest packages: FreeBSD_version $v -> $major.$minor-RELEASE" >&2
done
echo "jails=[$jails]"
echo "create=$create"
