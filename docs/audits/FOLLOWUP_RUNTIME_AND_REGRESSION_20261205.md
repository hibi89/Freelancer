# AX Web Inspector — 감사 후속 국소 수정과 실행 인계
2026-12-05 KST. Branch: product/ax-web-inspector. 독립 감사 기록 c43636894f11319d5194a5e8ee45832ed229d501, 제품 기준 b045d0c63dbd36022d00f7cb1f07f72d10a9724b. 변경 코드 HEAD 980687e3ed6357744f9037d6393e3231c467e053. 이전 로그 및 독립 감사 문서 변경 없음.

## 변경 및 판정
| 항목 | 조치 | 검증 범위 및 잔여 |
|---|---|---|
| T03 | diagnosis_status.py; GUI/CLI/HTML 보고서에서 관측 실패와 파일 저장 분리. | 국소 상태 함수 및 통제 DOM PASS. 실제 실패 보고서/Windows NOT_RUN. |
| T04 | browser_live.py, checks/structure.py, checks/performance_runner.py: 승인된 XML 응답을 렌더하지 않고 데이터 처리, 다음 승인 HTML 관측, non-HTML Lighthouse NOT_RUN. | 통제 관측으로 기존 중단 분기 재현 및 수정 루프 PASS. 실제 사이트 경계와 Lighthouse 실측 NOT_RUN. |
| T07 | browser_live.py: 시작 최대 60초를 요청 시간과 분리하되 총 실행 제한 유지. Playwright 드라이버·launch·context·proxy 단계별 시간, 실패 코드, self-test-full stderr JSON, 기본 GUI 시작 오류 안내. | startup 함수 시험 PASS. driver 전체 시작 및 종료의 독립 상한은 미완료. 하위 원인 UNCONFIRMED. Windows clean DELUXE NOT_RUN. |
| U02/U03 | gui_web_host.py, gui_web_evidence.py, gui_web/index.html: 합성 입력 분리, 실사이트 정규화 범위 확인과 동일 plan 승인, 검증된 현재 보고서의 검사 ID별 상세. | 통제 DOM/모듈 PASS. 실제 Windows DOM/IPC·승인·근거 회귀 NOT_RUN. |
| U01/U04/U05/U06/U07 | 좁은 창 내비게이션, KPI 높이, 대비, 초점, 상태/패키지 표시, 보고서 열기, 해시와 진위의 구별, 합성 출처 안내. | 코드 후보; 실제 해상도·DPI·키보드·화면 검수 NOT_RUN. 고객 지원/설치 안내·일부 PDF 읽기 순서/페이지 번호 잔여. |

## 국소 시험 증거 (전체 제품 회귀 아님)
- GitHub direct git checkout: DNS failure. GitHub connector 원격 파일/커밋 확인 및 반영.
- 실제 비관리자 Linux 계정의 Chromium sandbox 시작 성공. 관리자 정책의 fixture.test 탐색 차단 ERR_BLOCKED_BY_ADMINISTRATOR를 보존하고 우회하지 않았다. 실제 URL 브라우저 시험 BLOCKED_ENV.
- /tmp/axwi_audit_local/check.py: 3 PASS, 진단 상태·시작 예산·XML 분기. 기존 중단 분기를 통제 하네스에서 재현. 수정 분기에서 실제 Chromium contexts와 통제된 관측·전송·Lighthouse 호출 경계 사용: page indices 0,0,2,2; response 3; HTML Lighthouse 대상 0,2. 실제 Lighthouse 수치 아님.
- /tmp/axwi_audit_local/check_evidence.py: 1 PASS, 현재 검사 ID, HTTP 근거, 측정 0, 누락 표시, 경로/미등록 ID 거부. 확보 모듈 컴파일 PASS.
- 원격 HTML blob 1d43cc800682871bcfaa31408d5a76d85b28e84f 전체 JS를 V8 통제 DOM/host fixture에서 실행 1 PASS. 정규화 미리보기·수정 후 승인 초기화·합성 입력 제거·관측 0 표시·상세 초점 및 닫기 초점 복구. JS syntax/static ID PASS. 실제 렌더링 아님.
- 실제 사용한 함수 fingerprint(FNV-1a/문자수): within_stage 4f2f3508/1284, startup_stage 40e92a9d/638, _inspect 394f6d14/3030 (blob c3dd7672f2669e28f3619e625acc52b99042b940); is_sitemap_response 971dd930/510 (dcd282a79d3d24a255e7a0b95692a88bd8e66d8b); audit_pages 9f9830bd/1482 (c734ae1e630d74954c86803643f2dc3c5314b961). diagnosis_status.py blob bae9a35ccdfe5afface0dabe1d1728173147e970; gui_web_evidence.py 8a69ad1e6dbb2a6c07b9ae4c6683cdba800ce6a2.
- 전체 변경 경로 repository pytest/unittest, Windows, EXE, clean Sandbox, 실제 Lighthouse, 전체 CI, 새로운 독립 재감사: NOT_RUN. P1/P2 UNASSESSED.

