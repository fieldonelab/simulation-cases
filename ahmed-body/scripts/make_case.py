"""매개변수로 OpenFOAM 11 케이스 폴더를 만든다(격자 단계·영역·바닥·층·수치 설정 비교용).
사용: python make_case.py <폴더> [--domain big|small] [--level 3] [--wake 2] [--layers 0] [--ground fixed|moving]
                           [--kw upwind|linear] [--iters 3000] [--np 8]
STL 은 ../stl_r4/ahmed.stl (make_geometry.py 로 만든 것, 앞 모서리 4개 R100)을 복사한다.
기본 격자 40 mm 에서 레벨 n 은 40/2^n mm: 3 → 5 mm, 4 → 2.5 mm, 5 → 1.25 mm.
"""
import argparse
import shutil
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--domain", default="big")
ap.add_argument("--level", type=int, default=3)
ap.add_argument("--wake", type=int, default=2)
ap.add_argument("--layers", type=int, default=0)
ap.add_argument("--ground", default="fixed")
ap.add_argument("--kw", default="linear")
ap.add_argument("--iters", type=int, default=3000)
ap.add_argument("--np", type=int, default=8)
ap.add_argument("--wf", default="spalding")
ap.add_argument("--stl", default="")
ap.add_argument("--er", type=float, default=1.2)
ap.add_argument("--final", type=float, default=0.5)
ap.add_argument("--model", default="kOmegaSST")
ap.add_argument("--wakemax", default="1.7 0.30 0.45")
a = ap.parse_args()
out = Path(a.out)
here = Path(__file__).resolve().parent
stl = here.parent / "stl_r4" / "ahmed.stl"
for d in ("0", "system", "constant/triSurface"):
    (out / d).mkdir(parents=True, exist_ok=True)
stl = Path(a.stl) if a.stl else stl
shutil.copy(stl, out / "constant/triSurface/ahmed.stl")
HDR = "FoamFile { format ascii; class dictionary; object %s; }\n"

# --- 영역(대칭 반쪽). 몸체 앞면 x=0, 길이 1.044 m, 폭 반쪽 0.1945 m, 높이 0.338 m
if a.domain == "big":   # 막힘률 ≈ 0.112/(2.4×1.2)=3.9 %
    x0, x1, y1, z1, nx, ny, nz = -1.5, 4.5, 1.2, 1.2, 150, 30, 30
else:                   # 처음 계산: 막힘률 ≈ 8.8 %
    x0, x1, y1, z1, nx, ny, nz = -0.8, 3.2, 0.8, 0.8, 100, 20, 20
