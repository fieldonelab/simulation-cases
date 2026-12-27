# L형 브래킷 정적 응력 (FEA 예시 해석)

필드원랩이 직접 그린 단순 부품(L형 브래킷)에 하중을 걸었을 때 변위와 응력이 어떻게 퍼지는지 보는 **예시 해석**이다. 실제 제품·고객 부품과 무관하며, 실험·다른 해석기와 맞춰 본 적 없다(검증 안 됨).

<p><img src="results/bracket_displacement.png" width="49%" alt="변위"> <img src="results/bracket_vonmises.png" width="49%" alt="폰미제스 응력"></p>

## 형상 (직접 만듦, mm)
- 바닥판 80 × 60 × 8, 세운 판 8 × 60 × 70(두께 8), 안쪽 모서리 R10
- 바닥 볼트구멍 Ø9 두 개(중심 x=55, y=15·45), 세운 판 구멍 Ø14 한 개(y=30, z=52)
- 형상은 `scripts/make_bracket.py` 가 gmsh(OpenCASCADE)로 만든다. 받은 CAD 파일은 없다.

## 조건
- 재료: 일반 구조용 강 가정, 선형 탄성, E = 210 GPa, ν = 0.3 (밀도·항복 무관: 정적·선형)
- 구속: 바닥 볼트구멍 안쪽 면의 모든 절점을 세 방향 모두 고정
- 하중: 세운 판 구멍 안쪽 면 절점에 +x 방향(바닥판에서 멀어지는 쪽) 합계 1000 N 을 균등 분배
- 해석: CalculiX 정적(`*STATIC`), 선형

## 격자
2차 사면체(C3D10) 8,500개, 절점 15,433개. 크기 1.2~4 mm(구멍은 곡률 따라 세밀). 격자 수렴 시험은 하지 않았다.

## 결과(절점값)
- 최대 변위 0.344 mm (세운 판 윗변)
- 최대 폰미제스 응력 약 151 MPa — 볼트구멍 안쪽 면을 **완전 고정**으로 둔 곳의 응력 집중이라 값이 과장된다. 그림은 눈금을 100 MPa 에서 끊어 전체 분포가 보이게 했다.
- 해석 시간: CalculiX 1.1 초(Docker, Apple Silicon Mac 1대)

## 도구·버전·라이선스
| 도구 | 버전 | 라이선스 |
|---|---|---|
| CalculiX(ccx) | 2.21 (Ubuntu 24.04 `calculix-ccx` 패키지, Docker) | GPL-2.0+ |
| gmsh | 5.0.0 (pip) | GPL-2.0+ (예외 조항 포함) |
| pyvista / VTK | 0.49.3 / 9.7.3 | MIT / BSD-3 |
| ccx 결과 읽기 | 직접 작성(`render_bracket.py` 의 .frd 읽기) | — |
형상은 직접 만든 것이라 제3자 라이선스 없음.

## 다시 돌리기
```sh
cd l-bracket
./run.sh          # 형상·격자 → CalculiX → results/*.png
```
필요: Docker, 저장소 뿌리의 `.venv`(`python3 -m venv .venv && .venv/bin/pip install gmsh pyvista numpy matplotlib pillow`).

## 파일
`scripts/make_bracket.py`(형상·격자·입력파일), `scripts/render_bracket.py`(그림), `scripts/to_vtk.sh`(결과를 .vtu 로, 선택), `docker/Dockerfile`(해석기 이미지), `run.sh`(처음부터 다시 돌리기), `results/*.png`(그림 원본 1600×1200), `results/log.ccx`(해석 로그). 입력파일(`bracket.inp`)과 결과 원본(`.frd`)은 스크립트가 만든다(크기가 커서 넣지 않음).

## 한계
선형·작은 변형 가정, 접촉·볼트 체결력·피로·항복 판정 없음. 이 숫자를 성능 주장으로 쓰지 않는다.
