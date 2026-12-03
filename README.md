# MCPSIM Benchmark

DOLFINx 0.10.0으로 푸는 유한요소 물리문제 12개의 벤치마크 데이터다. 문제마다 Gmsh 메쉬, 휴먼인더루프(HITL)로 확정한 카드, reference 해(VTK 파일)를 담는다.

| 경로 | 내용 |
|---|---|
| `gmsh_file/<case>/model.msh` | Gmsh 메쉬 (Physical Group 포함, 좌표 단위 mm) |
| `cards/<case>/` | HITL 카드 5장: `1_mesh.json`, `2_function_space.json`, `3_weak_form.json`, `4_boundary_conditions.json`, `5_solve.json` |
| `reference_vtu/<case>/` | reference 해. 필드마다 `<field>.pvd`, `<field>000000.pvtu`, `<field>_p0_000000.vtu` |

## 물리문제

01~06은 Advanced, 07~12는 Basic이다. Basic은 같은 물리를 더 단순한 경계조건과 형상으로 구성한 문제다.

| 물리 | Advanced | Basic |
|---|---|---|
| 열전도 | `01_Heatsink`: 바닥면 열유속, 노출면 대류 | `07_Helical_heat_exchanger`: 나선 코일 양 끝 온도 고정 |
| 선형탄성 | `02_Tensile_specimen`: 한쪽 그립 고정, 반대쪽 x 방향 0.1 mm 변위 | `08_L_bracket`: 한 끝 고정, 자중(체적력) |
| 초탄성(neo-Hookean) | `03_Rubber_bellow`: 한쪽 칼라 고정, 반대쪽 z 방향 −8 mm 압축 | `09_Rubber_mount`: 바닥 고정, 윗면 z 방향 −3 mm 압축 |
| 열탄성(일방향) | `04_I_shaped_beam`: 한 끝 온도 고정, 반대 끝 열유속, 양 끝 변위 고정 | `10_Flanged_shaft`: 플랜지 끝 고정·293.15 K, 축 끝 373.15 K |
| 줄 가열(일방향) | `05_busbar`: 구리·티타늄 볼트 두 재료, 노출면 대류 | `11_Fuse_element`: 단자 전위 0/0.02 V, 단자 온도 293.15 K |
| 압전 | `06_Piezo_cantilever`: 반대 분극 두 층, 한 끝 고정, 전극 0/10 V | `12_Piezo_disc`: 단일 층 원판, 바닥 고정·0 V, 윗면 10 V |

## 카드

카드는 12개 모두 [MCPSIM Framework](https://github.com/hjchae0921/MCPSIM_Framework)의 HITL 웹 앱에서 만들었다. 문제마다 메쉬와 요청문을 넣고, 문제 분류·함수공간·재료·경계 항목·경계값·솔버 단계의 에이전트 제안을 검토자가 확인·수정·승인한 뒤 웹 앱이 생성한 카드다.

- 약형식은 라이브러리 정식화의 일반형이며, 이 문제에서 쓰지 않는 경계·소스 항은 `parameter_usage`에 `not_needed`로 표시한다.
- Dirichlet 조건은 성분별 항목으로 펼쳐진다.
- 초탄성 문제는 하중 단계 없이 최종 변위를 한 번에 건다.
- 줄 가열 문제(05, 11)는 라이브러리 분류가 비선형이라 솔버 카드가 Newton(직접법 MUMPS)이다.
- 메쉬 카드의 `path`는 이 저장소 최상위 기준 경로다.

## Reference 해

`reference_vtu/<case>/`의 파일은 해당 카드에서 직접 푼 해를 `dolfinx.io.VTKFile.write_function`으로 필드마다 따로 쓴 것이다. 파일 이름은 카드의 필드 이름이다. 혼합 공간 문제도 필드를 따로 저장하므로 `.vtu`의 점이 각 필드의 자유도 위치와 일치한다(2차 요소 포함). ParaView에서 `.pvd`를 열면 된다. 값은 카드의 단위계(mm, MPa, K, V 등) 그대로다.

결과를 비교할 때는 다음 기준을 쓴다.

- 좌표: reference의 각 점에 가장 가까운 결과 점을 대응시킨다. 거리 1e-7 mm 이내의 일대일 대응이어야 한다.
- 오차: 대응된 값 차이의 L2 노름을 reference의 L2 노름으로 나눈다. 물리량이 온도(`quantity: temperature`)인 필드는 reference에서 293.15 K를 뺀 값의 L2 노름으로 나눈다.
- 허용오차: 1e-5. 초탄성 문제(03, 09)는 2e-3.
