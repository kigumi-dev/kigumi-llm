#!/bin/sh
# go test for lanes: filtered, bounded, and failing when the -run pattern matches nothing.
# usage: scripts/lane-test.sh ./internal/<pkg> -run '<pattern>' [go test flags...]
# Escape hatches for the master oracle only: LANE_TEST_FULL=1 (whole package), LANE_TEST_HEAVY=1 (-race, RC checker).
set -u
case " $* " in
  *" ./... "*) [ "${LANE_TEST_FULL:-}" = 1 ] || { echo "lane-test: ./... is for master verification, not lanes" >&2; exit 2; } ;;
esac
case " $* " in *" -run "*|*" -run="*) ;; *)
  [ "${LANE_TEST_FULL:-}" = 1 ] || { echo "lane-test: pass -run '<pattern>' (LANE_TEST_FULL=1 runs the whole package)" >&2; exit 2; } ;;
esac
case " $* ${KIGUMI_CFLAGS:-} " in *" -race "*|*RC_CHECK*|*fsanitize*)
  [ "${LANE_TEST_HEAVY:-}" = 1 ] || { echo "lane-test: -race, sanitizers and the RC checker run on master only" >&2; exit 2; } ;;
esac
case " $* " in *" -count=1 "*) echo "lane-test: -count=1 bypasses the test cache; keep it only if testdata/ or std/ changed" >&2 ;; esac
extra=""
case " $* " in *" -timeout "*|*" -timeout="*) ;; *) extra="$extra -timeout 10m" ;; esac
case " $* " in *" -parallel "*|*" -parallel="*) ;; *) extra="$extra -parallel 4" ;; esac
out=$(mktemp)
trap 'rm -f "$out"' EXIT
# shellcheck disable=SC2086
GOFLAGS="${GOFLAGS:--p=2}" GOMAXPROCS="${GOMAXPROCS:-4}" go test $extra "$@" 2>&1 | tee "$out"
if grep -q -e '\[no tests to run\]' -e 'testing: warning: no tests to run' "$out"; then
  echo "lane-test: the -run pattern matched no test in at least one package" >&2
  exit 3
fi
grep -q -e '^FAIL' -e '^--- FAIL' -e '^panic:' "$out" && exit 1
exit 0
