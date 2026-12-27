#!/bin/bash
# 사용: run_variant.sh <이름> <make_case 옵션...>  → runs/<이름>/ 에 케이스를 만들고 Docker 에서 돌린다
set -e
cd "$(dirname "$0")"
name=$1; shift
mkdir -p runs
../.venv/bin/python scripts/make_case.py runs/$name "$@"
s=$(date +%s)
docker run --rm --entrypoint bash -v "$PWD/runs/$name":/case -w /case openfoam/openfoam11-paraview510 -c './Allrun' > runs/$name/docker.out 2>&1 || echo FAILED >> runs/$name/docker.out
echo "$name wall $(( $(date +%s)-s )) s" > runs/$name/wall.txt
