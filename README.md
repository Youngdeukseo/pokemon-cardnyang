# 포켓몬 시세·카드냥

Cardnyang 포켓몬 카드의 가격·품절 상태를 정기 수집하고, Google Sheets를 참조 데이터로 유지하며 판매 묶음과 보유 수량을 관리하는 별도 프로젝트입니다. 기존 `digital-card-binder` 저장소, Firebase, 데이터베이스, 배포 파일과 무관합니다.

## 구현 파일

- `config/series.json`: 공유 대화에서 전수 확인한 63개 카드냥 시리즈 URL 설정 파일입니다. Mega 9개, SV 24개를 포함합니다.
- `collector/src`: 카드 모델, HTML/가격/품절 파서, 가격·품절 이력, 실패 격리 수집기, Google Sheets 동기화.
- `app`: 모바일 반응형 검색·보유 수량·판매 묶음 UI. 현재 샘플 데이터 기반입니다.
- `.github/workflows/collect.yml`: 화요일 00:00 UTC(09:00 KST) 스케줄과 수동 실행.

## 로컬 테스트

```bash
cd collector
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
pytest -q
python run.py --config ../config/series.json --delay 2
```

`fixtures/sample-series.html`로 카드명·번호·가격·품절 파서를 검증합니다. 수집 실패 시 해당 시리즈는 기존 상태를 덮어쓰지 않고 `data/state.json`의 `failures`에 기록됩니다.

## Google Sheets

별도 Google Sheets 파일 `포켓몬시세_카드냥`을 만들고 `시리즈 URL 설정`, `카드 기본정보`, `현재 가격`, `가격 변동 이력`, `품절 이력`, `판매 묶음`, `자동 수집 실행 로그` 탭을 사용합니다. `시리즈 URL 설정`은 `code,name,release_date,url` 열을 사용하며, 첫 실행 때 config의 63개 URL로 자동 생성됩니다. 이후 실행부터는 이 탭을 원본으로 읽습니다. 서비스 계정에 편집 권한을 부여하고 `GOOGLE_SERVICE_ACCOUNT_JSON`, `GOOGLE_SHEETS_ID`를 GitHub Secrets에 저장합니다. URL 탭 읽기 또는 Sheets 쓰기 실패는 collector 실패로 처리합니다.

## GitHub Secrets / 실패 알림

`GOOGLE_SERVICE_ACCOUNT_JSON`, `GOOGLE_SHEETS_ID`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `ALERT_EMAIL_TO`, `ALERT_EMAIL_FROM`을 저장합니다. Actions가 실패할 때만 이메일을 전송하며 실행 시각과 로그 URL을 포함합니다. 비밀번호·토큰·서비스 계정 키는 코드나 로그에 출력하지 않습니다.

## 수동 실행과 주기

GitHub 저장소의 **Actions → Cardnyang price collector → Run workflow**에서 실행합니다. `0 0 * * 2`로 매주 화요일 00:00 UTC에 깨어나며 workflow의 ISO 주차 guard가 짝수 주만 실제 수집합니다. 수동 실행은 주차와 관계없이 실행합니다.

## 운영 전 필수 설정

1. Cardnyang 이용약관과 robots 정책을 직접 확인하고 허용된 URL만 운영합니다. 확인 불가/차단이면 수집기를 중단합니다.
2. 실제 상품 DOM에 맞게 `parsers.py` selector를 검증합니다.
3. Firebase/Firestore 프로젝트와 보안 규칙, 앱 저장 adapter를 연결합니다.
4. Google Sheets·SMTP Secrets를 등록하고 Actions 수동 실행, 모바일 화면, 판매 완료 수량 차감 테스트를 수행합니다.

## 미해결 범위

시리즈 URL은 기존 파일에서 반영했지만, 실제 상품 DOM selector는 아직 운영 검증이 필요합니다. 앱은 현재 로컬 샘플 데이터 UI이며 Firestore 저장 adapter, 시리즈 아코디언/발매일 정렬, 묶음 카드 추가 및 판매 완료 트랜잭션은 다음 구현 단계가 필요합니다. 따라서 이 기능들은 완료로 보고하지 않습니다.

