# AX Web Inspector — Codex Luna Extra High 일괄 Windows 검증 인계
2026-12-04 KST. 역할 정책: 웹 GPT High가 코드 구현/결함 수정/최종 통합 책임, Luna EH는 Windows 실제 실행·환경 진단·EXE/로그·증거 수집, Sol Max는 별도 독립 기술/보안/UI/UX 검수. 실제 모델 가용성 MODEL_UNVERIFIED, 이번 인계 실행 NOT_RUN.

## 1. 기준 고정
- repo: hibi89/Freelancer
- branch: product/ax-web-inspector
- 기준 코드 SHA: 090978886e757942684886a69103146bcb7125a3
- 중앙 정책 HEAD: e5faa30a8392879890a5cbf3c4c1e877be2ad490. AGENTS.md, docs/FINAL_BLUEPRINT.md, docs/SWU_QUEUE.md, docs/EXECUTION_ORDER_20261204.md, STATUS.md, HANDOFF.md 우선.
- 문서-only 후속 HEAD의 코드 tree가 기준 SHA와 동일한지 diff로 확인. 새로운 코드가 있으면 SHA 혼용 금지. 기존 로컬 작업/원본을 보존하고 clean 작업 경로에서 fetch/checkout(강제 리셋 금지). 사용자 개입 없이 안전한 독립 항목은 이어서 진행. 실제 결과를 과거 증거와 혼용 금지.
- SWU-09/R14, SWU-10/R15, SWU-06/R09 및 기존 R01~R16/P2 검증 게이트. 승인·비용·권한·보안 정책·실사이트·출시 GO 불변. 무료/로컬/합성 우선. 고객 실제 사이트를 허가 없이 호출하지 않는다.

## 2. 이번 웹 코드 변경
- 502e1f85bc0827235a9b6b760cc391ebee47b1d2: 기본 packaging/launcher.py→gui_web_host, zipapp/EXE HTML 포함, 해시 일치 확인, importlib.resources로 동봉 HTML 읽기, 원래 --native-ui/--scan/--self-test/--self-test-full 보존, --output 없을 시 기존 로컬 폴더 명시 선택 및 취소 종료.
- ec1d8f6f15a1a998f614809a81b4eec30f3659d7: 실제 메모리 합성 전체 검사 UI 모드, 기존 inspect_synthetic_browser→Lighthouse→validate_result→보고서 연결, 취소 경계 및 R12 필터, 실제 HTML→worker→엔진→보고서→기록 회귀 추가.
- 090978886e757942684886a69103146bcb7125a3: full self-test 결과 없음/취소 처리, 보고서 동작 잠금/회귀 대기 조건 보강.
- Linux 국소 검사 9/9 PASS (실제 launcher와 test_launcher.py 원격 blob 일치한 분기 unittest 1, 실제 gui_web_asset.py blob 일치 및 builder 발췌/통제 digest·HTML·startup fixture를 통한 asset·bundle·4 profile zip 실행 3, gui.py full-demo/worker 발췌 및 엔진·preflight·export mock의 세 패키지 dispatch·취소/실패 5). 발췌 문법 검사 및 최종 원격 JavaScript 문법/ID 참조 PASS. 실제 전체 소스/브라우저/엔진/PyInstaller/Windows 미실행. 이전 GitHub direct checkout DNS 실패 재현, PyInstaller 미설치, 실제 Windows 접근 불가. 모델 독립 검수 아님.
- 로컬 일치 blob: launcher 2977ae7fdde69feedfcd99688a1c012feaef64c4, test_launcher a10cf5819a943fcf55259a5aa3820894bd3b33fa, gui_web_asset 95fccde284d10fba91e14845f132413822efcc56. 최종 gui.py 발췌는 취소 검사 추가 후 재시험. 실제 통합 시험 PASS라는 뜻 아님.

## 3. Luna 실행 순서 — 일괄 진행
A. 환경/기준: Windows/CPU/메모리·Python·Playwright·PyInstaller·Node·Lighthouse(13.7.0, 지원 Node 22.19+)·Chromium 버전 및 기존 설치 경로 확인. 기존 승인 런타임 사용. 네트워크·관리자 정책·Defender/SmartScreen 우회 금지. 기존 환경 또는 명시 승인 없이 설치/권한 수정하지 않는다. 불가 항목은 BLOCKED_ENV와 이유를 남기고 가능한 독립 항목 계속.

