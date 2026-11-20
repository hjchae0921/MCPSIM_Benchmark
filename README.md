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

## 구성

| 경로 | 내용 |
|---|---|
| `gmsh_file/<case>/model.msh` | 케이스별 메쉬 원본 |
| `reference_npz/<case>/solution.npz` | 케이스별 reference 원본 |
| `pipeline/inputs/cases` | 카드와 물리문제 설명 |
| `pipeline/inputs/templates` | 개정 프롬프트 |
| `pipeline/inputs/contexts` | Card·RAG·KG의 고정 API 문맥 |
| `pipeline/engine` | API 기록, 실행, 후처리와 reference 비교 |

`03_Rubber_bellow`는 사용자가 지정한 폴더 이름이다. 데이터와 물리 카드는 기존 초탄성 rubber_bushing 원본을 사용한다.
카드의 메쉬 경로는 실행 시 이 저장소의 실제 경로로 연결한다.
로그·reasoning·코드 내용은 그대로 저장하며 문자열 차단이나 실험 식별자 삭제 필터는 사용하지 않는다.
