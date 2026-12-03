준비된 벤치마크 환경

- `../gmsh_file/<case>/model.msh`: 케이스별 메쉬 원본
- `../reference_npz/<case>/solution.npz`: 케이스별 reference 원본
- `inputs/cases`: 개정 카드와 문제 설명
- `inputs/templates`: 개정 프롬프트
- `inputs/contexts/Card`, `RAG`, `KG`: 기존 실험과 동일한 고정 검색 문맥
- `engine`: API 기록, 단계별 실행, 같은 프로세스에서의 후처리, reference 비교

작업 전에 상위 폴더의 `guideline.txt`를 읽는다.
식별자는 실제 작업 시작 시각을 한국시간 `연도_월_일_시_분_초`로 기록한다.
같은 초의 경로가 이미 있으면 다음 초에 작업을 시작한다.
실험 순번이나 총 실행 횟수를 이름, 설정, 설명 또는 요청에 넣지 않는다.
수정 단계의 attempt 표시는 유지한다. 실행 횟수를 정하는 묶음 설정은 제공하지 않는다.

결과는 `../results/<모델명>/<Card|RAG|KG>/<case>/<Success|Fail>/<실제 시작 시각>/`에 저장한다.
모델 폴더 이름은 `models.json`의 `result_folder`에 지정하며, 사용자가 준비한 모델별 폴더 이름을 그대로 사용한다.
실행 중에는 같은 case 바로 아래의 시각 폴더를 사용하고, 판정 후 내용 그대로 이동한다.
reference와 일치한 결과만 Success다. 실행 성공만으로 Success로 분류하지 않는다.
reference 값과 일치 판정은 모델 입력이나 수정 피드백으로 전달하지 않는다.
원본 응답, reasoning, 프롬프트, 소스, 실행 로그는 생성된 내용 그대로 저장한다.
reasoning은 API가 반환한 내용만 기록한다.

`03_Rubber_bellow`는 사용자가 만든 폴더 이름을 유지한 것이며, 메쉬와 reference는 기존 초탄성 rubber_bushing 원본이다.
12개 케이스의 카드는 Framework의 HITL 웹 앱에서 단계별 제안을 검토·승인해 만든 카드다. 형상, 물성, 경계조건 값은 바꾸지 않았고, `03_Rubber_bellow`의 하중 단계 설정은 HITL 카드에 없는 항목이라 제외했다. 하중 단계 없이 풀어도 reference와 허용오차 안에서 일치한다.
reference의 필드 이름·물리량(`quantity`)·순서 메타데이터는 `cases.json`에 두어 reference 폴더에는 NPZ만 남긴다. 온도 정규화는 `quantity`가 `temperature`인 필드에 적용한다.
기존 좌표 대응 및 오차 허용 기준을 유지한다.

실행 환경은 저장소 최상위 설치 안내로 준비한 DOLFINx, PETSc/MUMPS 환경을 사용한다.
`requirements.txt`는 API 측 Python 의존성이다. FEM 실행 환경 전체를 설치하는 파일은 아니다.
`runtime_fingerprint.json`은 기존 환경의 라이브러리 버전이다.

API 키를 읽거나 API에 연결하지 않는 준비 상태 점검:

```bash
python -B pipeline/check.py
```

환경 준비는 실험을 자동으로 시작하지 않는다.
실행기는 `execute.py`이며, case·method·model을 명시적으로 선택해야 한다.
키는 상위 `api_keys/openrouter_api_key.txt` 또는 `api_keys/openai_api.txt`에서 먼저 읽고, 해당 파일이 없거나 비어 있으면 환경변수에서 읽는다.
준비 과정에서 키 파일을 복사하거나 덮어쓰지 않는다.
모델 설정의 reasoning effort는 전송 요청 값이며 공급사의 실제 내부 추론 수준을 보증하지 않는다.

`batch_worker.py`는 호출자가 표준입력으로 넘긴 작업을 메모리에서만 관리한다.
작업 목록, 실험 순번 또는 총 실행 횟수를 파일로 저장하거나 모델에게 전달하지 않는다.
API 설정 오류 등 파이프라인 오류가 발생하면 새 작업의 시작을 중단한다.
`launch.py`는 모델·케이스·방법을 명시적으로 선택하고, 실행 횟수는 터미널 입력으로만 받는다.
