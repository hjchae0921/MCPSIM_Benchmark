# MCPSIM Benchmark

DOLFINx 0.10.0으로 푸는 유한요소 물리문제 12개의 벤치마크 데이터다. 문제마다 Gmsh 메쉬, 휴먼인더루프(HITL)로 확정한 카드, reference 해(VTK 파일)를 담는다.

| 경로 | 내용 |
|---|---|
| `gmsh_file/<case>/model.msh` | Gmsh 메쉬 (Physical Group 포함, 좌표 단위 mm) |
| `cards/<case>/` | HITL 카드 5장: `1_mesh.json`, `2_function_space.json`, `3_weak_form.json`, `4_boundary_conditions.json`, `5_solve.json` |
| `cards/<case>/derived_fields.json` | 결과 보고서에서 계산할 파생량과 각 파생량의 근거식 |
| `library/*.json` | 여섯 물리의 공통 정식화. 지배방정식, 약형식, 운동학·구성 관계 및 파라미터 정의 |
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

## 물리 라이브러리 검토

사용자의 위임을 받은 Codex가 웹 HITL에서 여섯 물리의 일반 정식화를 검토하고 최종 승인했다. [승인 기록](reviews/library.json)에서 물리별 교정 내용, 웹 세션 ID, 검토 전후 파일의 SHA-256을 확인할 수 있다. 개별 벤치마크에 사용한 정식화는 각 문제 카드의 `3_weak_form.json`에 보관한다.

줄 가열·초탄성·압전의 [Robin 항 보강 및 문제별 재승인 기록](reviews/optional_robin.json)에는 최신 승인본의 해시가 있다. 줄 가열은 전극 전위와 단위 면적당 접촉 컨덕턴스로 전류 경계를 표현한다. 열 방정식의 줄 발열은 도체 내부에서 발생하는 열을 다룬다. 초탄성과 압전은 지지 강성과 기준 변위로 탄성 지지를 표현하며, 초탄성의 강성과 표면력은 기준 형상의 단위 면적을 기준으로 한다.

03·05·06·09·11·12번 카드는 기존 메시·함수공간·물성에서 시작해 웹 HITL로 경계 항목, 값 및 솔버를 다시 승인했다. 여섯 문제 모두 추가된 Robin 항은 `not_needed`이고, 05번 버스바의 기존 열 대류는 계속 사용한다. 레퍼런스 VTU는 원래의 물리조건에서 계산한 결과다.

## 보고서용 파생량

다음 목록은 기존 HITL 카드의 운동학·구성 관계를 바탕으로 보고서용으로 선정했다. 같은 물리의 두 문제에 같은 종류의 파생량을 적용하며 수치 계산에는 각 문제 카드의 물성과 영역 바인딩을 사용한다.

| 물리 | 보고서에서 해석할 파생량 |
|---|---|
| 열전도 | 열유속 |
| 선형탄성 | 미소변형률, 응력 |
| 초탄성 | 변형구배, 국소 체적비, 기준 체적당 변형에너지, 제1 피올라–키르히호프 응력 |
| 열탄성 | 전체 미소변형률, 열변형률, 열팽창을 반영한 응력, 열유속 |
| 줄 가열 | 전기장, 전류밀도, 체적당 줄 발열률, 열유속 |
| 압전 | 미소변형률, 전기장, 전기기계 결합을 반영한 응력, 전기변위 |

MCPSIM Framework에서 이 데이터로 보고서를 구성할 때는 `cards/<case>/derived_fields.json`의 배열을 해당 실행의 `report_context.json`에 `derived_fields` 값으로 넣는다. 각 항목의 `name`은 저장할 필드명, `label`은 한국어 표시명, `kind`는 스칼라·벡터·텐서 구분이다. `equations`는 `3_weak_form.json`에 있는 해당 원식의 ID와 LaTeX를 연결한다. 리포터는 해석이 끝난 뒤 VTU의 미지장과 문제별 물성으로 셀 중심 파생량을 계산한다. 레퍼런스 비교 대상은 아래에 설명한 직접 미지장이다.

보고서에 지배방정식을 표시할 때는 `3_weak_form.json`의 `problem.type`이 일치하는 `library/` 항목에서 `formulation.governing_equations`를 읽어 같은 보고서 컨텍스트의 `governing_equations`에 넣는다. 일반식에 포함된 하중과 경계항의 실제 적용 여부는 각 문제의 HITL 카드를 따른다.

## Reference 해

`reference_vtu/<case>/`의 파일은 해당 카드에서 직접 푼 해를 `dolfinx.io.VTKFile.write_function`으로 필드마다 따로 쓴 것이다. 파일 이름은 카드의 필드 이름이다. 혼합 공간 문제도 필드를 따로 저장하므로 `.vtu`의 점이 각 필드의 자유도 위치와 일치한다(2차 요소 포함). ParaView에서 `.pvd`를 열면 된다. 값은 카드의 단위계(mm, MPa, K, V 등) 그대로다.

결과를 비교할 때는 다음 기준을 쓴다.

- 좌표: reference의 각 점에 가장 가까운 결과 점을 대응시킨다. 거리 1e-7 mm 이내의 일대일 대응이어야 한다.
- 오차: 대응된 값 차이의 L2 노름을 reference의 L2 노름으로 나눈다. 물리량이 온도(`quantity: temperature`)인 필드는 reference에서 293.15 K를 뺀 값의 L2 노름으로 나눈다.
- 허용오차: 1e-5. 초탄성 문제(03, 09)는 2e-3.
