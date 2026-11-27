#!/bin/sh
# Fetches godot-cpp (Godot's C++ bindings for GDExtensions, MIT license) into ./godot-cpp, at the
# exact commit the committed libraries were built with. godot-cpp is not committed here: it is
# large, and only needed to rebuild the extension.
set -eu
cd "$(dirname "$0")"
commit=c83a65144f01ad65b4fbbca76f1a4108d2fca1f2
if [ -d godot-cpp/.git ] && [ "$(git -C godot-cpp rev-parse HEAD)" = "$commit" ]; then
	echo "godot-cpp is already at $commit"
	exit 0
fi
rm -rf godot-cpp
git init -q godot-cpp
git -C godot-cpp remote add origin https://github.com/godotengine/godot-cpp.git
git -C godot-cpp fetch -q --depth 1 origin "$commit"
git -C godot-cpp checkout -q FETCH_HEAD
echo "godot-cpp $commit fetched"
