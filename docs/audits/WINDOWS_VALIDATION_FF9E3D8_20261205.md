# AX Web Inspector — Windows 실환경 재검증

- 결과: **FAIL — RELEASE HOLD 유지**
- 검증 기준 제품 SHA: `ff9e3d8891eceb876c435320df1e881b2f5b2d7f`
- 검증 시작 시 `origin/product/ax-web-inspector`와 기준 SHA가 일치함을 확인했다.
- 검증 기록 브랜치: `validation/ax-web-inspector-ff9e3d8-20261205` (문서·증거만 추가)
- OS: Windows 11 Pro x64, build 26300
- 최신 `AGENTS.md`, `STATUS.md`, `HANDOFF.md`를 읽었다. 코드 수정, 정책·권한 변경, main 병합, 배포는 없었다.

## 판정 요약

| 요청 항목 | 상태 | 관찰 결과 |
|---|---|---|
| 보고서 즉시 생성·재열기 | **PASS** | STANDARD/DELUXE/PREMIUM 각 1건, `report_folder`와 `verified_report` 모두 정상 재열기(3/3). HTML/PDF/JSON 및 manifest 해시 확인. |
| 런타임 포함 EXE 3종 빌드 | **PASS** | 세 프로필 모두 빌드 exit 0, 동봉 런타임 입력 복사됨. 처음의 누락 출력 폴더/Windows MAX_PATH 오류는 짧은 staging 경로로 해결했고 원래 실패 로그도 보존했다. |
| EXE 실행 | **FAIL** | STANDARD exit 0(합성 브라우저 부분 보고서). DELUXE와 PREMIUM은 각각 exit 2, Lighthouse 정리 오류. 세 실행 모두 HTML/PDF/JSON 보고서를 생성했다. |
| DELUXE 최초 Chromium 시작 타임아웃 | **PASS** | 재발하지 않았다. DELUXE 시작 1.317초, PREMIUM 1.236초. |
| 앱 통합 Lighthouse 5개 지표 | **FAIL** | DELUXE 0/5, PREMIUM 0/5. 두 실행 모두 `LIGHTHOUSE_PROFILE_CLEANUP_FAILED`; LCP, FCP, TBT, Speed Index, CLS 미측정. |
| 종료·잔존 프로세스 | **FAIL** | Lighthouse context 종료는 0.042초/0.041초였으나 browser 종료는 각 30초 상한 초과. 이후 GUI 실행에서 테스트 전용 앱/Node/Chromium 11개 PID 잔존을 확인해 해당 출력 경로 프로세스만 종료, 사후 0개. Playwright 프로필 디렉터리는 재현 증거로 보존. 실제 EXE 취소는 NOT_RUN; 취소 정리 테스트는 통제된 단위 시험만 실행. |
| Windows 전체 회귀 | **NOT_RUN** | 요구된 국소 통합 Lighthouse 게이트가 FAIL이어서, 사용자가 지정한 순서에 따라 전체 회귀를 시작하지 않았다. |
| 실제 GUI 7개 메뉴·저장·불러오기·무결성 | **NOT_RUN** | 앱 창 제목은 확인했지만 CUA 창 소유자 연결 오류가 반복됐다. 실제 메뉴 조작·폴더 대화상자는 실행하지 않았다. 보고서 저장·재열기는 GUI API 경로에서만 PASS. |
| Windows Sandbox | **SKIP** | `WindowsSandbox.exe` 10.0.26100.9949 존재. 기능 상태 조회에 상승 권한이 필요해 권한 변경 없이 중단했다. |
| 런타임 해시·라이선스·배포 권리 | **부분 PASS / HOLD** | 바이너리와 패키지 해시는 수집. 세 번들 모두 `release_approved=false`. 3개 NPM 고지 파일 및 Chromium 컴포넌트 고지가 불완전하고, CfT 바이너리 재배포 권리는 미확인. |

## 보고서 생성·재열기

실제 full-runtime EXE가 작성한 각 결과에 대해 `ax_web_inspector.gui_actions.report_folder`와 `ax_web_inspector.gui_web_history.verified_report`를 호출했다. 3/3에서 경로 검증·manifest 일치·파일 SHA256 검증·결과 JSON 재열기에 성공했다. 자세한 run ID와 파일별 SHA256은 [`report-reopen-results.json`](evidence/windows-ff9e3d8-20261205/report-reopen-results.json)에 기록했다.

각 결과는 `PARTIAL_SYNTHETIC_BROWSER_REPORT_SAVED`다. 파일 생성·재열기 PASS가 Lighthouse 측정 성공을 뜻하지는 않는다. DELUXE/PREMIUM 보고서에는 오류와 0/5 미측정 상태가 정확히 남았다.

## 빌드와 실행

| 프로필 | 빌드 | EXE 실행 | Lighthouse |
|---|---:|---:|---:|
| STANDARD | PASS | exit 0, 13.771초 | 해당 없음 |
| DELUXE | PASS | exit 2, 60.733초 | 0/5, cleanup 실패 |
| PREMIUM | PASS | exit 2, 59.801초 | 0/5, cleanup 실패 |

초기 두 빌드 시도는 출력 부모 디렉터리가 없거나 MAX_PATH를 초과해 실패했다. 빌더가 요구하는 새 출력 부모를 미리 만들고 `C:\Users\haein\Documents\Codex\2026-12-05\work\q\{std,del,prem}` staging 경로로 옮겨 세 빌드를 성공시켰다. 실패 시도는 evidence의 `build-*.txt`와 `build-results*.json`으로 보존했다.

## Lighthouse 및 정리 타이밍

