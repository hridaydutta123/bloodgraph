#!/bin/bash
# Release build that runs on glibc 2.34+ (Ubuntu 22.04, Debian 12, RHEL 9).
# blood links with packed relative relocations, which need glibc 2.36 to load;
# this puts a linker in front that turns them off again.
# usage: portable_build.sh OUT
set -eu
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
# blood picks clang or any clang-N, takes the ld.lld it names or the one beside
# it, and runs that directly. So stand in for every version installed.
for name in clang $(seq -f 'clang-%g' 14 40); do
  clang=$(command -v "$name") || continue
  lld=$("$clang" -print-prog-name=ld.lld)
  mkdir "$dir/$name.d"
  cat > "$dir/$name.d/ld.lld" <<EOF
#!/bin/sh
exec "$lld" "\$@" -z nopack-relative-relocs
EOF
  cat > "$dir/$name" <<EOF
#!/bin/sh
for a in "\$@"; do
  if [ "\$a" = -print-prog-name=ld.lld ]; then echo "$dir/$name.d/ld.lld"; exit; fi
done
exec "$clang" "\$@"
EOF
  chmod +x "$dir/$name" "$dir/$name.d/ld.lld"
  [ -e "$dir/ld.lld" ] || cp "$dir/$name.d/ld.lld" "$dir/ld.lld"
done
rm -f "$1"
PATH="$dir:$PATH" blood build -o "$1"
if readelf -V "$1" | grep -q DT_RELR; then
  echo "portable_build: $1 still needs glibc 2.36" >&2
  exit 1
fi
