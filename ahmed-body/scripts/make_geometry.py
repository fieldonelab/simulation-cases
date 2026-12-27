"""Ahmed body(25도 후면 경사) 반쪽 형상을 gmsh(OpenCASCADE)로 직접 만들어 STL 로 저장.
공개 벤치마크 치수(Ahmed, Ramm, Faltin 1984)를 직접 입력. 받은 CAD 파일은 쓰지 않는다. 단위 m.
간략화: 받침 다리(stilt) 4개 생략, 바닥에서 50 mm 띄운 채로 둔다. 대칭면 y=0 에서 반으로 자른 반쪽만 만든다.
실행: python make_geometry.py <출력 STL>
"""
import math
import sys

import gmsh

L, W, H, CLEAR = 1.044, 0.389, 0.288, 0.050
SLANT_L, ANGLE, R_NOSE = 0.222, 25.0, 0.100

gmsh.initialize()
gmsh.option.setNumber("General.Terminal", 0)
occ = gmsh.model.occ
body = occ.addBox(0, -W / 2, CLEAR, L, W, H)
drop = SLANT_L * math.tan(math.radians(ANGLE))
z_top = CLEAR + H
# 뒤쪽 윗면을 비스듬히 잘라낼 삼각기둥(x-z 단면을 y 방향으로 길게)
pts = [occ.addPoint(L - SLANT_L, -W, z_top, 0), occ.addPoint(L + 0.01, -W, z_top - drop - 0.01 * math.tan(math.radians(ANGLE)), 0),
       occ.addPoint(L + 0.01, -W, z_top + 0.05, 0), occ.addPoint(L - SLANT_L, -W, z_top + 0.05, 0)]
lines = [occ.addLine(pts[i], pts[(i + 1) % 4]) for i in range(4)]
wire = occ.addCurveLoop(lines)
face = occ.addPlaneSurface([wire])
wedge = occ.extrude([(2, face)], 0, 2 * W, 0)
wedge_vol = [t for d, t in wedge if d == 3][0]
occ.cut([(3, body)], [(3, wedge_vol)], removeObject=True, removeTool=True)
occ.synchronize()

# 앞쪽 모서리 4개(위, 아래, 좌, 우) 둥글리기 R=100 mm
vol = gmsh.model.getEntities(3)[0][1]
edges = []
for d, t in gmsh.model.getEntities(1):
    x0, y0, z0, x1, y1, z1 = gmsh.model.getBoundingBox(d, t)
    if x1 < 1e-6 and x0 > -1e-6:  # x=0 면의 모서리
        top = abs(z0 - z_top) < 1e-6 and abs(z1 - z_top) < 1e-6
        bottom = abs(z0 - CLEAR) < 1e-6 and abs(z1 - CLEAR) < 1e-6   # ERCOFTAC AC1-05: 곡률 중심이 앞면·위·아래·옆면에서 100 mm
        side = abs(y0 - y1) < 1e-6 and abs(abs(y0) - W / 2) < 1e-6 and abs(z1 - z0) > 0.1
        if top or side or bottom:
            edges.append(t)
assert len(edges) == 4, edges
occ.fillet([vol], edges, [R_NOSE], removeVolume=True)
occ.synchronize()
# 반쪽(y>=-0.02)만 남기기
vol = gmsh.model.getEntities(3)[0][1]
half = occ.addBox(-1, -0.02, 0, 3, 1, 1)  # 대칭면(y=0)보다 2 cm 더 넘겨 잘라 닫힌 면으로 둠
occ.intersect([(3, vol)], [(3, half)], removeObject=True, removeTool=True)
occ.synchronize()
gmsh.option.setNumber("Mesh.MeshSizeMax", float(sys.argv[2]) if len(sys.argv) > 2 else 0.012)
gmsh.option.setNumber("Mesh.MeshSizeMin", 0.002)
gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 40)  # 둥근 면(R=100)을 잘게 쪼개 코 부분이 각져 보이지 않게
gmsh.model.mesh.generate(2)
gmsh.write(sys.argv[1])
bb = gmsh.model.getBoundingBox(-1, -1)
print("bbox", bb)
gmsh.finalize()
