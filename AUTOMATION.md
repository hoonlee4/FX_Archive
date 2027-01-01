# FX Archive 독립 자동화 (전환 준비)

기존 공개 주소와 3개 서비스 파일은 그대로 유지됩니다. 기존 ChatGPT 예약 작업은 새 파이프라인의 실제 검증이 끝날 때까지 중지하지 않습니다.

## 무료 서비스 연결
- Google AI Studio에서 결제 미설정 무료 프로젝트의 Gemini API 키를 발급, GitHub Settings → Secrets and variables → Actions의 Repository secret `GEMINI_API_KEY`에 저장합니다.
- Google Cloud Console의 별도 프로젝트에서 YouTube Data API v3를 활성화하고 API 키를 발급합니다. API 제한은 YouTube Data API v3만 선택, GitHub Repository secret `YOUTUBE_API_KEY`에 저장합니다. 키가 없으면 검증된 제작자 YouTube 공개 피드로 제한적 검색을 시도합니다. 유료 결제 활성화는 필요하지 않으며 키를 파일/채팅/공개 로그에 넣지 않습니다.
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
`FX_INDEPENDENT=true`는 도구 검색, 배포, 정기점검을 활성화합니다. `FX_CALENDAR_ENABLED=true`는 일정 수집, `FX_VIDEO_ENABLED=true`는 영상 수집을 각각 활성화합니다. 각 기능은 실제 테스트 성공 후 활성화합니다.
GitHub Pages Source를 GitHub Actions로 변경한 다음 변수 설정 및 publish를 실행해야 자동 생성된 커밋을 실제 Pages에 배포할 수 있습니다. 실제 운영 URL의 데이터 일치가 확인된 후 중복 ChatGPT 예약 작업을 종료합니다.
현재 도구 검색은 검증 가능한 GitHub Pages 웹 도구에 한정됩니다. 신작게임달력의 공개 EXACT 데이터와 WAME 공개 ICS를 수집하며 불확실한 일정은 보류합니다. YouTube Data API 키가 없으면 기존 등록 제작자 중심의 공개 피드 검색으로 제한됩니다. 영상 분석은 무료 Gemini 모델이 실제 입력을 처리해 타임스탬프를 반환할 때만 등록합니다.
GitHub Actions에서 실패한 실행의 알림을 받으려면 GitHub 계정 Notifications의 Actions 실패 알림 설정을 확인합니다.


## 영상 수집/분석 분리
월·수·금·일 09:00 공개 메타데이터에서 관련성이 확인된 영상을 먼저 등록합니다. 상세 분석이 없으면 분석 대기 상태이며 재생 시간 미확인도 허용합니다. 09:40 별도 재분석은 매회 최대 3개 대기 자료를 오래된 시도 순으로 처리하며 무료 API 실패 시 기존 자료와 대기 상태를 보존합니다. `update-videos`, `update-analyses` 수동 실행 가능. API 키가 없는 공개 피드 경로는 검색 범위가 제한됩니다.


도트 이펙트: 픽셀 아트 게임 VFX 전용 카테고리로 기존 월·수·금·일 수집/재분석 일정에 포함됩니다. 공개 제작자 피드(PixelLab, Penusbmic, Bloody Mari Bitz)를 우선 검증하며, 신규 자료 부족 시 확인된 미등록 튜토리얼을 보충합니다. 일반 픽셀 캐릭터/배경 제작과 비게임 효과는 제외합니다.

## 2027-01-01 수집 개선
5개 카테고리의 공개 제작자 피드 시드를 확대하고, 관련성 필터를 후보 상한 적용 전에 실행합니다. 최근 90일 우선, 없으면 365일 범위 및 검증된 미등록 자료를 보충합니다. API 키가 있으면 기본 검색과 확장 검색을 순차 실행하고 부족하면 공개 피드 경로를 이용합니다. 각 카테고리의 실행 결과와 후보 제외 사유를 catalog.json의 videoCollection 및 Actions 로그에 남깁니다. 공개 피드 특성상 전 유튜브 검색과 동일하지 않으며 등록할 만한 자료가 없으면 0건으로 표시합니다. 신규 등록 배지는 addedAt 기준 7일 동안 표시됩니다. 상세 화면 분석은 기존 대기/재시도 절차 유지.
