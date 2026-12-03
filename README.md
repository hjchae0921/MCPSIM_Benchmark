# MCPSIM Benchmark

다른 PC에서 Card, RAG, KG 방법으로 물리문제를 실행하고 고정 reference와 비교하는 환경이다.
메쉬, reference NPZ, 개정 카드·프롬프트, 고정 검색 문맥과 실행 코드를 포함한다.
API 키와 기존 실험 결과는 포함하지 않는다.
`results`에는 모델·방법·물리문제·Success/Fail 폴더 틀을 포함한다. 빈 폴더는 `.gitkeep`으로 유지하고 실제 생성 결과는 Git에서 제외한다.

## 환경 설치

WSL Ubuntu 또는 Linux x86_64에서 micromamba를 사용한다. 저장소 위치나 Linux 사용자 이름은 자유롭게 정할 수 있다.

```bash
git clone https://github.com/hjchae0921/MCPSIM_Benchmark.git
cd MCPSIM_Benchmark
bash setup.sh
micromamba activate mcpsim-benchmark
python -B pipeline/check.py
```

micromamba가 셸에 초기화되지 않았다면 활성화 대신 다음처럼 실행할 수 있다.

```bash
micromamba run -n mcpsim-benchmark python -B pipeline/check.py
```

`environment-linux-64.lock`은 기존 FEM 환경의 conda-forge 패키지 URL을 고정한다.
`requirements-runtime.txt`는 API 라이브러리와 Python 패키지 버전을 고정한다.
환경 점검은 데이터 해시, 필드 구조, 라이브러리 버전, PETSc/MUMPS를 확인하며 API를 호출하지 않는다.
FFCx의 사용자 설정 접근 권한도 모델 호출 전에 확인한다. 자식 프로세스의 홈 환경은 실제 Linux 실행 계정에 맞춘다.
컨트롤러는 PETSc 초기화 후 SIGPIPE를 무시하여 소켓·자식 프로세스 통신 오류를 Python 예외로 처리한다.
새 PC에서 패키지를 다운로드하여 설치하는 과정은 별도로 확인해야 한다.

## 키 준비

`api_keys/README.md`를 참고해 새 PC의 키를 저장한다.

- OpenRouter: `api_keys/openrouter_api_key.txt`
- OpenAI: `api_keys/openai_api.txt`

키 파일과 생성 결과는 `.gitignore`로 제외한다.

## 모델 선택

기본 설정은 `pipeline/models.json`에 있다. 기존 Haiku와 Gemma 설정을 포함한다.
`results`에 모델 폴더가 있다는 것과 API 설정 등록 여부는 별개다.
다른 모델은 실제 제공사 모델 ID, 결과 폴더명과 출력 토큰 한도를 명시해 등록한다.
등록 명령은 API를 호출하지 않는다.

```bash
python -B pipeline/configure_model.py --help
```

OpenRouter를 사용하는 모델은 `--transport openrouter`, OpenAI를 사용하는 모델은 `--transport openai`를 선택한다.
reasoning과 temperature는 해당 모델이 지원하는 값을 지정한다. 모델 ID나 지원 파라미터를 자동으로 추측하지 않는다.
다른 모델을 등록해도 카드, 프롬프트, reference 또는 비교 기준은 바뀌지 않는다.

## 실행

먼저 `guideline.txt`를 읽는다. 아래 실행 명령은 실제 모델 API를 사용한다.

원하는 케이스와 방법을 명시해 실행한다.

```bash
python -B pipeline/execute.py --model google/gemma-4-31b-it --case 01_Heatsink --method KG
```

선택한 문제와 방법을 이어서 실행하려면 다음 실행기를 사용한다.
실행 횟수는 터미널 입력으로 받고 메모리에서만 관리한다.

```bash
python -B pipeline/launch.py --model google/gemma-4-31b-it --case 01_Heatsink --case 02_Tensile_specimen --method Card --method RAG --method KG
```

`--case`를 생략하면 등록된 물리문제를, `--method`를 생략하면 Card/RAG/KG를 선택한다.
`--workers`는 병렬 작업 수다. 실험 식별자나 총 실행 횟수로 저장하지 않는다.
실행 결과는 `results/모델명/방법/물리문제/Success·Fail/실제_시작_시각/`에 저장한다.
Success는 reference 일치 기준이다. 실행 성공만으로 Success로 분류하지 않는다.
reference 일치 여부는 모델에게 전달하거나 자가수정에 사용하지 않는다.

## 물리문제

12개 물리문제를 포함한다. 01~06은 Advanced, 07~12는 Basic이다. Basic은 같은 물리를 더 단순한 경계조건과 형상으로 구성해 DOLFINx 구현 난이도를 낮춘 문제다.

