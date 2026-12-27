"""몸체 표면 압력으로 부위별 압력 저항 기여를 계산(앞면·윗면+옆면·뒤 경사면·뒷면(base)). 실험 분해(Ahmed 1984)와 비교용.
사용: python drag_breakdown.py <case 폴더>   (VTK/ahmed/ahmed_*.vtk 필요). 점성 저항 = 전체 Cd − 압력 합."""
import sys
from pathlib import Path
import numpy as np
import pyvista as pv

case = Path(sys.argv[1])
b = pv.read(sorted((case / "VTK" / "ahmed").glob("ahmed_*.vtk"))[-1])
b = b.compute_normals(cell_normals=True, point_normals=False, auto_orient_normals=False, flip_normals=False)
n = b.cell_data["Normals"]
A = b.compute_cell_sizes(length=False, area=True, volume=False).cell_data["Area"]
p = b.cell_data["p"]  # 압력/밀도(m²/s²)
c = b.cell_centers().points
q = 0.5 * 40.0 ** 2
Aref = 0.056
# 법선이 몸체 안쪽을 향하는지 확인(바깥 방향이면 부호 반대)
cog = np.array([0.52, 0.0, 0.19])
sign = 1.0 if np.mean(np.einsum("ij,ij->i", n, c - cog)) < 0 else -1.0  # 안쪽 법선이어야 F = p*S
Fx = sign * p * n[:, 0] * A
x = c[:, 0]
slant = (x > 0.822) & (x < 1.0439) & (n[:, 2] * sign * -1 > 0.2)  # 윗면이 아닌 경사면(법선 z 성분 큼, x 뒤쪽)
front = x < 0.12
base = (x > 1.0435)
rest = ~(slant | front | base)
for name, m in (("앞면(둥근 코)", front), ("윗면·옆면·밑면", rest), ("뒤 경사면", slant), ("뒷면(base)", base)):
    print(f"{name:12s} Cd_p = {Fx[m].sum() / (q * Aref):+.3f}")
print(f"압력 합       Cd_p = {Fx.sum() / (q * Aref):+.3f}")
print("누적 압력 저항(x<xc):", " ".join(f"{xc:.2f}:{Fx[x < xc].sum() / (q * Aref):+.3f}" for xc in (0.02, 0.05, 0.1, 0.15, 0.2, 0.3, 0.5, 0.8)))
