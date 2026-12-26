#!/bin/bash
# Build retry: must see "ok: built" (rejections and traps both retry)
export PATH="$HOME/.blood/bin:$PATH"
for i in $(seq 1 10); do
  out=$("$@" 2>&1)
  if echo "$out" | grep -qE 'ok: built|ok: check'; then
    printf '%s\n' "$out" | tail -2
    exit 0
  fi
done
printf '%s\n' "$out" | grep -E 'rejected|error|trap' | head -5
exit 1
