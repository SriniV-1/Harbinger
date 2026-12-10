#!/usr/bin/env bash
# Build the C++ engine into foresight/code/_engine*.so.
# Downloads the tree-sitter runtime and grammar sources (sdists, MIT licensed)
# matching the installed Python packages, so nothing large is vendored in git.
set -euo pipefail
cd "$(dirname "$0")"
PY=${PYTHON:-python}
work=build
mkdir -p "$work"
ver() { $PY -c "import importlib.metadata as m; print(m.version('$1'))"; }
if [ ! -d "$work/src" ]; then
  $PY -m pip download -q --no-binary :all: --no-deps -d "$work/dl" \
    "tree-sitter==$(ver tree-sitter)" "tree-sitter-c==$(ver tree-sitter-c)" "tree-sitter-cpp==$(ver tree-sitter-cpp)"
  mkdir -p "$work/src"
  for f in "$work"/dl/*.tar.gz; do tar xzf "$f" -C "$work/src"; done
fi
TS=$(echo "$work"/src/tree_sitter-*/tree_sitter/core/lib)
C=$(echo "$work"/src/tree_sitter_c-*/src)
CPP=$(echo "$work"/src/tree_sitter_cpp-*/src)
# The tree-sitter-cpp sdist ships parser.c without the matching (older ABI)
# tree_sitter/parser.h header; fetch it from the grammar's tagged source.
if [ ! -f "$CPP/tree_sitter/parser.h" ]; then
  tmp="$work/cpp-headers"
  rm -rf "$tmp"
  git clone -q --depth 1 --branch "v$(ver tree-sitter-cpp)" --filter=blob:none --sparse \
    https://github.com/tree-sitter/tree-sitter-cpp "$tmp" 2>/dev/null
  git -C "$tmp" sparse-checkout set src/tree_sitter >/dev/null
  cp -r "$tmp/src/tree_sitter" "$CPP/"
fi
CFLAGS="-O2 -fPIC -std=c11 -D_DEFAULT_SOURCE"
gcc $CFLAGS -I"$TS/include" -I"$TS/src" -c "$TS/src/lib.c" -o "$work/lib.o"
gcc $CFLAGS -I"$C" -c "$C/parser.c" -o "$work/c_parser.o"
gcc $CFLAGS -I"$CPP" -c "$CPP/parser.c" -o "$work/cpp_parser.o"
gcc $CFLAGS -I"$CPP" -c "$CPP/scanner.c" -o "$work/cpp_scanner.o"
EXT=$($PY -c "import sysconfig; print(sysconfig.get_config_var('EXT_SUFFIX'))")
g++ -O2 -fPIC -std=c++17 -shared $($PY -m pybind11 --includes) -I"$TS/include" engine.cpp \
  "$work/lib.o" "$work/c_parser.o" "$work/cpp_parser.o" "$work/cpp_scanner.o" \
  -o "../foresight/code/_engine$EXT"
echo "built foresight/code/_engine$EXT"
