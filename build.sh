#!/usr/bin/env bash
# POForge 一键打包脚本：自测 + 构建分发包（sdist + wheel）
set -euo pipefail
cd "$(dirname "$0")"

echo "==> [1/3] Running unit tests"
python3.11 -m unittest discover -s tests -v

echo "==> [2/3] Building distributions"
python3.11 -m pip install --quiet build 2>/dev/null || true
python3.11 -m build --sdist --wheel --outdir dist

echo "==> [3/3] Verifying artifacts"
ls -lh dist/
echo "Build complete."
