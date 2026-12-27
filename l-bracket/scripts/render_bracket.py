"""CalculiX 결과(bracket.frd)를 읽어 변위·폰미제스 응력 그림 2장을 만든다. (ccx2paraview 가 새 numpy 에서 멈춰 직접 읽음)
실행: python render_bracket.py <case 폴더> <출력 폴더>
"""
import re
import sys
from pathlib import Path

import numpy as np
import pyvista as pv
from matplotlib.colors import LinearSegmentedColormap

case, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
pv.OFF_SCREEN = True

# --- 입력(.inp): 절점·요소
nodes, elems, mode = {}, [], None
for line in (case / "bracket.inp").read_text().splitlines():
    if line.startswith("*"):
        mode = "N" if line.startswith("*NODE,") else "E" if line.startswith("*ELEMENT") else None
        continue
    if mode == "N":
        t = line.split(",")
        nodes[int(t[0])] = [float(v) for v in t[1:4]]
    elif mode == "E":
        elems.append([int(v) for v in line.split(",")[1:]])
ids = sorted(nodes)
idx = {n: i for i, n in enumerate(ids)}
pts = np.array([nodes[n] for n in ids])
cells = np.array([[10] + [idx[n] for n in e] for e in elems]).ravel()
grid = pv.UnstructuredGrid(cells, np.full(len(elems), 24), pts)  # 24 = 2차 사면체

# --- 결과(.frd): 절점 변위(DISP)·응력(STRESS)
res, name = {}, None
for line in (case / "bracket.frd").read_text().splitlines():
    if line.startswith(" -4"):
        name = line.split()[1]
        res[name] = {}
    elif line.startswith(" -1") and name in ("DISP", "STRESS"):
        node = int(line[3:13])
        vals = [float(line[13 + 12 * k:25 + 12 * k]) for k in range((len(line) - 13) // 12)]
        res[name][node] = vals[:6]
    elif line.startswith(" -3"):
        name = None
U = np.array([res["DISP"][n][:3] for n in ids])
S = np.array([res["STRESS"][n] for n in ids])  # SXX SYY SZZ SXY SYZ SZX
sx, sy, sz, sxy, syz, szx = S.T
vm = np.sqrt(0.5 * ((sx - sy) ** 2 + (sy - sz) ** 2 + (sz - sx) ** 2) + 3 * (sxy ** 2 + syz ** 2 + szx ** 2))
grid.point_data["U"] = U
grid.point_data["변위 (mm)"] = np.linalg.norm(U, axis=1)
grid.point_data["폰미제스 응력 (MPa)"] = vm
print(f"최대 변위 {np.linalg.norm(U, axis=1).max():.4f} mm, 최대 폰미제스 {vm.max():.1f} MPa (절점값, 하중·구속 면 근처 특이점 포함)")

cmap = LinearSegmentedColormap.from_list("fol", ["#1b2a49", "#3d6fa5", "#a9cbe3", "#f6d58a", "#e07b00"])
surf = grid.extract_surface(algorithm="dataset_surface", nonlinear_subdivision=2)
SCALE = 1.0 / max(np.linalg.norm(U, axis=1).max(), 1e-12) * 3.0  # 눈에 보이게 최대 3 mm 만큼 보이도록 과장


def shot(scalars, title, fname, deform, clim=None):
    pl = pv.Plotter(off_screen=True, window_size=(1600, 1200))
    pl.set_background("white")
    m = surf.copy()
    if deform:
        m.points = m.points + m.point_data["U"] * SCALE
    pl.add_mesh(m, scalars=scalars, cmap=cmap, clim=clim, smooth_shading=True, show_edges=False, ambient=0.35, diffuse=0.7, specular=0.1,
                scalar_bar_args=dict(title=" ", vertical=False, width=0.5, height=0.05, position_x=0.25, position_y=0.02, n_labels=5,
                                     title_font_size=24, shadow=False, label_font_size=22, color="#17335a", fmt="%.3g"))
    pl.camera_position = [(170, -150, 110), (30, 30, 30), (0, 0, 1)]
    pl.add_text(title, position=(400, 100), font_size=15, color="#17335a", font="arial")
    pl.camera.zoom(0.85)
    pl.camera.focal_point = (35, 30, 20)
    pl.screenshot(str(out / fname))
    pl.close()


shot("변위 (mm)", "Displacement (mm), exaggerated view", "bracket_displacement.png", True)
shot("폰미제스 응력 (MPa)", "von Mises stress (MPa), color scale capped at 100", "bracket_vonmises.png", False, clim=(0, 100))
