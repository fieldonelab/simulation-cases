"""L형 브래킷을 gmsh(OpenCASCADE)로 직접 만들고 2차 사면체 격자를 CalculiX 입력(.inp)으로 쓴다.
단위 mm·N·MPa. 실행: python make_bracket.py <출력 폴더>
 - 바닥판 80x60x8, 세운 판 8x60x70, 안쪽 모서리 R10, 바닥 볼트구멍 Ø9 두 개, 세운 판 구멍 Ø14 한 개
 - 구속: 바닥 볼트구멍 안쪽 면 고정(세 방향). 하중: 세운 판 구멍 안쪽 면에 +x 방향 1000 N(바닥판에서 멀어지는 쪽으로 당김)
 - 재료: 일반 구조용 강(E=210 GPa, ν=0.3), 선형 탄성 정적 해석
"""
import os
import sys

import gmsh

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
FORCE_N = 1000.0
gmsh.initialize()
gmsh.option.setNumber("General.Terminal", 0)
occ = gmsh.model.occ
base = occ.addBox(0, 0, 0, 80, 60, 8)
wall = occ.addBox(0, 0, 8, 8, 60, 62)
occ.fuse([(3, base)], [(3, wall)])
occ.synchronize()
vol = gmsh.model.getEntities(3)[0][1]
# 안쪽 모서리(x=8, z=8, y 방향 선) 둥글리기
fil = [t for d, t in gmsh.model.getEntities(1)
       if all(abs(a - b) < 1e-6 for a, b in [(gmsh.model.getBoundingBox(d, t)[0], 8), (gmsh.model.getBoundingBox(d, t)[3], 8),
                                              (gmsh.model.getBoundingBox(d, t)[2], 8), (gmsh.model.getBoundingBox(d, t)[5], 8)])
       and abs(gmsh.model.getBoundingBox(d, t)[4] - gmsh.model.getBoundingBox(d, t)[1] - 60) < 1e-6]
assert len(fil) == 1, fil
occ.fillet([vol], fil, [10.0], removeVolume=True)
occ.synchronize()
vol = gmsh.model.getEntities(3)[0][1]
h1 = occ.addCylinder(55, 15, -1, 0, 0, 10, 4.5)
h2 = occ.addCylinder(55, 45, -1, 0, 0, 10, 4.5)
h3 = occ.addCylinder(-1, 30, 52, 10, 0, 0, 7.0)
occ.cut([(3, vol)], [(3, h1), (3, h2), (3, h3)])
occ.synchronize()
vol = gmsh.model.getEntities(3)[0][1]


def cyl_faces(center, radius, tol=0.3):
    """중심이 (x,y,z)=center 인 구멍의 원통 면(곡면) 번호. None 은 그 방향은 따지지 않음"""
    res = []
    for d, t in gmsh.model.getEntities(2):
        if gmsh.model.getType(d, t) != "Cylinder":
            continue
        x0, y0, z0, x1, y1, z1 = gmsh.model.getBoundingBox(d, t)
        c = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
        if all(cc is None or abs(c[i] - cc) < tol + radius for i, cc in enumerate(center)):
            res.append(t)
    return res


fix_faces = cyl_faces((55, 15, None), 4.5) + cyl_faces((55, 45, None), 4.5)
load_faces = cyl_faces((None, 30, 52), 7.0)
assert len(fix_faces) >= 2 and len(load_faces) >= 1, (fix_faces, load_faces)
gmsh.model.addPhysicalGroup(3, [vol], 1, "BODY")
gmsh.model.addPhysicalGroup(2, fix_faces, 2, "FIX")
gmsh.model.addPhysicalGroup(2, load_faces, 3, "LOAD")
gmsh.option.setNumber("Mesh.MeshSizeMax", 4.0)
gmsh.option.setNumber("Mesh.MeshSizeMin", 1.2)
gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 12)
gmsh.option.setNumber("Mesh.ElementOrder", 2)
gmsh.option.setNumber("Mesh.HighOrderOptimize", 1)
gmsh.model.mesh.generate(3)

nodes_tag, coords, _ = gmsh.model.mesh.getNodes()
xyz = {int(t): coords[3 * i:3 * i + 3] for i, t in enumerate(nodes_tag)}
etypes, etags, enodes = gmsh.model.mesh.getElements(3, vol)
assert list(etypes) == [11], etypes  # 11 = 10절점 사면체
conn = enodes[0].reshape(-1, 10).astype(int)
used = set()


def face_nodes(tags):
    s = set()
    for t in tags:
        n, _, _ = gmsh.model.mesh.getNodes(2, t, includeBoundary=True)
        s.update(int(i) for i in n)
    return sorted(s)


fix_n = face_nodes(fix_faces)
load_n = face_nodes(load_faces)
with open(os.path.join(out, "bracket.inp"), "w") as f:
    f.write("*NODE, NSET=NALL\n")
    for t, p in sorted(xyz.items()):
        f.write(f"{t}, {p[0]:.6f}, {p[1]:.6f}, {p[2]:.6f}\n")
    f.write("*ELEMENT, TYPE=C3D10, ELSET=EALL\n")
    for i, c in enumerate(conn, 1):
        c = list(c)
        c[8], c[9] = c[9], c[8]  # gmsh 와 CalculiX 의 변 가운데 절점 순서 차이(9·10번)
        f.write(f"{i}, " + ", ".join(map(str, c)) + "\n")
    for name, ns in (("NFIX", fix_n), ("NLOAD", load_n)):
        f.write(f"*NSET, NSET={name}\n")
        for k in range(0, len(ns), 8):
            f.write(", ".join(map(str, ns[k:k + 8])) + ",\n")
    f.write("*MATERIAL, NAME=STEEL\n*ELASTIC\n210000., 0.3\n*SOLID SECTION, ELSET=EALL, MATERIAL=STEEL\n")
    f.write("*STEP\n*STATIC\n*BOUNDARY\nNFIX, 1, 3, 0.\n")
    per = FORCE_N / len(load_n)
    f.write(f"*CLOAD\nNLOAD, 1, {per:.8f}\n")
    f.write("*NODE FILE\nU\n*EL FILE\nS, E\n*NODE PRINT, NSET=NLOAD\nRF\n*END STEP\n")
print(f"nodes={len(xyz)} tets={len(conn)} fix_nodes={len(fix_n)} load_nodes={len(load_n)}")
gmsh.write(os.path.join(out, "bracket.stl")) if False else None
gmsh.finalize()
