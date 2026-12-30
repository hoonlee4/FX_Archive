# FX Archive 독립 자동화 (전환 준비)

기존 공개 주소와 3개 서비스 파일은 그대로 유지됩니다. 기존 ChatGPT 예약 작업은 새 파이프라인의 실제 검증이 끝날 때까지 중지하지 않습니다.

## 무료 서비스 연결
- Google AI Studio에서 결제 미설정 무료 프로젝트의 Gemini API 키를 발급, GitHub Settings → Secrets and variables → Actions의 Repository secret `GEMINI_API_KEY`에 저장합니다.
- Google Cloud Console의 별도 프로젝트에서 YouTube Data API v3를 활성화하고 API 키를 발급합니다. API 제한은 YouTube Data API v3만 선택, GitHub Repository secret `YOUTUBE_API_KEY`에 저장합니다. 유료 결제 활성화는 필요하지 않으며 키를 파일/채팅/공개 로그에 넣지 않습니다.
- 무료 할당량 초과 또는 API 오류 시 실패 처리하고 기존 공개 자료를 보존합니다. 유료 모델이나 서비스로 자동 전환하지 않습니다. 무료 정책은 서비스 공급자가 변경할 수 있습니다.

## 테스트
Actions → FX Archive independent automation → Run workflow:
- `validate`: 기존 스키마와 단위 테스트.
- `test-analysis`: 기존 공개 영상 1개 Gemini 실제 입력과 타임스탬프 범위 검증(읽기 전용).
- `test-videos`: 본 수집 절차와 분석을 임시 사본에서 실행(읽기 전용).
- `test-tools`: GitHub 공개 저장소에 있는 웹 도구를 검색하고 임시 사본에서 검증(읽기 전용).
- `monitor`: 실제 공개된 HTML 및 JSON과 저장소 데이터 대조.
- `publish`: 활성화 이후 현재 데이터로 실제 배포.

## 전환 시 주의
사용 가능한 모든 수집·분석·캘린더·점검 기능을 확인하기 전에는 Repository variable `FX_INDEPENDENT`를 설정하지 않습니다. 워크플로의 예약 작업은 변수가 `true`일 때만 활성화됩니다.
GitHub Pages Source를 GitHub Actions로 변경한 다음 변수 설정 및 publish를 실행해야 자동 생성된 커밋을 실제 Pages에 배포할 수 있습니다. 실제 운영 URL의 데이터 일치가 확인된 후 중복 ChatGPT 예약 작업을 종료합니다.
현재 도구 검색은 검증 가능한 GitHub Pages 웹 도구에 한정되어 있으며, 다른 출처 검색과 신작게임달력·WAME 외부 일정 수집 이전은 별도로 검증해야 합니다.
GitHub Actions에서 실패한 실행의 알림을 받으려면 GitHub 계정 Notifications의 Actions 실패 알림 설정을 확인합니다.
