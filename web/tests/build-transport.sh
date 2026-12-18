#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")/../.." && pwd)"
OUT="${1:?usage: web/tests/build-transport.sh OUT}"
mkdir -p "$OUT/engine" "$OUT/runtime"
em++ "$HERE/web/tests/transport.cpp" -sMEMORY64=1 -pthread -O3 -sMAIN_MODULE=1 -sEXPORT_ALL=1 -sDECLARE_ASM_MODULE_EXPORTS=0 -sALLOW_MEMORY_GROWTH=1 -sPTHREAD_POOL_SIZE=2 -sPROXY_TO_PTHREAD=1 \
  -sEXPORTED_RUNTIME_METHODS=FS,ENV,HEAPU8,callMain,addRunDependency,removeRunDependency \
  -sEXIT_RUNTIME=1 -o "$OUT/engine/lean.js"
python3 "$HERE/engine/patch-web-glue.py" "$OUT/engine/lean.js"
cp "$HERE/web/runtime/lean-worker.js" "$HERE/web/runtime/ring.mjs" "$OUT/runtime/"
cp "$HERE/web/tests/transport.html" "$OUT/index.html"
printf 'Serve %s with web/serve.py and open its index.html.\n' "$OUT"
