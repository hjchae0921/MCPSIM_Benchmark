이 PC에서 사용할 키를 직접 저장한다. 키 파일은 Git에서 제외된다.

- OpenRouter: `openrouter_api_key.txt`
- OpenAI: `openai_api.txt`

파일에는 해당 제공사의 API 키만 입력한다.
구동 코드는 해당 파일을 우선 읽고, 파일이 없거나 비어 있으면 `OPENROUTER_API_KEY` 또는 `OPENAI_API_KEY` 환경변수를 사용한다.
저장소에는 실제 키나 예전 실험에서 사용한 키 파일을 포함하지 않는다.
