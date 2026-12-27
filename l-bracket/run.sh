#!/bin/bash
# 처음부터 다시 돌리기: 형상·격자 → CalculiX → 그림. 필요: Docker, ../.venv (gmsh, pyvista, numpy, matplotlib)
set -e
cd "$(dirname "$0")"
PY=../.venv/bin/python
[ -n "$(docker images -q fol-ccx)" ] || docker build -t fol-ccx docker
rm -rf case results && mkdir -p case results
$PY scripts/make_bracket.py case
( cd case && docker run --rm -v "$PWD":/w -w /w fol-ccx ccx bracket > log.ccx 2>&1 )
$PY scripts/render_bracket.py case results
