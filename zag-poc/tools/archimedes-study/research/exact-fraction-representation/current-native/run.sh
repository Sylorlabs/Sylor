#!/usr/bin/env bash
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
compiler="$(realpath "$1")"
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT
for d in "$here"/*; do
    [ -d "$d" ] || continue
    name="$(basename "$d")"
    mkdir "$tmp/$name"
    cp "$d/main.syl" "$d/sylor.mod" "$tmp/$name/"
    (
      cd "$tmp/$name"
      set +e
      timeout 15s "$compiler" main.syl -o base.elf --no-foreground-cache --no-zagd > base.log 2>&1
      rc=$?
      echo "$name compile=$rc"
      if [ "$rc" -eq 0 ]; then
        timeout 10s ./base.elf
        echo "run=$?"
      else
        head -5 base.log
      fi
    )
done
