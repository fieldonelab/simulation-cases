#!/bin/bash
# 처음부터 다시 돌리기(최종 설정 = 격자 3단계 중 3단계): 형상(STL) → OpenFOAM 격자·계산(Docker) → 그림.
# 필요: Docker Desktop(메모리 8 GB), ../.venv (gmsh, pyvista, numpy, matplotlib). 약 25분(Apple Silicon Mac, Docker amd64 에뮬레이션).
# 다른 단계: LEVEL=coarse|medium|fine (기본 fine)
set -e
cd "$(dirname "$0")"
PY=../.venv/bin/python
mkdir -p stl_r4
$PY scripts/make_geometry.py stl_r4/ahmed.stl 0.008
sed -i '' '1s/.*/solid ahmed/; $s/.*/endsolid ahmed/' stl_r4/ahmed.stl
case "${LEVEL:-fine}" in
  coarse) OPT="--level 3 --wake 2 --layers 4" ;;
  medium) OPT="--level 4 --wake 2 --layers 5" ;;
  fine)   OPT='--level 4 --wake 3 --layers 5 --wakemax "1.45 0.26 0.38"' ;;
esac
name=final_${LEVEL:-fine}
rm -rf runs/$name
eval ./run_variant.sh $name --domain big --ground fixed --kw upwind --wf spalding --model realizableKE --iters 2000 --np 12 --stl "$PWD/stl_r4/ahmed.stl" $OPT
$PY scripts/summarize.py runs/$name
$PY scripts/render_ahmed.py runs/$name results
