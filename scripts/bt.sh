#!/bin/bash
# Retry wrapper: Blood 0.0.23's compiler intermittently traps during query
# compilation (integer_overflow in query.recorder/wave). Retrying completes.
export PATH="$HOME/.blood/bin:$PATH"
for i in 1 2 3 4 5 6 7 8; do
  out=$("$@" 2>&1)
  if ! echo "$out" | grep -q 'blood trap: integer_overflow'; then
    printf '%s\n' "$out"
    exit 0
  fi
done
printf '%s\n' "$out"
exit 1
