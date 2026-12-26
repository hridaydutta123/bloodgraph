#!/bin/sh
# Build and install bloodgraph from source. Requires the Blood toolchain
# (https://blood-lang.org) and Clang 16+.
set -eu
cd "$(dirname "$0")/.."
blood build
bin="$PWD/bloodgraph"
for name in bloodgraph bgraph; do
  dest="/usr/local/bin/$name"
  if [ -w /usr/local/bin ]; then
    ln -sf "$bin" "$dest"
  else
    sudo ln -sf "$bin" "$dest"
  fi
  echo "installed $dest -> $bin"
done
echo "note: the spec's 'bg' alias is intentionally omitted (bash job-control builtin)."
