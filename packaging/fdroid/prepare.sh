#!/bin/sh
# The F-Droid build of Escale (S101, ADR-0018): the Android app without the camera's
# barcode reader, whose zbar F-Droid would have to build from source. Without pyzbar
# Escale offers no "Scan" (S026b's `zbar_reader` finds none), as on a desktop.
set -eu
here=$(dirname "$0")
android="$here/../android/pyproject.toml"
sed -i 's/^dependencies = \["escale-core", "escale-flet", "pyzbar>=0.1.9"\]$/dependencies = ["escale-core", "escale-flet"]/' "$android"
grep -q '^dependencies = \["escale-core", "escale-flet"\]$' "$android" || {
  echo "prepare.sh: packaging/android/pyproject.toml's dependencies have changed" >&2
  exit 1
}
