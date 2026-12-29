# Google Sheets 동기화 API

1. Google Sheets에서 `확장 프로그램 → Apps Script`를 엽니다.
2. `Code.gs` 내용을 붙여 넣고 `SPREADSHEET_ID`에 `포켓몬시세_카드냥` 파일 ID를 입력합니다.
3. `프로젝트 설정 → 스크립트 속성`에 다음을 추가합니다.
   - 속성: `CARDNYANG_SYNC_TOKEN`
   - 값: 임의의 긴 비밀번호
4. `배포 → 새 배포 → 웹 앱`을 선택합니다.
5. 실행 사용자: 나, 액세스 권한: 모든 사용자로 설정하고 배포합니다.
6. 웹 앱 URL과 같은 토큰을 사이트의 `동기화 설정`에 입력합니다.

앱에는 서비스 계정 JSON이나 Google 비밀번호를 넣지 않습니다.