(out / "system/blockMeshDict").write_text(HDR % "blockMeshDict" + f"""scale 1;
vertices ( ({x0} 0 0) ({x1} 0 0) ({x1} {y1} 0) ({x0} {y1} 0) ({x0} 0 {z1}) ({x1} 0 {z1}) ({x1} {y1} {z1}) ({x0} {y1} {z1}) );
blocks ( hex (0 1 2 3 4 5 6 7) ({nx} {ny} {nz}) simpleGrading (1 1 1) );
edges ();
boundary
(
    inlet {{ type patch; faces ((0 4 7 3)); }}
    outlet {{ type patch; faces ((1 2 6 5)); }}
    ground {{ type wall; faces ((0 3 2 1)); }}
    top {{ type patch; faces ((4 5 6 7)); }}
    farside {{ type patch; faces ((3 7 6 2)); }}
    symmetry {{ type symmetryPlane; faces ((0 1 5 4)); }}
);
""")
(out / "system/surfaceFeaturesDict").write_text(HDR % "surfaceFeaturesDict" + 'surfaces ("ahmed.stl");\nincludedAngle 150;\nsubsetFeatures { nonManifoldEdges no; openEdges yes; }\nwriteObj no;\n')
# 후류 상자: 몸체 뒤 약 0.65 m 까지, 폭·높이 몸체의 약 1.4배
layers = f"layers {{ ahmed {{ nSurfaceLayers {a.layers}; }} }}" if a.layers else "layers {}"
(out / "system/snappyHexMeshDict").write_text(HDR % "snappyHexMeshDict" + f"""castellatedMesh true; snap true; addLayers {'true' if a.layers else 'false'};
geometry {{ ahmed.stl {{ type triSurfaceMesh; name ahmed; }} wakeBox {{ type searchableBox; min (-0.05 0 0); max ({a.wakemax}); }} }}
castellatedMeshControls
{{
    maxLocalCells 4000000; maxGlobalCells 6000000; minRefinementCells 0; maxLoadUnbalance 0.2; nCellsBetweenLevels 3;
    features ( {{ file "ahmed.eMesh"; level {a.level}; }} );
    refinementSurfaces {{ ahmed {{ level ({a.level} {a.level}); patchInfo {{ type wall; }} }} }}
    resolveFeatureAngle 30;
    refinementRegions {{ wakeBox {{ mode inside; levels ((1e15 {a.wake})); }} }}
    locationInMesh (-0.5 0.4 0.4); allowFreeStandingZoneFaces true;
}}
snapControls {{ nSmoothPatch 3; tolerance 2.0; nSolveIter 50; nRelaxIter 5; nFeatureSnapIter 10; implicitFeatureSnap false; explicitFeatureSnap true; multiRegionFeatureSnap false; }}
addLayersControls
{{
    relativeSizes true; {layers} expansionRatio {a.er}; finalLayerThickness {a.final}; minThickness 0.05; nGrow 0; featureAngle 130;
    nRelaxIter 5; nSmoothSurfaceNormals 1; nSmoothNormals 3; nSmoothThickness 10; maxFaceThicknessRatio 0.5;
    maxThicknessToMedialRatio 0.3; minMedialAxisAngle 90; nBufferCellsNoExtrude 0; nLayerIter 50; nRelaxedIter 20;
}}
meshQualityControls
{{
    maxNonOrtho 65; maxBoundarySkewness 20; maxInternalSkewness 4; maxConcave 80; minVol 1e-13; minTetQuality 1e-15; minArea -1;
    minTwist 0.02; minDeterminant 0.001; minFaceWeight 0.05; minVolRatio 0.01; minTriangleTwist -1; nSmoothScale 4; errorReduction 0.75;
    relaxed {{ maxNonOrtho 75; }}
}}
mergeTolerance 1e-6;
""")
(out / "system/controlDict").write_text(HDR % "controlDict" + f"""application foamRun; solver incompressibleFluid;
startFrom startTime; startTime 0; stopAt endTime; endTime {a.iters};
deltaT 1; writeControl timeStep; writeInterval {a.iters}; purgeWrite 1; writeFormat binary; writePrecision 8; runTimeModifiable false;
functions
{{
    forceCoeffs
    {{
        type forceCoeffs; libs ("libforces.so"); writeControl timeStep; writeInterval 10;
        patches (ahmed); rho rhoInf; rhoInf 1.2; liftDir (0 0 1); dragDir (1 0 0); CofR (0.522 0 0.194); pitchAxis (0 1 0);
        magUInf 40; lRef 1.044;
        Aref 0.056;   // 정면 면적 0.389×0.288=0.112 m² 의 절반(반쪽 계산)
    }}
}}
""")
kwdiv = "bounded Gauss linearUpwind grad(%s)" if a.kw == "linear" else "bounded Gauss upwind"
(out / "system/fvSchemes").write_text(HDR % "fvSchemes" + f"""ddtSchemes {{ default steadyState; }}
gradSchemes {{ default Gauss linear; }}
divSchemes
{{
    default none;
    div(phi,U) bounded Gauss linearUpwind grad(U);
    div(phi,k) {kwdiv % 'k' if a.kw == 'linear' else kwdiv};
    div(phi,omega) {kwdiv % 'omega' if a.kw == 'linear' else kwdiv};
    div(phi,epsilon) {kwdiv % 'epsilon' if a.kw == 'linear' else kwdiv};
    div((nuEff*dev2(T(grad(U))))) Gauss linear;
}}
laplacianSchemes {{ default Gauss linear corrected; }}
interpolationSchemes {{ default linear; }}
snGradSchemes {{ default corrected; }}
wallDist {{ method meshWave; }}
""")
(out / "system/fvSolution").write_text(HDR % "fvSolution" + """solvers
{
    p { solver GAMG; smoother GaussSeidel; tolerance 1e-8; relTol 0.1; }
    "(U|k|omega|epsilon)" { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-8; relTol 0.1; }
}
SIMPLE { nNonOrthogonalCorrectors 1; consistent yes; residualControl { p 1e-5; U 1e-6; "(k|omega|epsilon)" 1e-6; } }
relaxationFactors { equations { U 0.9; ".*" 0.9; } }
""")
(out / "system/decomposeParDict").write_text(HDR % "decomposeParDict" + f"numberOfSubdomains {a.np};\nmethod scotch;\n")
(out / "constant/physicalProperties").write_text(HDR % "physicalProperties" + "viscosityModel constant;\nnu 1.5e-5;\n")
(out / "constant/momentumTransport").write_text(HDR % "momentumTransport" + f"simulationType RAS;\nRAS {{ model {a.model}; turbulence on; printCoeffs on; }}\n")

