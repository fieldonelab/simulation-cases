#!/bin/bash
# CalculiX 결과(.frd) → ParaView/pyvista 가 읽는 .vtu
cd "$(dirname "$0")/../case" && ../../.venv/bin/ccx2paraview bracket.frd vtu
