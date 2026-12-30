#!/usr/bin/env bash
# Escale's F-Droid build (S101, ADR-0018), run by the fdroiddata recipe and by the CI's
# trial alike, from Escale's checkout: Flet's "Publishing to F-Droid" recipe (CPython and
# Flet's bridge from source, Flet's index off), lxml and Pillow with their C libraries
# built from source by Flet's mobile-forge recipes, and Escale without the camera's
# reader.
#
# Usage: build.sh <srclibs folder> <version name> <version code>
# <srclibs folder> holds the checkouts named in srclibs.txt; NDK is the NDK's path.
set -euo pipefail
srclibs=$(realpath "$1")
version=$2
code=$3
abi=${ABI:-arm64-v8a}
: "${NDK:?set NDK to the path of the NDK}"
here=$(pwd)

python3 -m venv .tools
flet=$(sed -n '/^name = "flet"$/{n;s/^version = "\(.*\)"$/\1/p}' uv.lock)  # the app's Flet
[ -n "$flet" ]
.tools/bin/pip install --quiet "flet-cli==$flet" uv
versions=$(.tools/bin/flet --version --json)
echo "$versions"

git -C "$srclibs/flutter" checkout --quiet -f "$(echo "$versions" | jq -r .flutter)"
git -C "$srclibs/python-build" checkout --quiet -f "$(echo "$versions" | jq -r .python_build)"
manifest=$srclibs/python-build/manifest.json
git -C "$srclibs/dart-bridge" checkout --quiet -f "v$(jq -r .dart_bridge_version "$manifest")"
python=$(jq -r '.pythons[.default_python_version].full_version' "$manifest")

echo "== CPython $python for $abi, from source"
NDK_HOME="$NDK" DEPS_SRC="$srclibs/cpython-android-source-deps" \
  "$srclibs/python-build/android/build-from-source.sh" "$python" "$abi"
echo "== Flet's bridge, from source"
NDK_HOME="$NDK" "$srclibs/dart-bridge/android/build.sh" \
  "$srclibs/python-build/android/install/android/$abi/python-$python" "$abi" \
  "$srclibs/dart-bridge/dist"

echo "== lxml and Pillow, with their C libraries from git"
forge=$srclibs/mobile-forge
sed -i '/"--extra-index-url", "https:\/\/pypi.flet.dev"/d' "$forge/src/forge/cross.py"
! grep -n "pypi.flet.dev" "$forge/src/forge/cross.py"
"$here/packaging/fdroid/sources.sh" "$srclibs" "$forge"
(
  cd "$forge"
  export MOBILE_FORGE_ANDROID_SUPPORT_PATH="$srclibs/python-build/android"
  export ANDROID_ABIS="$abi" NDK_HOME="$NDK"
  export PATH="$here/.tools/bin:$PATH"  # uv, for mobile-forge
  set +u  # setup.sh reads unset variables
  # shellcheck disable=SC1091
  source ./setup.sh "${python%.*}" android
  set -u
  command -v forge
  for package in flet-libxml2 flet-libxslt lxml flet-libjpeg flet-libfreetype \
      flet-libwebp flet-libtiff pillow; do
    forge "android:$abi" "$package" || { tail -80 errors/* || true; exit 1; }
  done
  ls -l dist
  (cd downloads && sha256sum -c from-git.sha256)  # none downloaded again
)

echo "== Escale"
"$here/packaging/fdroid/prepare.sh"
export SERIOUS_PYTHON_BUILD_DIST="$srclibs/python-build/android/dist"
export SERIOUS_PYTHON_DART_BRIDGE_DIST="$srclibs/dart-bridge/dist"
export SERIOUS_PYTHON_HOST_PYTHON="$srclibs/python-build/android/build/hostpython-$python/bin/python"
export SERIOUS_PYTHON_MOBILE_INDEX_URL=
export FLET_PYTHON_BUILD_MANIFEST="$manifest"
export MSGPACK_PUREPYTHON=1
export PIP_FIND_LINKS="$forge/dist"
export PUB_CACHE="$here/.pub-cache"
export PATH="$srclibs/flutter/bin:$PATH"
export ANDROID_NDK_ROOT="$NDK"
flutter config --no-analytics
.tools/bin/flet build apk packaging/android --yes --no-rich-output --verbose \
  --arch "$abi" --source-packages msgpack pyyaml \
  --build-number "$code" --build-version "$version" --output build/apk
