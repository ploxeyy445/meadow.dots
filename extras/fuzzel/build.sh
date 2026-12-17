#!/usr/bin/env bash
set -eu
here=$(cd "$(dirname "$0")" && pwd)
src=$(mktemp -d)
trap 'rm -rf "$src"' EXIT
git clone --no-checkout https://codeberg.org/dnkl/fuzzel.git "$src"
cd "$src"
git checkout --detach 6b2a5bb1b05dc479e33a8afea47d5f03a07dbdc9
git apply "$here/waycat.patch"
meson setup build --wrap-mode=nodownload -Denable-cairo=disabled -Dsvg-backend=resvg --buildtype=release
ninja -C build fuzzel
build/fuzzel --check-config
dest="$HOME/.local/bin/fuzzel-waycat"
mkdir -p "$(dirname "$dest")"
if [[ -e "$dest" ]]; then cp -p "$dest" "$dest.bak.$(date +%s)"; fi
install -m755 build/fuzzel "$dest"