| 물리 | Advanced | Basic |
|---|---|---|
| 열전도 | `01_Heatsink`: 바닥면 열유속, 노출면 대류 | `07_Helical_heat_exchanger`: 나선 코일 양 끝 온도 고정 |
| 선형탄성 | `02_Tensile_specimen`: 한쪽 그립 고정, 반대쪽 x 방향 0.1 mm 변위 | `08_L_bracket`: 한 끝 고정, 자중(체적력) |
| 초탄성(neo-Hookean) | `03_Rubber_bellow`: 한쪽 칼라 고정, 반대쪽 z 방향 −8 mm 압축 | `09_Rubber_mount`: 바닥 고정, 윗면 z 방향 −3 mm 압축 |
| 열탄성(일방향) | `04_I_shaped_beam`: 한 끝 온도 고정, 반대 끝 열유속, 양 끝 변위 고정 | `10_Flanged_shaft`: 플랜지 끝 고정·293.15 K, 축 끝 373.15 K |
| 줄 가열(일방향) | `05_busbar`: 구리·티타늄 볼트 두 재료, 노출면 대류 | `11_Fuse_element`: 단자 전위 0/0.02 V, 단자 온도 293.15 K |
| 압전 | `06_Piezo_cantilever`: 반대 분극 두 층, 한 끝 고정, 전극 0/10 V | `12_Piezo_disc`: 단일 층 원판, 바닥 고정·0 V, 윗면 10 V |

카드는 12개 모두 MCPSIM Framework의 HITL 웹 앱에서 만들었다. 문제마다 메쉬와 요청문을 넣고 문제 분류, 함수공간, 재료, 경계 항목, 경계값, 솔버 단계의 에이전트 제안을 검토자가 확인·수정·승인한 뒤 웹 앱이 생성한 카드다. 사용하지 않는 경계·소스 항은 `not_needed`로 표시하고, Dirichlet 조건은 성분별 항목으로 펼쳐진다. 초탄성 문제는 하중 단계 없이 최종 변위를 한 번에 걸며, reference와의 차이는 허용오차 안이다. 줄 가열 문제(05, 11)는 라이브러리 분류가 비선형이라 솔버 카드가 Newton(직접법 MUMPS)이다.

reference 비교에서 온도 필드는 이름과 관계없이 `cases.json`의 `quantity`가 `temperature`인 필드를 293.15 K 상승분 기준으로 정규화한다. 예를 들어 `04_I_shaped_beam`과 `10_Flanged_shaft`의 온도 필드 이름은 라이브러리를 따라 `t`이다.

## Reference VTK 파일

`reference_vtu/<case>/`에는 12개 문제의 reference 해를 필드마다 VTK 파일 하나로 저장한다. 파일 이름은 카드의 필드 이름이고, DOLFINx 0.10.0의 `dolfinx.io.VTKFile.write_function`이 쓰는 형식 그대로다(`<field>.pvd`, `<field>000000.pvtu`, `<field>_p0_000000.vtu`). 혼합 공간 문제는 필드를 따로 저장하므로 `.vtu`의 점이 각 필드의 자유도 위치와 일치한다. ParaView에서 `.pvd`를 열면 된다.

이 파일들은 현재 카드에서 직접 푼 해다. 12개 모두 `reference_npz`의 해와 허용오차 안에서 일치하며(`03_Rubber_bellow`는 3.4e-6, 나머지는 1e-9 이하), VTK로 저장했다 읽을 때의 손실은 1e-13 이하다. 코더가 후처리 단계에서 필드별 VTK 파일을 쓰는 방식(MCPSIM Framework)의 결과는 같은 좌표 대응과 정규화로 이 파일과 비교할 수 있다. 이 저장소의 `pipeline` 실행기는 기존처럼 배열을 받아 `reference_npz`와 비교한다.

## 구성

| 경로 | 내용 |
|---|---|
| `gmsh_file/<case>/model.msh` | 케이스별 메쉬 원본 |
| `reference_npz/<case>/solution.npz` | 케이스별 reference 원본 |
| `reference_vtu/<case>/<field>.pvd` | 케이스별 reference VTK 파일 (필드마다 `.pvd`, `.pvtu`, `.vtu` 한 벌) |
| `pipeline/inputs/cases` | 카드와 물리문제 설명 |
| `pipeline/inputs/templates` | 개정 프롬프트 |
| `pipeline/inputs/contexts` | Card·RAG·KG의 고정 API 문맥 |
| `pipeline/engine` | API 기록, 실행, 후처리와 reference 비교 |

`03_Rubber_bellow`는 사용자가 지정한 폴더 이름이다. 메쉬와 reference는 기존 초탄성 rubber_bushing 원본을 사용하고, 카드는 HITL 형식으로 다시 만들었다.
카드의 메쉬 경로는 실행 시 이 저장소의 실제 경로로 연결한다.
로그·reasoning·코드 내용은 그대로 저장하며 문자열 차단이나 실험 식별자 삭제 필터는 사용하지 않는다.
