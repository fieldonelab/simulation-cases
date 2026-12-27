"""OpenFOAM 결과(foamToVTK)를 그림 3장으로: 표면 압력계수, 대칭면 속도, 유선. pyvista(VTK) 사용.
실행: python render_ahmed.py <case 폴더> <출력 폴더>
"""
import sys
from pathlib import Path

import numpy as np
import pyvista as pv
from matplotlib.colors import LinearSegmentedColormap

case, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
pv.OFF_SCREEN = True
U_INF = 40.0
Q = 0.5 * U_INF ** 2  # 압력은 밀도로 나눈 값(m²/s²) → Cp = p / (U²/2)

vtk = case / "VTK"
internal = pv.read(sorted(vtk.glob("case_*.vtk"))[-1])
body = pv.read(sorted((vtk / "ahmed").glob("ahmed_*.vtk"))[-1])
body = body.cell_data_to_point_data() if "p" in body.cell_data and "p" not in body.point_data else body
body["Cp"] = body.point_data["p"] / Q
internal["Umag"] = np.linalg.norm(internal.point_data["U"], axis=1)

cmap_p = LinearSegmentedColormap.from_list("fol_p", ["#e07b00", "#f6d58a", "#eef3f8", "#7aa7d1", "#17335a"][::-1])
cmap_w = LinearSegmentedColormap.from_list("fol_w", ["#17335a", "#3d6fa5", "#9ec3e0", "#e6eef6"])
cmap_u = LinearSegmentedColormap.from_list("fol_u", ["#1b2a49", "#3d6fa5", "#a9cbe3", "#f6d58a", "#e07b00"])
BAR = dict(vertical=False, width=0.5, height=0.05, position_x=0.25, position_y=0.02, n_labels=5, title=" ",
           label_font_size=22, color="#17335a", fmt="%.2f")


def plotter(title):
    pl = pv.Plotter(off_screen=True, window_size=(1600, 900))
    pl.set_background("white")
    pl.add_text(title, position=(30, 850), font_size=15, color="#17335a", font="arial")
    return pl


def ground(pl):
    g = pv.Plane(center=(1.2, 0.0, 0.0), direction=(0, 0, 1), i_size=3.6, j_size=1.6)
    pl.add_mesh(g, color="#f3f5f8", opacity=1.0, lighting=False)


# 1) 표면 압력계수 (앞·위 비스듬히)
pl = plotter("Surface pressure coefficient Cp (both halves shown; calculated on half the body)")
ground(pl)
pl.add_mesh(body, scalars="Cp", cmap=cmap_p, clim=(-1.0, 1.0), smooth_shading=True, scalar_bar_args=BAR, ambient=0.4, diffuse=0.6, specular=0.05)
mirror = body.reflect((0, 1, 0))
pl.add_mesh(mirror, scalars="Cp", cmap=cmap_p, clim=(-1.0, 1.0), smooth_shading=True, show_scalar_bar=False, ambient=0.4, diffuse=0.6, specular=0.05)
pl.camera_position = [(-1.2, -1.5, 0.95), (0.52, 0.0, 0.18), (0, 0, 1)]
pl.camera.zoom(1.25)
pl.screenshot(str(out / "ahmed_surface_pressure.png"))
pl.close()

# 2) 대칭면(y=0) 속도 크기
sl = internal.slice(normal=(0, 1, 0), origin=(0, 0.003, 0))
pl = plotter("Velocity magnitude on the symmetry plane (m/s), inflow 40 m/s")
sl = sl.clip_box(bounds=(-0.3, 1.9, -1, 1, 0.0, 0.58), invert=False)
pl.add_mesh(sl, scalars="Umag", cmap=cmap_w, clim=(0, 50), scalar_bar_args={**BAR, "fmt": "%.0f"})
pl.add_mesh(body.slice(normal=(0, 1, 0), origin=(0, 0.003, 0)), color="#444444", line_width=2)
pl.camera_position = [(0.78, -4.0, 0.31), (0.78, 0.0, 0.31), (0, 0, 1)]
pl.camera.zoom(2.0)
pl.screenshot(str(out / "ahmed_symmetry_velocity.png"))
pl.close()

# 3) 유선: 앞쪽 가로선에서 출발, 속도로 색칠
ys = np.array([0.04, 0.12, 0.19])
zs = np.array([0.08, 0.17, 0.26, 0.35])
pts = np.array([(-0.4, y, z) for y in ys for z in zs])
st = internal.streamlines_from_source(pv.PolyData(pts), vectors="U", integration_direction="forward",
                                      max_length=4.0, initial_step_length=0.002, max_steps=4000)
# 뒤쪽 경사면 뒤 후류 안에서 출발(양방향)하는 유선: 되돌아 감기는 흐름을 보여 줌
wpts = np.array([(1.08, y, z) for y in (0.03, 0.10, 0.16) for z in (0.12, 0.2, 0.28)])
sw = internal.streamlines_from_source(pv.PolyData(wpts), vectors="U", integration_direction="both",
                                      max_length=1.5, initial_step_length=0.002, max_steps=3000)
st = st.merge(sw)
stm = st.reflect((0, 1, 0))
pl = plotter("Streamlines colored by speed (m/s)")
ground(pl)
pl.add_mesh(body, color="#c9d3df", smooth_shading=True, ambient=0.4)
pl.add_mesh(mirror, color="#c9d3df", smooth_shading=True, ambient=0.4)
for s in (st, stm):
    pl.add_mesh(s.tube(radius=0.004), scalars="Umag" if "Umag" in s.point_data else None, cmap=cmap_u, clim=(0, 55),
                show_scalar_bar=(s is st), scalar_bar_args={**BAR, "fmt": "%.0f"})
pl.camera_position = [(2.9, -2.1, 1.0), (0.9, 0.0, 0.17), (0, 0, 1)]
pl.camera.zoom(1.25)
pl.screenshot(str(out / "ahmed_streamlines.png"))
pl.close()
print("done", st.n_lines if hasattr(st, "n_lines") else "")
