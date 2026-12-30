#!/bin/bash
# Release build that runs on glibc 2.34+ (Ubuntu 22.04, Debian 12, RHEL 9).
# blood links with packed relative relocations, which need glibc 2.36 to load;
# this puts a linker in front that turns them off again.
# usage: portable_build.sh OUT
set -eu
clang=$(command -v clang)
lld=$(clang -print-prog-name=ld.lld)
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
# blood picks clang or clang-N, takes the ld.lld it names or the one beside it,
# and runs that directly
cat > "$dir/clang" <<EOF
#!/bin/sh
for a in "\$@"; do
  if [ "\$a" = -print-prog-name=ld.lld ]; then echo "$dir/ld.lld"; exit; fi
done
exec "$clang" "\$@"
EOF
cat > "$dir/ld.lld" <<EOF
#!/bin/sh
exec "$lld" "\$@" -z nopack-relative-relocs
EOF
chmod +x "$dir/clang" "$dir/ld.lld"
major=$("$clang" -dumpversion | cut -d. -f1)
cp "$dir/clang" "$dir/clang-$major"
rm -f "$1"
PATH="$dir:$PATH" blood build -o "$1"
if readelf -V "$1" | grep -q DT_RELR; then
  echo "portable_build: $1 still needs glibc 2.36" >&2
  exit 1
fi
