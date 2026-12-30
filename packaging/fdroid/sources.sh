#!/usr/bin/env bash
# The C libraries of lxml and Pillow from their git repositories, not their release
# archives (S101, step 3; ADR-0018): F-Droid builds from the source repositories it
# declares (srclibs, already cloned in <srclibs>). Each one's build scripts are
# generated (autoreconf, as a release archive ships them; freetype's own autogen.sh,
# which writes its configure.ac first), and the tree packed where mobile-forge looks for
# its download: mobile-forge builds from it instead of downloading. The recipes' patches
# are dropped: they only teach config.sub iOS's names, and do not apply to the config.sub
# autoreconf installs.
#
# Usage: sources.sh <srclibs folder> <mobile-forge folder>
set -euo pipefail
srclibs=$1
forge=$2
work=$(mktemp -d)
mkdir -p "$forge/downloads"
: > "$forge/downloads/from-git.sha256"

# srclib | mobile-forge recipe | archive the recipe downloads | its top folder | prepare
libraries=(
  "libxml2|flet-libxml2|libxml2-2.15.4.tar.xz|libxml2-2.15.4|autoreconf -fi"
  "libxslt|flet-libxslt|libxslt-1.1.45.tar.xz|libxslt-1.1.45|autoreconf -fi"
  "libjpeg-turbo|flet-libjpeg|libjpeg-turbo-3.2.1.tar.gz|libjpeg-turbo-3.2.1|true"
  "freetype|flet-libfreetype|freetype-2.15.0.tar.gz|freetype-2.15.0|./autogen.sh"
  "libwebp|flet-libwebp|libwebp-1.6.0.tar.gz|libwebp-1.6.0|autoreconf -fi"
  "libtiff|flet-libtiff|tiff-4.7.2.tar.gz|tiff-4.7.2|autoreconf -fi"
)

for line in "${libraries[@]}"; do
  IFS='|' read -r srclib recipe archive folder prepare <<< "$line"
  meta="$forge/recipes/$recipe/meta.yaml"
  version=${folder##*-}
  # the archive must be the recipe's: same version, same name
  grep -q "version = \"$version\"" "$meta" || { echo "$recipe is not at $version" >&2; exit 1; }
  grep -q "${archive%%-[0-9]*}-" "$meta" || { echo "$recipe downloads no $archive" >&2; exit 1; }
  echo "== $recipe: $srclib, $prepare"
  cp -a "$srclibs/$srclib" "$work/$folder"
  (cd "$work/$folder" && NOCONFIGURE=1 $prepare)
  tar -C "$work" --exclude=.git -czf "$forge/downloads/$archive" "$folder"
  (cd "$forge/downloads" && sha256sum "$archive") >> "$forge/downloads/from-git.sha256"
  python3 - "$meta" <<'PY'
import re, sys
path = sys.argv[1]
text = open(path).read()
open(path, "w").write(re.sub(r"(?m)^patches:\n(?:[ \t]+.*\n|\n)*", "", text))
PY
  ! grep -q "^patches:" "$meta"
done
rm -rf "$work"
