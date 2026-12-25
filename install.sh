#!/bin/sh
# Install a compiled copy of this checkout below PREFIX (default ~/.local), or
# replace the installed one in one step. A selector open right now changes over.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
prefix=${PREFIX:-$HOME/.local}
mkdir -p "$prefix/lib" "$prefix/bin"
prefix=$(cd "$prefix" && pwd)
home=$prefix/lib/cbshot
mark=.cbshot-install                # only what this script made is ever replaced
if [ -L "$home" ] || { [ -e "$home" ] && [ ! -f "$home/$mark" ]; }; then
    echo "install.sh: $home was not made by this script; move it away first" >&2; exit 1
fi
if [ -e "$prefix/bin/cbshot" ] && [ ! -L "$prefix/bin/cbshot" ]; then
    echo "install.sh: $prefix/bin/cbshot is not a link; move it away first" >&2; exit 1
fi
cbang=$(command -v "${CBANG:-cbang}") || { echo "install.sh: no cbang on the PATH" >&2; exit 1; }

# Complete and compiled before it takes its place. It has its own cbang, so
# neither this checkout nor the compiler's can break the shortcut.
next=$(mktemp -d "$prefix/lib/.cbshot.XXXXXX")
trap 'rm -rf "$next" "$next.link"' EXIT
cp -R "$here/changeable" "$here/cbshot" "$next/"
cp -L "$cbang" "$next/cbang"
: > "$next/$mark"
chmod 755 "$next" "$next/cbshot" "$next/cbang"
"$next/cbang" build "$next"

if [ -e "$home" ]; then mv -T --exchange "$next" "$home"; else mv -T "$next" "$home"; fi
ln -s "$home/cbshot" "$next.link"
mv -Tf "$next.link" "$prefix/bin/cbshot"

if "$home/cbang" status "$home" >/dev/null 2>&1; then
    "$home/cbang" apply "$home" || echo "install.sh: the open selector keeps its old code" >&2
fi
echo "installed $home"
