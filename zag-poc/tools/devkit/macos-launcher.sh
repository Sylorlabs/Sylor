#!/bin/sh
# archimedes-macos-arm64 discovers std beside its absolute invocation path.
launcher=$0
case "$launcher" in
    */*) ;;
    *) launcher=$(command -v "$launcher") || exit 127 ;;
esac
kit=$(CDPATH= cd -P "${launcher%/*}" && pwd -P) || exit 1
exec "$kit/archimedes-macos-arm64" "$@"
