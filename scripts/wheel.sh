#!/bin/bash
# Build and test one Python wheel on the current machine.
# usage: wheel.sh fast|static|macos-arm64|macos-x64|windows
# A failure's last lines become a GitHub annotation, readable without the log.
kind=$1
log=$(mktemp)
run() {
  echo "+ $*"
  for try in 1 2 3; do
    "$@" >"$log" 2>&1 && { tail -n 5 "$log"; return; }
  done
  cat "$log"
  text=$(tail -n 25 "$log" | tail -c 3000 | sed 's/%/%25/g' | tr -d '\r' | awk '{ printf "%s%%0A", $0 }')
  echo "::error title=$kind::$* failed%0A$text"
  exit 1
}
out="$PWD/bloodgraph-$kind"
arch=$(uname -m)
# blood builds for macOS 15 by default and cannot go below 14.4
case "$kind" in
  fast) tag="manylinux_2_34_$arch"; run bash scripts/portable_build.sh "$out" ;;
  static)
    tag="manylinux_2_17_$arch.manylinux2014_$arch.musllinux_1_1_$arch"
    run blood build bloodgraph.main --target "$arch-unknown-linux-musl" -o "$out" ;;
  macos-arm64) tag=macosx_15_0_arm64; run blood build bloodgraph.main --target macos-arm64 -o "$out" ;;
  macos-x64) tag=macosx_15_0_x86_64; run blood build bloodgraph.main --target macos-x64 -o "$out" ;;
  windows) tag=win_amd64; out="$out.exe"; run blood build bloodgraph.main -o "$out" ;;
esac
if [ "$(uname)" = Darwin ]; then
  # the wheel must not promise an older macOS than the binary runs on
  needs=$(otool -l "$out" | awk '$1 == "minos" { print $2; exit }')
  says=$(echo "$tag" | awk -F_ '{ print $2 "." $3 }')
  echo "binary needs macOS $needs, wheel says $says"
  if [ -z "$needs" ] || [ "$(printf '%s\n' "$needs" "$says" | sort -V | tail -1)" != "$says" ]; then
    echo "::error title=$kind::binary needs macOS $needs, wheel says $says"
    exit 1
  fi
fi
export BLOODGRAPH_BIN="$out" BLOODGRAPH_TAG="$tag"
command -v cygpath >/dev/null && BLOODGRAPH_BIN=$(cygpath -w "$out")
py=("$(command -v python || command -v python3)")
# a universal Python on an ARM Mac has to be told to run as Intel
[ "$kind" = macos-x64 ] && [ "$arch" = arm64 ] && py=(arch -x86_64 "${py[@]}")
rm -rf python/build python/dist
run "${py[@]}" -m pip install build pytest networkx numpy scipy igraph
run "${py[@]}" -m build --wheel python
run "${py[@]}" -m pip install --force-reinstall --no-deps python/dist/*.whl
cd python/tests
run "${py[@]}" -m pytest -q --tb=short .
cd ../..
case "$kind" in
  windows) ;;
  *) BG="$out" run "${py[@]}" bench/verify.py --graphs 12 ;;
esac