DELUXE와 PREMIUM 모두 최초 Chromium 시작은 정상 완료했다. Lighthouse 페이지 측정 후 Lighthouse 컨텍스트는 각각 0.042초와 0.041초 만에 닫혔다. 이어진 Lighthouse browser close는 코드의 30초 허용시간 안에 완료되지 않았으며, `Lighthouse browser cleanup timed out` 진행 상태와 `Lighthouse cleanup failed · subsequent measurement stopped`가 기록됐다. 따라서 각 실행은 Lighthouse 오류로 종료됐고 뒤 지표는 실행되지 않았다.

실패 후 남은 임시 사용자 프로필은 `%LOCALAPPDATA%\Temp\playwright_chromiumdev_profile-w47EWe`다. 실패 원인 조사용으로 삭제하지 않았다. GUI 창 종료 뒤 테스트 출력 경로에서 앱 1개, Playwright Node 1개, Chromium 9개 총 11개 PID를 확인했다. 이 세 출력 루트에 속한 프로세스만 종료했고 사후 같은 루트에서 잔존 0개를 확인했다. 설치 Chrome과 Codex Node에는 손대지 않았다. Chromium browser의 단계별 close 시간은 이번 로그에 기록되지 않았고 프로세스 스냅샷에서만 종료 여부를 확인했다. 취소는 통제 단위 테스트에서만 다뤘으며 실제 EXE 취소는 NOT_RUN. 프로세스 근거는 [`process-cleanup.json`](evidence/windows-ff9e3d8-20261205/process-cleanup.json)이다.

코드상 재현 위치는 `src/ax_web_inspector/checks/performance_runner.py:170-179,234-237,272`다. 원인·수정 권고는 [`WEB_GPT_REPRO_FF9E3D8_20261205.md`](WEB_GPT_REPRO_FF9E3D8_20261205.md)에 분리해 적었다.

## 국소 테스트

| 모듈 | 결과 |
|---|---:|
| `test_report_paths.py` | 7 PASS, 1 SKIP |
| `test_gui_report_integrity.py` | 4 PASS, 1 SKIP |
| `test_gui_web_history.py` | 5 PASS |
| `test_gui_actions.py` | 3 PASS |
| `test_report.py` | 11 PASS, 2 SKIP |
| `test_browser_progress.py` | 10 PASS |

처음 `test_gui_history.py`라는 잘못된 패턴은 0개 테스트(exit 5)를 반환했다. 실제 파일명 `test_gui_web_history.py`로 재실행해 5개 PASS를 확인했으며, 초기 호출 로그도 보존했다. 위 테스트 결과는 전체 회귀 완료로 간주하지 않는다.

## GUI / Sandbox

실제 DELUXE 웹 UI 실행 창 제목 `AX Web Inspector - Chrome for Testing`까지 확인했다. 화면 자동화가 반환한 오류는 `window id 2492688 no longer belongs to Chrome; current owner is Chrome`였다. 새 창 목록에서도 동일 창 ID를 보여 메뉴 클릭을 진행할 수 없어 7개 메뉴, 저장/불러오기 버튼 및 OS 폴더 대화상자 테스트를 `NOT_RUN`으로 남겼다. 오류 증거는 [`gui-status.json`](evidence/windows-ff9e3d8-20261205/gui-status.json)에 있다.

Windows Sandbox 프로그램은 설치돼 있지만 Optional Feature 조회가 상승 권한을 요구했다. 권한·Windows 기능을 변경하지 않아 `SKIP`이다([`sandbox.json`](evidence/windows-ff9e3d8-20261205/sandbox.json)).

## 런타임 해시와 권리 상태

검증 런타임은 Python 3.13.17 / OpenSSL 3.5.9, PyInstaller 6.22.3, Playwright 1.64.0, Node 24.23.0, Chromium for Testing 158.0.8127.107, Lighthouse 13.7.0이다. 상세 EXE·Node·Chrome·chrome.dll·Lighthouse package.json SHA256은 [`runtime-hashes-and-rights.json`](evidence/windows-ff9e3d8-20261205/runtime-hashes-and-rights.json)에 기록했다. 빌드 bundle의 critical native gaps는 0이지만 이는 바이너리 권리 승인이 아니다.

번들 검사에서 다음 고지 미해결 항목을 찾았다: `@puppeteer/browsers` 3.3.1, `puppeteer-core` 26.0.0, `speedline-core` 1.4.3의 패키지 고지 미발견, Chromium component notice 미발견. 전체 [`native-inventory`/`license-inventory`](evidence/windows-ff9e3d8-20261205/) JSON을 보존했다. 정확한 [Chromium source LICENSE](evidence/20261205/chromium-158-source/chromium.LICENSE)는 SHA256 `368cca1106be99d39ecd32a38d8305585d802a475effb66380b91ffc9bcf709b`로 복사됐으나 범위는 소스 고지에 한정되고 바이너리 재배포 권리는 미확인이다. 독립 runtime lock은 제공되지 않았다. 따라서 어떤 해시도 상용 사용 또는 재배포 권리 PASS로 해석하지 않는다.

## 기존 실패 기록 및 변경 범위

기존의 `work/verification-logs/`와 `validation/ax-web-inspector-d389-20261205` 기록을 수정하지 않았다. 이번 재검증의 실패·수정된 환경 오류 로그는 evidence 폴더에 경로만 표준화해 복사했다. 제품 코드/테스트 코드는 변경하지 않았고 이 검증 브랜치에 감사 문서와 evidence만 추가한다.

- 전체 결과 **FAIL**. Lighthouse, GUI/Sandbox, 재배포 권리 미확인이 남아 RELEASE HOLD를 유지한다.
- `main` 병합, 출시, 보안 정책 우회, 권한 상승, 유료 결제는 수행하지 않았다.
