# shellcheck shell=sh
# Source from a lane shell. Override any variable before sourcing.
: "${ZIG_DIR:=$HOME/.local/share/kigumi/zig/0.17.0}"
: "${SCRATCH:=${TMPDIR:-/tmp}/kigumi-lane-${KEY:-default}}"
export PATH="$ZIG_DIR:$PATH"
export GOFLAGS="${GOFLAGS:--p=2}" GOMAXPROCS="${GOMAXPROCS:-4}"
export GOCACHE="${GOCACHE:-$SCRATCH/gocache}" GOTMPDIR="${GOTMPDIR:-$SCRATCH/gotmp}" ZIG_GLOBAL_CACHE_DIR="${ZIG_GLOBAL_CACHE_DIR:-$SCRATCH/zigcache}"
mkdir -p "$GOCACHE" "$GOTMPDIR" "$ZIG_GLOBAL_CACHE_DIR"