B. 소스 전체 회귀 및 실제 web UI:
- PowerShell에서 repo root, 실제 깨끗한 경로 확인 후 `$env:PYTHONPATH = (Join-Path (Get-Location) 'src')`. 기존 사용 가능 런타임의 실제 `AX_CHROMIUM` 및 `AX_LIGHTHOUSE_ROOT` 설정·버전은 로그에 기록(비밀값 기록 금지).
- `python -m compileall -q src packaging scripts tests`
- `python -m unittest discover -s tests -v` (PASS/FAIL/SKIP/NOT_RUN 개수·시간·실행 SHA).
- `python -m unittest discover -s tests -p test_gui_web_connected.py -v` 및 `test_gui_web_engine.py` 실제 실행 여부 확인. 전체 suite에서 이미 실행했다면 중복 실행 불필요. 별도 `$env:AXWI_TEST_FULL_LAB='1'` 후 `python -m unittest discover -s tests -p test_gui_web_engine.py -v`로 전체 Chromium/Lighthouse 경로 실행; 완료 후 해당 opt-in 환경변수 원래 상태 복원. 오류 시 raw log와 reason/누락 지표, 재현 단계. 실제 합성 site만; 신규 외부 대상 접근 금지.
- 실제 headful: `python -m ax_web_inspector.gui_web_host --output "<새로 준비한 기존 로컬 폴더>"` 및 launcher의 기본 실행. 실제 한국어 UI 7메뉴, 3패키지/권한, 모드 전환/승인 초기화, 시작/취소/중복·실행 중 잠금, 점수 미산정, 결과 필터/100행 이동, 저장 폴더 실제 선택·취소, HTML/PDF/JSON/manifest·기록 재실행·파일 변조 거부 확인. 기존 원본 대신 새 합성 생성물만 테스트. 1534/1280/900/650/390px 및 가능한 Windows DPI/키보드/focus 캡처. 보이지 않는 영역/가로 넘침·버튼 오류·종료 프로세스 잔류 기록. 실제 파일 열기와 자동 외부 요청/OS egress 관찰은 구분, 증거 없으면 NOT_RUN.

C. Windows 빌드/EXE:
- `python scripts/build_dev.py inventory` 및 기존 build 지침/런타임 입력 탐색.
- 승인된 기존 Chromium 디렉터리, node.exe, Lighthouse root, 정확 버전 notice 4종의 로컬 경로를 실제 확인. 새 비어 있는 부모 폴더 각각에 `python scripts/build_dev.py windows --output "<기존 새 부모>" --profile DEVELOPMENT --chromium-dir "<실제 경로>" --node-exe "<실제 경로>" --lighthouse-root "<실제 경로>" --notice-dir "<확인된 로컬 notice 폴더>" --chromium-notice-dir "<확인된 로컬 Chromium notice 폴더>"` 실행. 입력이 없으면 추정 경로/가짜 notice 대신 누락을 보고. 3개 상품 배포 프로필 STANDARD/DELUXE/PREMIUM도 각각 별도 부모로 빌드, 실제 허용/거부 메뉴 확인; DEVELOPMENT 3메뉴와 구분. 중복 전체 빌드가 불가하면 가능한 것부터 실행하고 미실행 명시. 기존 exe/보고서/원본 덮어쓰기 금지.
- 각 실제 생성 exe SHA256·빌드 manifest·bundle manifest·HTML asset sha/bytes 기록, `python scripts/build_dev.py verify --bundle "<실제 exe 부모>" --manifest-sha256 "<실제 기대 해시>"`. default EXE와 --web-ui/--native-ui/--help/기존 --scan CLI 거부/자체 시험 분기, --self-test 및 --self-test-full --package <허용 패키지> --output <새 폴더> 실제 실행. 완전한 onedir 구조 유지. 실제 EXE 실행 영상/캡처 및 exit code, stderr/stdout, report manifest/해시 수집.
- Lighthouse 간헐 오류: DELUXE/PREMIUM full self-test를 동일 SHA·런타임으로 순차 반복, 횟수/성공·실패/누락 metric·버전·오류 reason·Chromium/Node/Lighthouse 로그를 기록. 동일 조건 실패 원인 미확정이면 UNCONFIRMED, 단순 환경 오류만 해결 후 재검증. 반복 PASS만으로 기존 오류 원인을 확인했다고 하지 않는다.
- 고객과 동일한 깨끗한 Windows 10/11 환경 및 OS 수준 egress·Defender/SmartScreen·권리/고지 4종/라이선스 관문은 실제 가용 환경에서만 검증. VM/WSL2/Docker 설치/보안 변경은 하지 않는다. 별도 환경 부재 시 BLOCKED_ENV/NOT_RUN. 소스/EXE 준비 또는 파일 manifest PASS를 clean install·보안·상용 승인으로 간주 금지.

D. 결과 반환:
- 정확 기준 SHA/실행환경, 실행 명령, stdout/stderr와 exit code, P2 REQ/SWU별 PASS/FAIL/SKIP/NOT_RUN, 캡처/로컬 산출물 위치와 해시, Lighthouse 간헐 오류 재현/원인, 실패의 재현 절차 및 차단 사항을 구조화. 개인경로/고객자료/비밀값은 공개 파일/로그에서 제거.
- Luna의 범위는 실제 검증·환경 및 단순 설치/의존성 해결. 복잡 코드/보안/정책/FE 디자인 변경은 웹 GPT에 정확 파일·행·로그·대안·필요 수용조건으로 반환; 테스트/검증 기준 축소 금지. 이미 승인된 로컬 환경의 단순 수정만, 변경 시 diff/정확 SHA 재검증. GitHub에 증거/STATUS/HANDOFF 기록은 가능하나 같은 ref의 예상 HEAD 검증 후 안전한 문서 커밋만. 사용자 파일·토큰·.env·고객 데이터·대형 EXE/런타임은 GitHub에 올리지 않는다. main 병합·권한·Production·배포·크몽 실제 등록 금지.
- 정식 P1 후보/P2 비율은 정본 전체 수용조건 재평가 전 UNASSESSED. RELEASE HOLD. 독립 Sol Max 기술/보안 및 별도 UI/UX 검수는 이후 실제 별도 실행. 결과 반환 뒤 웹 GPT가 코드 수정·통합/최종 인수 담당.
