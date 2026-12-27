"""runs/<이름>/ 의 결과를 한 줄 표로: 셀 수, y+ 평균, 마지막 500회 평균 Cd(±표준편차), 압력 저항 분해(앞/경사/뒷면), 점성 저항=Cd-압력합.
사용: python summarize.py runs/이름 ...   (drag_breakdown.py 와 같은 폴더)"""
import re
import subprocess
import sys
from pathlib import Path
import numpy as np

EXP = 0.285
for r in map(Path, sys.argv[1:]):
    d = np.loadtxt(r / "postProcessing/forceCoeffs/0/forceCoeffs.dat", comments="#")
    cd = d[:, 2]
    last = cd[-50:]  # 10회 간격 기록 50개 = 마지막 500회
    cells = re.search(r"cells:\s+(\d+)", (r / "log.checkMesh").read_text()).group(1)
    yp = re.findall(r"patch ahmed y\+ : min = ([\d.]+), max = ([\d.]+), average = ([\d.]+)", (r / "log.yPlus").read_text()) if (r / "log.yPlus").exists() else []
    out = subprocess.run([sys.executable, str(Path(__file__).with_name("drag_breakdown.py")), str(r)], capture_output=True, text=True).stdout
    g = lambda k: float(re.search(k + r".*?([+-]\d\.\d+)", out).group(1))
    cp = g("압력 합")
    print(f"{r.name}: cells={int(cells):,} y+avg={yp[0][2] if yp else '-'} Cd={last.mean():.3f}±{last.std():.3f} ({(last.mean() / EXP - 1) * 100:+.1f}%) "
          f"front={g('앞면'):.3f} slant={g('뒤 경사면'):.3f} base={g('뒷면'):.3f} p_sum={cp:.3f} visc={last.mean() - cp:.3f}")