## 런타임, 권리, OS 경계 — 출시 차단 유지
T01: 감사 당시 Google Chrome for Testing 156.0.8078.4, 드라이버 Node 24.21.0, Lighthouse Node 24.22.3, Python DLL 3.11.9, OpenSSL 3.0.13. Chromium 156.0.8078.73/.74 및 .129 이후 보안 수정 공지, Node 24.22.3 보안 공지와 Python 3.11.18 소스 전용 릴리스가 확인됐다. 이는 감사 바이너리를 새 패치로 검증했다는 뜻이 아니다. 패치된 지원 Windows 배포판, 호환 Playwright/Chromium, 별도 드라이버 Node, Python/OpenSSL 빌드 출처·버전·해시·지원성·정확한 라이선스 확인 필요. 새 바이너리 설치/변경/배포는 NOT_RUN. Chrome for Testing 문서의 신뢰 콘텐츠 전제 및 실행파일 배포 조건을 고려하고, 임의 사이트 분석에 적합한 공급원/명시적 재배포 권리 검증 전 고객 배포 금지. 기존 고지 inventory 77 packages/97 notices는 권리 증명이 아님. 폰트 임베딩도 별도 조건 점검.
공식 참조:
- Chrome releases: https://chromereleases.googleblog.com/ (156.0.8078.73/.74 및 .129 공지)
- Node 24.22.3: https://nodejs.org/en/blog/release/v24.22.3
- Python 3.11.18: https://www.python.org/downloads/release/python-31118/
- Playwright 브라우저 지원: https://playwright.dev/python/docs/browsers
- Chrome for Testing: https://developer.chrome.com/docs/automation-and-testing/chrome-for-testing
- Chrome 조건: https://www.google.com/chrome/terms/
- Windows 폰트: https://learn.microsoft.com/en-us/typography/fonts/font-faq
T02: 기존 sandbox/proxy deny/route/승인 범위 유지. 고객 OS egress 독립 강제, 실제 TLS peer 검증, CDP/자식 프로세스 소유권 및 종료 증거 NOT_RUN. 보안 권한·방화벽·관리자 정책 변경 금지. 네트워크 비활성 Sandbox의 합성 시험은 고객 OS 격리 증명이 아님.
T05: 정리 단계의 무한 대기 및 실패 측정값 0과 미확인 구별 잔여. 소유 프로세스/정리 계약 확인 전 강제 종료나 unsafe release 금지.
T06/T08: 해시 무결성과 인증/진위 분리; 공유 저장소/TOCTOU 및 권리·SBOM·고지/소스 제공 조건 별도 확인. RELEASE HOLD.

## 다음 실행 — Windows DELUXE를 최우선
1. 정확한 제품 코드 980687e3ed6357744f9037d6393e3231c467e053와 최신 문서 HEAD 확인. 기존 감사 Sandbox DELUXE 실패 로그/EXE/manifest는 덮어쓰지 않음. 기존 승인된 빌드 입력 및 기존 네트워크 비활성 Windows Sandbox만 사용; 새 디렉터리에 DELUXE 한 종을 우선 빌드. 기존 감사 런타임은 오직 외부 입력 없는 합성 fixture에서 시작 회귀 재현 용도로만 사용하고 고객 안전 승인에는 사용하지 않는다. 별도의 패치 호환성 시험 필요.
2. 깨끗한 Sandbox 첫 실행에서 DELUXE --self-test-full --package DELUXE --output <새로 만든 기존 로컬 폴더> 실행. stdout/stderr 분리 보존. driver/launch/context/proxy 소요시간, exit code, 실제 브라우저/Lighthouse 버전, coverage, 5/5 지표, 보고서 파일 해시, 소유 프로세스 종료를 확인. 실패는 그대로 보존하고 자동 재시도로 덮지 않음. 기존 승인된 수단으로 원인 증거 확보 불가시 BLOCKED_ENV. Chromium 시작 실패를 Lighthouse 실패로 오인하지 않음.
3. 변경 경로 회귀만 우선: test_audit_regression_20261205.py, test_browser_live.py, test_browser_progress.py, test_gui_web_host.py, test_gui_web_connected.py 및 실제 연결이 필요한 test_gui_web_engine.py, test_gui_web_summary.py, 기존 report/gui 관련 변경 경로. 로컬에서 테스트 파일별 python -m unittest discover -s tests -p <정확한 파일명> -v 또는 프로젝트 정본 실행 방법 사용. XML 이후 승인 HTML·미승인 요청 거부·취소·총 실행 예산, 0건 진단 실패/저장 분리, 합성 입력 분리·승인 범위 수정 후 재확인·근거 조회 및 키보드 포커스·작은 창/DPI를 실제로 확인. 실패·SKIP·NOT_RUN 구분.
4. T01/T02/T08 보안·권리·고객 OS 조건은 실제 별도 증거가 있어야 수용 가능. 권한 변경/유료 결제/상용 출시/크몽 등록 금지. 해당 환경/승인 부재시 독립 READY만 수행하고 HOLD. 실제 모델 가용성 MODEL_UNVERIFIED. Windows 실제 실행은 승인된 로컬 Codex 등 환경에서만 수행; 아직 NOT_RUN.
5. 변경 경로 합격 및 안전/권리 게이트 확보 이후 제품 SHA에 대한 독립 기술·보안 및 UI/UX 재검수, High 최종 인수. 공식률 UNASSESSED, RELEASE HOLD.