if a.ground == "moving":
    gU = "fixedValue; value uniform (40 0 0)"
else:
    gU = "noSlip"
nutw = "nutUSpaldingWallFunction" if a.wf == "spalding" else "nutkWallFunction"


def field(name, cls, dim, init, bc):
    body = "\n".join(f"    {k:9s}{{ type {v}; }}" for k, v in bc.items())
    (out / "0" / name).write_text(f"FoamFile {{ format ascii; class {cls}; object {name}; }}\ndimensions {dim};\ninternalField {init};\nboundaryField\n{{\n{body}\n}}\n")


field("U", "volVectorField", "[0 1 -1 0 0 0 0]", "uniform (40 0 0)", {
    "inlet": "fixedValue; value uniform (40 0 0)", "outlet": "zeroGradient", "ground": gU, "top": "slip", "farside": "slip",
    "symmetry": "symmetryPlane", "ahmed": "noSlip"})
field("p", "volScalarField", "[0 2 -2 0 0 0 0]", "uniform 0", {
    "inlet": "zeroGradient", "outlet": "fixedValue; value uniform 0", "ground": "zeroGradient", "top": "zeroGradient",
    "farside": "zeroGradient", "symmetry": "symmetryPlane", "ahmed": "zeroGradient"})
field("k", "volScalarField", "[0 2 -2 0 0 0 0]", "uniform 0.24", {
    "inlet": "fixedValue; value uniform 0.24", "outlet": "zeroGradient", "ground": "kqRWallFunction; value uniform 0.24",
    "top": "slip", "farside": "slip", "symmetry": "symmetryPlane", "ahmed": "kqRWallFunction; value uniform 0.24"})
field("omega", "volScalarField", "[0 0 -1 0 0 0 0]", "uniform 89", {
    "inlet": "fixedValue; value uniform 89", "outlet": "zeroGradient", "ground": "omegaWallFunction; value uniform 89",
    "top": "slip", "farside": "slip", "symmetry": "symmetryPlane", "ahmed": "omegaWallFunction; value uniform 89"})
field("nut", "volScalarField", "[0 2 -1 0 0 0 0]", "uniform 0", {
    "inlet": "calculated; value uniform 0", "outlet": "calculated; value uniform 0", "ground": f"{nutw}; value uniform 0",
    "top": "slip", "farside": "slip", "symmetry": "symmetryPlane", "ahmed": f"{nutw}; value uniform 0"})
if a.model != "kOmegaSST":
    field("epsilon", "volScalarField", "[0 2 -3 0 0 0 0]", "uniform 1.93", {
        "inlet": "fixedValue; value uniform 1.93", "outlet": "zeroGradient", "ground": "epsilonWallFunction; value uniform 1.93",
        "top": "slip", "farside": "slip", "symmetry": "symmetryPlane", "ahmed": "epsilonWallFunction; value uniform 1.93"})
(out / "Allrun").write_text(f"""#!/bin/bash
# OpenFOAM 11 컨테이너 안에서: 격자 → 계산 → yPlus → VTK
source /opt/openfoam11/etc/bashrc
set -e
cd "$(dirname "$0")"
NP=${{NP:-{a.np}}}
blockMesh > log.blockMesh 2>&1
surfaceFeatures > log.surfaceFeatures 2>&1
snappyHexMesh -overwrite > log.snappyHexMesh 2>&1
checkMesh > log.checkMesh 2>&1 || true
decomposePar -force > log.decomposePar 2>&1
mpirun --allow-run-as-root -np "$NP" foamRun -parallel > log.foamRun 2>&1
reconstructPar -latestTime > log.reconstructPar 2>&1
foamPostProcess -solver incompressibleFluid -func yPlus -latestTime > log.yPlus 2>&1 || true
foamToVTK -latestTime -fields '(U p k omega nut)' > log.foamToVTK 2>&1
""")
(out / "Allrun").chmod(0o755)
print("made", out)
