# P1 SWU 계획 — AX Web Inspector

각 SWU 실제 수직 기능 후보, 0/10. 위험/복잡도 및 S/C/I/D/U는 실제 코드 분석 후 재산정, 모든 시도 0. 선행 완료와 안전 승인 전 후속 BLOCKED. 각 SWU 정상/핵심 거부 경로 및 국소 검사 필수.

| SWU | REQ | 수직 기능 | 선행 | allowed_paths 후보 |
|---|---|---|---|---|
| SWU-01 | R01,R02 | 승인 입력→안전 URL 정책→실제 네트워크 경계/거부 | NONE | src/ax_web_inspector/scope*; tests/ |
| SWU-02 | R03 | scope→browser runner→결과/취소/timeout | SWU-01 | src/ax_web_inspector/browser*; tests/ |
| SWU-03 | R04,R05 | browser→링크·리소스·JS·네트워크 진단→증거 | SWU-02 | src/ax_web_inspector/checks/behavior*; tests/ |
| SWU-04 | R06,R10 | 허용 DOM→SEO·사이트 구조 결과 | SWU-02 | src/ax_web_inspector/checks/seo*; src/ax_web_inspector/checks/structure*; tests/ |
| SWU-05 | R07,R08 | viewport→UI·접근성 결과 | SWU-02 | src/ax_web_inspector/checks/ui*; tests/ |
| SWU-06 | R09 | 격리 Lighthouse runner→lab 성능·오류 결과 | SWU-01,SWU-02 | src/ax_web_inspector/checks/performance*; tests/ |
| SWU-07 | R11,R12 | 메뉴별 실제 dispatch→통합 점수·우선순위 | SWU-03,SWU-04,SWU-05,SWU-06 | src/ax_web_inspector/orchestrator*; tests/ |
| SWU-08 | R13 | 결과 모델→안전 HTML/PDF 출력 | SWU-07 | src/ax_web_inspector/report*; tests/ |
| SWU-09 | R14 | GUI→실제 실행/취소→결과·내보내기 | SWU-07,SWU-08 | src/ax_web_inspector/gui*; tests/ |
| SWU-10 | R15 | 패키지 실행→dependency preflight→설치/실행 오류 경로 | SWU-09 | packaging/; scripts/; tests/ |

R16 및 전수 테스트/독립 검수는 P2/출시 게이트. SWU-01 READY 후보; 실제 코드 확인 전 확정 금지.

## 상세 수용 기준
각 SWU는 [최종설계 v1.1](FINAL_BLUEPRINT.md)의 해당 REQ별 동작/오류·안전 계약을 적용하며 [판매가격·메뉴 매트릭스](COMMERCIAL_PRICING.md)의 독립/통합 범위와 일치해야 한다. 기존 ID·수용조건·실패이력(0) 유지. 문서 상세화만으로 READY/PASS/완료 승격하지 않는다.

## 2026-12-04 SWU-01 실제 코드 착수
- R01/R02 부분 구현: src/ax_web_inspector/scope.py (승인/정확 URL 범위, 공인 IP DNS/peer pin, TLS 검증 기본, GET/HEAD, redirect 재검사, robots/요청/시간/바이트 제한). tests/test_scope.py. 실제 외부 고객 사이트 접속 없음. 로컬 Python 3.13.5 unittest discover 11 PASS, compileall PASS; 테스트 전용 loopback override는 제품 코드에 없음. 코드 blob ce4d2fe2170ec2041cdf33b1493a24d6d714d91d / test blob a26652e18ee872183f133d25f66459dc8ab819c5 확인 조건.
- SWU-01 PARTIAL_IMPLEMENTATION; 0/10 완료 후보, 0/16 정식 검증, UNASSESSED. 실제 TLS, DNS/시간/바이트 적대 경로, robots 표준 호환, browser/Lighthouse egress 및 Windows 미검증. 쿼리·비승인 경로 보수적 차단은 초기 안전 범위이며 최종 기능 축소 아님. 직접 HTTP transport는 브라우저 격리 증명이 아님. 실사이트 실행/출시 HOLD.
- 다음: 안전한 자원 허용 모델, robots 호환, 브라우저/성능 네트워크 경계 실제 구현 및 최소 안전 검사, 독립 오프라인 분석 경로 준비. 실패 횟수 0(실제 코드 진전). 기준 HEAD ea93749ecc5deceba5f94366a164040032490b0e, 중앙 9ebfcae7551497f8ffbbbc19a83093549eae72b9. 가격/REQ/SWU/등록 상태 불변.

## 2026-12-04 SWU-02 실제 Chromium 관측 부분 구현
- src/ax_web_inspector/browser.py, tests/test_browser.py: Playwright Chromium의 developer-controlled in-memory synthetic HTML 렌더, 1280×720 / 390×844 관측, title/meta/H1/canonical/robots/link/image/alt/overflow 측정, JS 및 console/network 이벤트 개수 수집, 취소와 브라우저 자원 정리. live URL은 BrowserHold. HTTP status 미측정(null), live browser egress/실사이트/Lighthouse/Windows 미검증. 고객용 기능 완료 아님.
- 최초 로컬 .test URL navigation 실구현 시도 2 ERROR(ERR_BLOCKED_BY_ADMINISTRATOR), 해당 관리자 정책 우회하지 않고 about:blank의 메모리 fixture set_content로 재설계. 최종 로컬 전체 15 PASS, compileall PASS, 실제 Chromium 두 viewport 포함. 최초 실패 이력 보존(부분 경로 해결, 2+2 무진전 집계 대상 아님). code blob 2abd7ae73bf55e0a1004d21ed36a962d839844d4, tests blob 1b14cc83ba3a14f18a155ddc2061fc14a1eade68 일치 확인 조건.
- SWU-01과 02 PARTIAL_IMPLEMENTATION, 전체 SWU 완료 0/10, REQ 공식 검증 0/16, UNASSESSED. 다음 실제 안전 브라우저 네트워크 경계(별도 실행환경 검증/승인 필요), 승인된 resource scope 및 Lighthouse. 독립 실행 가능한 분석 기능 검토. 브랜치 기준 dd7fe4793d68d30e0307dbca96487814efdbc5cd; 중앙 9ebfcae7551497f8ffbbbc19a83093549eae72b9. 실사이트·출시 HOLD, 등록 없음.

## 2026-12-04 KST — 3개 실제 코드 웨이브, 합성 진단→보고서→GUI 연결
- 기능 SHA: 진단/메뉴 b0113f90edeaf8cdc6f3b41c150398b9f89c084e, HTML/PDF 103c679cffb5e5f83e2921b2cca11dee8232a814, GUI/CLI d9cdd626852b714c11f67f52cf0d5add8230a5a8. 원격 파일 9개 blob SHA와 로컬 테스트 소스 일치 확인.
- SWU-03/R04,R05: HTTP 상태 분류, 합성 링크 실패 판정, 실제 Chromium JS/console/image 관측 분류 및 정책상 차단 네트워크 NOT_RUN. SWU-04/R06,R10: 실제 HTML 파싱, title/description/H1/canonical/robots 규칙, 중복 메타, 승인된 링크 관계 그래프. SWU-05/R07,R08: desktop/mobile overflow 및 alt 규칙. SWU-07/R11,R12: 세 메뉴별 결과 분기, 근거 정렬/중복제거, 미측정 score=null. SWU-08/R13: 결과 스키마 검증, 스크립트 없는 HTML, 실제 Chromium PDF, result.json 및 SHA256 manifest, 새 출력 폴더/실패 상태. SWU-09/R14: 실제 Tk UI worker와 CLI self-test → 진단/결과 표/저장 연결, 취소 요청. SWU-10/R15는 런타임 사전점검 일부만, EXE 미구현. 모두 실제 합성 기능 부분 구현, 실고객 기능 완료가 아님.
- 로컬 Python 3.13.5 + Chromium + Xvfb: unittest 24/24 PASS, compileall PASS. 실제 Tk 버튼 invoke→검사→결과표→PDF 파일 확인. 최초 PDF 규칙명 정규식(h1) 오류 및 Page.pdf timeout 인자 불일치 수정 후 PASS; 실제 GUI 첫 실행 DISPLAY=:0 연결 실패, 새 Xvfb 가상 디스플레이 사용 후 PASS. 무진전 누적 실패로 집계하지 않음. 전체 GitHub CI 및 Windows/독립검수/라이선스 NOT_RUN. 합성 자료 외 외부 요청 없음.
- 기존 REA_Web@b90149fc85fbc68e4e13fbc2861a3189522d2cab 및 FFAX@ef8c14c91714c76d9e140f67485b8bb61fe1387a 브라우저/axe 관련 코드와 합성 수용 문서 검토. 실제 고객 사이트 egress 안전 증거 부재, 원천 코드 복사/권리 확정 없음. Playwright/Chromium 기존 설치 활용. Lighthouse/axe 신규 설치 없음.
- 다음 임계경로: SWU-01/02 승인된 리소스/요청 모델 및 브라우저 실제 격리(Windows 환경 검증), SWU-06 Lighthouse 동일 경계 및 실제 실행. 독립 보고/GUI 합성 경로 연결 완료하였으나 판매 기능 범위에는 실사이트/접근성 전체/Lighthouse/구매 권한/Windows EXE 및 권리 검증 잔존. 안전 경계 미검증 시 live HOLD. 사용자 개입/전문 Codex 또는 Work 지원은 별도 명시 승인 및 실행환경 확인. 금일 저녁 등록 신청 목표(사용자 최신 지시)이며 안전 게이트 생략 금지.
- P1 전체 완료 후보 0/10; SWU-01~05,07~10 부분 구현(09,10 구분: GUI 실제 합성 실행 / 사전점검 일부), SWU-06 미구현. P2 0/16 정식 수용, 공식률 UNASSESSED, C1~C3 UNASSESSED, RELEASE HOLD, 크몽 미등록. 가격 75,000/125,000/225,000원 유지. 제품 main/타 제품/운영/권한 불변.


## 2026-12-04 KST — scoped HTTP 실제 부분 기능 및 GUI/보고서 연결
- 코드 SHA: f93880cd704a62bcb82b834966244a8f30a1ad41 (scope/SEO/static CLI), dec2a4d0a5a405df22189443b4420995ae58d319 (HTTP 부분 보고서), 5d8d90c8616eeea22e9cf2ba09efd0e18983c809 (GUI). 변경 8개 파일 blob 및 로컬 소스 동일 확인. 기준 이전 HEAD 65fd9d6995abcddf2d232e1d24fdd87b0b7c2c1c, 중앙 cccfc68e8c72963648f2921967018c9e167eb1fb.
- SWU-01/R01,R02: 기존 robots 단순 파서의 wildcard/그룹 처리 불확실성을 보수적 차단으로 변경, matching group disallow 결합, 인코딩 경로/unsupported 패턴/속도 정책 거부, redirect 최종 URL 기록. 전체 RFC 호환은 미완료. SWU-03,04,07: static_scan.py 실제 ScopedTransport.fetch→HTTP/SEO/링크 분석→패키지별 PARTIAL 결과, 명시 --authorized --terms-checked --development-partial 필수, 미승인 페이지/차단 발생시 종료, 원격 JS 미실행. redirect 후 원래 URL 기준 HTML 분석을 하지 않음. 브라우저/성능/접근성 미측정. SWU-08: HTTP 모드 검증·수신 범위·거부 사유 표시, 기존 HTML/PDF 실제 렌더, 원문/URL 미저장, 명시 부분 결과/score=null. SWU-09: Tk GUI URL/권한·약관 체크→부분 HTTP worker→결과표/HTML/PDF 실제 연결.
- 로컬 Python 3.13.5/Chromium/Xvfb: 전체 기존+신규 unittest 30 PASS/0 FAIL/0 SKIP, compileall PASS. 실제 loopback HTTP transport는 테스트 전용 mock 정책(기존 fixture)에서, HTTP orchestration/GUI는 통제된 응답으로 실제 호출/렌더 검증. 실제 제3자 사이트/TLS/실 Windows/browser/Lighthouse egress, GitHub CI, 독립 기술·UI/UX 검수 NOT_RUN. 도구 blob 일치 검사 중 test_report.py의 개행 불일치 1건 수정하여 동일 SHA 확인; 기능 무진전 횟수 증가 없음. 새로운 유료 의존성/고객 데이터/권한/운영 변경 없음.
- **P1 완료 후보 0/10 (완료 단위 집계 0%, 실제 코드 부분 구현 9/10, 미구현 SWU-06 1개). P2 정식 수용 0/16 (REQ 집계 0%, P2_LOCKED). 공식 가중 구현/검증률 UNASSESSED.** 기존 REQ/SWU 분모와 가격 보존. C1~C3 UNASSESSED, RELEASE HOLD, 크몽 미등록. 30 PASS는 국소/합성 회귀 증거이지 판매 승인 아님.
- 다음 임계경로: SWU-01/02 브라우저/실제 네트워크 경계, SWU-06 Lighthouse 및 동일 경계. 기존 환경 관리자 제한 우회 금지. 안전·고난도 전문가 지원 후보 Codex (모델 MODEL_UNVERIFIED; 사용자 별도 승인 필요): repo/branch/code SHA 위, allowed_paths scope*, browser*, checks/performance*, 관련 tests/; 승인된 요청/redirect/DNS/실제 peer/서브리소스/브라우저 subprocess 경계 및 Windows에서 fail-closed 입증. 라이브 전송·Lighthouse·Windows 설치·고객 권리/GO 차단 유지. 나머지 GUI/보고서/패키징·메뉴 권한 실제 코드 후속. 사용자 목표 오늘 저녁 등록 신청은 보장되지 않음.


## 2026-12-04 KST — SWU-07/10 배포 프로필·실행 패키지 진전
- 실제 코드 SHA 8f1c5ef80b41d95e19df6fc7459262b90ac65136 (packaging/launcher.py, scripts/build_dev.py, tests/test_packaging.py), 9a64341feb8ec541e46d6bc01c21c5aca57c5618 (orchestrator_profile.py, orchestrator/static_scan/report/gui 및 build profile, test_profile.py), 최종 안전 수정 82c4542871ab87837c673ed211ff0d6cb753d27c (패키지 프로필 누락 시 fail-closed). 변경 코드 blob 일치. 이전 HEAD e9938993dfa52e7bb5729e320e445463b0839f59; 중앙 cb9a4e2f0e7fbc3f2da0d45d1e7f01b996980551.
- SWU-10/R15: 하나의 소스에서 실제 실행 가능한 개발용 PYZ 생성, SHA256 manifest, 기존 결과물 덮어쓰기 거부, Windows x64 PyInstaller onedir 빌드 스크립트 및 플랫폼/설치 의존성 사전검사, PE 헤더·해시 검증 코드. PYZ에서 실제 Chromium fixture→PDF 실행 PASS. Windows/PyInstaller는 환경 부재로 실제 EXE 생성 NOT_RUN; clean install/권리 미검증, 배포 승인 아님.
- SWU-07/R11: 빌드 시 STANDARD/DELUXE/PREMIUM 프로필 삽입, STANDARD·DELUXE 각각 독립 메뉴, PREMIUM 세 메뉴 접근, GUI/CLI/dispatcher/HTTP transport 호출 전/보고서 출력에서 범위 제어, 변조된 누락 프로필의 패키지 실행 차단. 개발 소스만 DEVELOPMENT 기본값. 이 방식은 배포 범위 제어이며 실제 결제/구매 검증·강한 DRM·권한 발급 증명이 아니다. 서명·외부 서버·실구매자 데이터/운영 키 없음. 상품 코드와 동일 기능 범위 유지, 기능 잠금/납품 정책 최종 승인 필요.
- 로컬 Python 3.13.5, Playwright 1.57.0, 실제 Chromium/Xvfb: 최종 전체 unittest 39/39 PASS, compileall PASS. 최초 PYZ namespace import FAIL 1건→ZIP directory entries 추가 후 해결; 프로필 누락 fallback 발견→안전 수정 후 신규 검사 PASS. 무진전 시도 누적 0. GitHub 전체 CI, Windows EXE, 실고객 사이트, Lighthouse, 독립검수 NOT_RUN. 추가 의존성 설치·유료·권한·Production/기존 상품 변경 없음.
- P1 전체 완료 후보 0/10(완료단위 0%, 부분 구현 9/10, SWU-06 미구현), P2 0/16(REQ 집계 0%, P2_LOCKED), 공식 가중률 UNASSESSED. C1~C3 UNASSESSED, RELEASE HOLD/미등록. 부분 구현 수/테스트 수를 완료율로 환산 금지. 가격 75,000/125,000/225,000원 불변.
- 남은 임계경로 SWU-01/02/06: 실 Chromium/Lighthouse의 실제 네트워크 경계와 Windows 검증. 환경 관리자 제한 우회 금지. 기존 직접 HTTP pinning 및 synthetic renderer로는 전체 브라우저 egress를 증명할 수 없다. 대안: (1) 승인된 scoped relay+브라우저 격리 (2) OS 수준 egress 강제; 검증/권한 비용 비교 후 Codex 기술 전문지원 요청 권고(실모델 MODEL_UNVERIFIED). 범위 scope*, browser*, checks/performance*, tests/, 기존 설계 R01~03/R09, DNS/peer/redirect/subresource·WebSocket/서비스워커 등 우회·공통 제한·취소/정리, Windows 실환경 fail-closed·Lighthouse 실행. 외부 사이트 접근/운영 권한 변경은 승인 범위 밖. SWU-10 Windows 빌드·패키지 실기기 인수 및 R12/R13/R14 잔여는 이어서 처리. 오늘 저녁 등록 신청은 목표이지 보장 아님.


## 2026-12-04 KST — SWU-05/06/09 Lighthouse 수신부·UI 관측·스레드 오류 수정
- 코드 SHA 1f0872908519e5b8688cefe2d15b2647585424dd (performance.py, test_performance.py, browser.py, checks/ui.py, test_browser.py), 1dfa7b6cd0db9249bae467cd55dee13602e9dd68 (gui.py, test_gui.py). 이전 HEAD db0e4432eb319e4bc41f04fa30f3bf62281b2bc8; 중앙 d5ca6f0233f005b651db04fa44de15029cb369d9. 7개 변경 파일의 Git blob과 로컬 검증 코드 일치.
- SWU-06/R09: 실제 로컬 JSON 파일→CLI→크기/스키마/대상 URL/버전/측정시각/설정/단위·유한 수치 검증→성능 지표 5종·접근성 audit 6종 정규화. 구매 메뉴 범위 체크, 원문 URL/민감값 비출력, 미측정 명시, 중복 키/오류 결과 거부. 소스는 LOCAL_LIGHTHOUSE_JSON_UNVERIFIED. 합성 LHR 파일과 실제 CLI 시험만 수행; Lighthouse 설치/실행·원본 LHR 호환성·통합 GUI/보고서·live 네트워크 경계 NOT_RUN/미구현. SWU-06 PARTIAL_IMPLEMENTATION, 기존 설계의 자동 실행 범위는 유지.
- SWU-05/R07,R08: 실제 Chromium 합성 fixture 두 viewport에서 24px 미만 조작 요소, 이름 없는 입력란/버튼, 문서 언어 누락 후보 측정 및 기존 결과 분기에 연결. 단순 휴리스틱이며 완전한 WCAG/accessible name 판정이나 전문가 UI 평가가 아님.
- SWU-09/R14: 전체 회귀 첫 실행 중 Tk Variable.__del__ / Tcl_AsyncDelete wrong thread로 프로세스 abort(exit 134). GUI worker를 데이터/동기화 객체만 참조하는 독립 함수로 전환, 결과 수신 후 join, 테스트의 GUI 객체 해제를 메인 스레드에서 수행. 재실행 전체 45/45 PASS(0 FAIL/0 SKIP), compileall PASS. 실제 Chromium/PDF/Tk·CLI 포함. 실패 후 수정 이력 보존, 무진전 시도 누적 증가 없음. Windows/실고객 웹·Lighthouse·GitHub 전체 CI·독립 검수 NOT_RUN.
- **P1 완료 후보 0/10, 부분 구현 10/10(기존 9→10), P2 정식 수용 0/16, P2_LOCKED, 공식 가중률 UNASSESSED.** 부분 구현을 완료로 집계 금지. C1~C3 UNASSESSED, RELEASE HOLD/미등록, 가격 75,000/125,000/225,000원 유지. 새 유료·권한·Production·타상품 변경 없음.
- 핵심 차단 SWU-01/02/06: 브라우저/Lighthouse의 실제 네트워크 연결과 안전한 실행 증거 부재. 현재 환경 Lighthouse 없음, Windows 환경 없음. Codex 전문 지원 권고(실모델 MODEL_UNVERIFIED; 별도 승인/실행 필요), 정확 repo/branch/code SHA 및 범위 scope*, browser*, checks/performance*, tests/, R01~03/R09; 실제 DNS/peer/redirect/subresource/우회 경계, 격리 Lighthouse 실행·취소, Windows에서 입증. 기존 환경 보안정책 우회 금지. 이후 통합 결과·보고서/GUI 연결 및 Windows EXE 빌드. 기존 16 REQ/10 SWU 및 출시 게이트 유지, 오늘 저녁 등록 목표 보장 아님.


## 2026-12-04 KST — SWU-01/07/08 HTTP 취소·PREMIUM 개선 우선순위
- 기능 SHA bd48ce57268c8efdd3acf94cf6f39898edb217af (scope.py/static_scan.py/test_scope_cancel.py), bbbbf89dee33e6a842f3ccde71f6726f3fd743f8 (orchestrator_priority.py/orchestrator.py/report.py/test_priority.py). 이전 HEAD 71d50f69264d78ccdab26fcca6031b676ffa1923; 중앙 ffd2b4b2be02ad1afc442aa42b44a46d660b4141. 변경 7개 blob SHA 로컬 시험 소스와 일치.
- SWU-01/R01,R02: ScopedTransport에 취소 콜백 연결, DNS 대기 polling/요청 간 대기 및 전후 취소 확인, 소켓 응답 중 취소/시간 한도 watchdog와 연결 전후 guard, 소켓/스레드 정리. 실제 지연 loopback 응답 테스트(테스트 전용 mock 주소 정책; 배포 예외 없음), 초기 CANCELLED 대신 TRUNCATED_RESPONSE 분류 오류 1건→read 직후 guard 추가 후 17/17 관련 PASS. OS DNS 작업 자체를 강제 종료하지 않으며, connect/TLS 적대경로와 브라우저 egress 완전성은 미검증. 실고객 사이트 미접속.
- SWU-07/08 R12/R13: PREMIUM 결과에서 중요도/확정 FAIL/영향 페이지 수 기준 우선순위 그룹화, 22종 한국어 개선 안내, 동일 규칙의 PC/모바일 중복 관측 묶음 및 원래 근거 보존. 미측정/오류 수 별도 표기, 점수 INCOMPLETE. HTML/PDF·JSON에서 검증된 원래 findings로 다시 계산(입력의 변조 우선순위 무시); STANDARD/DELUXE에서는 미노출. 관련 8/8 PASS, 실제 PDF 회귀 포함. 공식 가중 진단 점수·전체 live 기능·Lighthouse 연계 아직 미완료. 중요도 정렬은 설계에 맞춘 구현 선택이며 최종 가중치 승인 아님.
- 로컬 전체 `xvfb-run -a env PYTHONPATH=src python -m unittest discover -s tests -v` 51/51 PASS, 0 FAIL/0 SKIP, compileall PASS. 실제 Chromium/Tk/PDF/PYZ·loopback fixture 및 통제 응답 포함. GitHub 전체 CI, Windows EXE, Lighthouse 실행, 실고객 사이트, 독립검수 NOT_RUN. 외부 유료/고객정보/권한/Production 변경 없음. 이번 오류 수정 후 실코드 진전, 무진전 누적 증가 없음.
- P1 완료 후보 0/10, 부분 구현 10/10, P2 수용 0/16, 공식 가중률 UNASSESSED, P2_LOCKED, C1~C3 UNASSESSED, RELEASE HOLD/미등록. 가격 및 REQ/SWU 분모 불변.
- 기술 전문지원 요청 후보(제품 담당자): Codex, MODEL_UNVERIFIED, repo hibi89/Freelancer@product/ax-web-inspector@bbbbf89dee33e6a842f3ccde71f6726f3fd743f8, SWU-01/02/06 R01~03/R09. 직접 HTTP IP pinning과 offline renderer는 실제 Chromium/Lighthouse 격리 증명이 아니며, 현재 환경 관리자 정책과 Windows/Lighthouse 런타임 부재. scoped relay+브라우저 격리 vs OS 수준 강제 검토, 정책 우회 금지. 허용 경로 scope*, browser*, checks/performance*, 관련 tests/; 실제 peer/DNS/redirect/서브리소스/우회채널·공통 예산/취소·Windows fail-closed 및 실 Lighthouse 실행, 정확 SHA/증거 반환. 별도 사용자 승인/실행 필요; 유료/보안 설정/운영 변경/외부 사이트 접근 승인 아님. Windows 패키지 및 나머지 실제 결과 통합은 후속. 오늘 저녁 등록 신청 목표 보장 불가.


## 2026-12-04 KST — SWU-01/06/08/09 명시 승인 범위 UI 및 성능 자료 보고서 연계
- 실제 코드 SHA b84bd4b5bd87b740428fa676d4885763eecc83b0 (gui.py/test_gui.py), 49775a65cd8cde323091d9b03eee9a8677a98a98 (checks/performance_report.py, static_scan.py, report.py, test_performance_report.py). 이전 HEAD 364687e6b0dd41e14b88f8869c6982d194085132, 중앙 afa94944cdc0eaa13d24b1df095cb51d75d44893. 6개 Git blob 로컬 시험 소스 일치.
- SWU-01/09 R01/R14: 기존 GUI의 URL 변경 후 승인 체크가 남는 결함 수정. URL/추가 페이지/모드 변경 및 매 실행 시작 시 승인/약관 체크 초기화, 명시적 동일 출처 추가 페이지(총 10 이하), 실행 전 호스트·페이지 수·요청간격·시간/요청/바이트 상한 표시. 실제 Tk 버튼으로 미승인·타출처 거부(transport 미호출), 승인 3페이지 통제 응답→PDF 검사. GUI 4/4 PASS. 실제 외부 사이트 미접속, 브라우저 전체 격리 미완료.
- SWU-06/08 R09/R13: 기존 로컬 LHR 읽기→HTTP 부분 진단 CLI --lighthouse-json→JSON/HTML/PDF 보고서 연결, DELUXE/PREMIUM 전용, 최초 URL 대상 일치 및 파일 읽기 검증 후 HTTP 호출, 보고서 경계에서 자료 스키마 재검사·민감 필드 제거·원래 수치와 미측정 분리. 외부 가져온 자료는 LOCAL_LIGHTHOUSE_JSON_UNVERIFIED, 종합 점수/개선 우선순위 반영 금지, 강제 live_runner_verified=False/sale_approved=False, 자동 Lighthouse 실행 아님. 합성 LHR 및 통제 HTTP 결과에 실제 Chromium PDF 렌더링 2/2 PASS. GUI에서 LHR 파일 선택은 미구현. 이 연동은 선택적 보조 경로이며 기존 자동 실행 요구사항 대체 아님.
- 전체 로컬 실제 실행 `xvfb-run -a env PYTHONPATH=src python -m unittest discover -s tests -v` 54/54 PASS, 0 FAIL/0 SKIP, 20.900초(테스트 실행 측정값); compileall src tests scripts packaging PASS. 실제 Chromium/Tk/PDF/PYZ/loopback 및 통제 응답 포함. Windows EXE/실사이트 브라우저/Lighthouse/전체 GitHub CI/독립 감사 NOT_RUN. 추가 비용/권한/배포/타상품 변경 없음.
- **P1 완료 후보 0/10, 부분 구현 10/10, P2 0/16, P2_LOCKED, 공식 가중률 UNASSESSED.** C1~C3 UNASSESSED, RELEASE HOLD/미등록. 기존 가격·16REQ/10SWU 불변. 사용 가능한 도구에서 Codex 실제 실행 액션을 확인하지 못함. 제품 담당자 전문지원 후보를 실행으로 간주하지 않는다.
- CPAA: 남은 임계경로 SWU-01/02/06 브라우저/Lighthouse 네트워크 격리·실행, SWU-10 Windows 빌드 및 이후 전체 통합. 기존 환경 관리자 제한/권한 우회 금지. 현재 실행환경에서 주요 안전 증거를 확보하지 못했으므로 부분 기능을 완료로 승격하거나 지엽 기능을 무한 추가하지 않는다. Codex/Windows 승인된 실행환경으로 전문 지원 요청 권고(MODEL_UNVERIFIED, 아직 NOT_RUN), 정확 기준 제품 코드 49775a65cd8cde323091d9b03eee9a8677a98a98. 기존 R01~03/R09 및 allowed_paths scope*,browser*,checks/performance*,tests/ 유지. 실제 수용 기준/실패 이력 보존. 저녁 등록 목표 보장 불가.


## 2026-12-04 KST — SWU-08/R13 HTTP 실행 근거·보고서 저장 안전성
- 코드 SHA 0025a2562e9bb248f810e672e0984414982c646e, 이전 HEAD 75afa31806fbf8fb1f7adf200768c1a626cad722, 중앙 00a3396775ca7c783a63f1148305f45403df6ebd. report_evidence.py/static_scan.py/report.py/tests/test_report_evidence.py, 변경 blob 4개 로컬 시험 소스와 일치.
- 실제 HTTP 수집 경로에서 실행 ID·UTC 시작/종료/응답 관측 시각·규칙 버전·승인 입력 순서에 대응하는 URL SHA256 및 응답 상태/최종 페이지 ID 생성→보고서 경계 재검사→HTML/PDF/JSON 출력. 미수신은 null, 수신 수/시각/범위 불일치 거부. 원문 URL/응답/개인정보는 기록하지 않으며 digest는 익명성·외부 검증 보장이 아니다. 이전 결과 형식은 근거 미제공 명시. 완전한 live 브라우저/Lighthouse·페이지별 전체 근거 계약은 미완료.
- 고유 신규 폴더의 staging에서 파일 생성/해시 후 개별 원자적 rename, manifest 마지막 게시. PDF 생성 실패 시 신규 실행 폴더에 실패 manifest만 남고 기존 산출물 보존. 프로세스 강제종료/디스크 오류/Windows 환경에서 전체 트랜잭션 보장은 미검증.
- 실제 로컬 `xvfb-run -a env PYTHONPATH=src python -m unittest discover -s tests -v` 57/57 PASS, 0 FAIL/0 SKIP, 23.606초. 신규 3/3 PASS, compileall PASS. 실제 Chromium/PDF/Tk/PYZ/loopback 및 통제 HTTP 응답 포함. 실행 환경 Linux Python 3.13.5, Playwright 1.57.0, Chromium; Lighthouse/PyInstaller 미설치, Windows/전체 CI/실사이트/독립 감사 NOT_RUN. GitHub 반영과 판매 승인 별개.
- **P1 완료 후보 0/10, 부분 구현 10/10; P2 수용 0/16 (P2_LOCKED), 공식 가중률 UNASSESSED.** 기존 16 REQ/10 SWU 및 가격 75,000/125,000/225,000원 유지, C1~C3 UNASSESSED, RELEASE HOLD/미등록. 부분 코드/시험 수로 임의 완성률 산정 금지.
- CPAA: 실제 출시 임계경로 SWU-01/02/06 (Chromium/Lighthouse 안전 egress 및 실행), SWU-10 (실 Windows EXE) 미해결. 환경 제한 우회 금지. 이전 전문지원 요청 후보의 최신 코드 기준을 0025a2562e9bb248f810e672e0984414982c646e로 갱신; Codex 직접 실행 액션/실모델 미확인, NOT_RUN. 명시 승인된 환경에서 R01~03/R09 및 기존 allowed_paths에 한해 기술 지원 필요. 동일 차단 아래 지엽 기능 반복 개발 대신 실행환경 확보를 우선. 등록 목표는 보장 아님. main/타상품/권한/비용/Production 변경 없음.


## 2026-12-04 KST — SWU-01/03/09 명시 승인 정적 자원 검사 연결
- 실제 코드 SHA e7d9ecb89308626d5d2f29548a082e45a2067807; 기준 a0da9f4efefecbf995b690eafcbef6d2368d7e8c, 중앙 16e3c13cde09f8954b328d1b9fb0e155833fe804. scope.py/static_scan.py/gui.py/checks/behavior_resources.py/tests/test_resource_scope.py, 변경 blob 5개 로컬 검사 소스와 일치.
- R01/R02/R05/R14: 동일 출처의 명시 승인 페이지와 정적 자원 URL 범위를 별도 유지(자원 최대 40개, 페이지와 중복 금지, 기본 전체 요청/시간/바이트 예산 공유). 실제 ScopedTransport.fetch_resource→IP pin/robots/redirect 재검사/취소 경로, 정적 HTML img/script src 및 stylesheet href 분석→승인 목록과 교집합 조회→상태별 R05 결과/기존 보고서/GUI/CLI 경로. 미승인·정책 거부·미측정은 결함이나 PASS로 허위 표시하지 않음; 중복 조회 제거, 거부 후 추가 자원 조회 중단. STANDARD/PREMIUM만 자원 HTTP 검사, PREMIUM 우선순위 재계산. GUI에 자원 목록/승인 초기화 및 범위 수 표시, CLI --resource. CSS/JS 실제 실행·DOM 네트워크 상태·전체 자원 발견 아님. 외부 고객 사이트 미접속, OS 네트워크 격리 아님.
- 신규 국소 5/5 PASS, 기존 scope 관련 14/14 PASS. 실제 loopback fixture HTTP 요청 3회 공유 예산 소진→추가 자원 요청 미발생 확인(테스트에서만 IP/포트 모의, 제품 코드 예외 없음). 전체 `xvfb-run -a env PYTHONPATH=src python -m unittest discover -s tests -v` 62/62 PASS, 0 FAIL/0 SKIP, 26.250초. compileall src tests scripts packaging PASS. 실제 GUI 전체 회귀 포함, 새 자원 입력 자체의 별도 GUI E2E는 NOT_RUN. 실사이트 Chromium/Lighthouse/Windows EXE/전체 CI/독립검수 NOT_RUN. 환경 기존 무료 로컬 도구 사용; 비용·권한·Production·타상품 변경 없음.
- P1 완료 후보 0/10, 부분 구현 10/10; P2 수용 0/16, P2_LOCKED, 공식 가중률 UNASSESSED. C1~C3 UNASSESSED, RELEASE HOLD, 크몽 미등록, 기존 가격/REQ/SWU/이력 불변. 자원 전송 경계 구현은 실브라우저 안전 증명의 일부일 뿐 전체 SWU 완료 아님.
- CPAA 다음 임계경로 SWU-01/02/06 실 Chromium/Lighthouse 격리·자동 실행 및 SWU-10 Windows 실제 빌드. 현재 Linux 환경 Chromium 존재, Lighthouse/PyInstaller/Windows 실행 환경 없음. 브라우저 관리자 정책 우회 금지. Codex 직접 실행/모델 미확인 NOT_RUN; 전문지원 요청 후보의 기준 코드 SHA를 e7d9ecb89308626d5d2f29548a082e45a2067807로 갱신. 승인된 환경에서 실제 격리·실행 검증 필요. 부분 기능 무한 추가하지 않으며 저녁 등록 목표 보장 불가.


## 2026-12-04 KST — SWU-07/08 R12 점수 경로 및 SWU-06/09 R09/R14 측정 완료 판정
- 이전 Windows 실행 증거 기준 Luna 통합 HEAD `d8d5eb3cf8222fe55dd6224c55a19df8f2c6e677`, 점수 코드 HEAD `178f68d902157b3632e3ca289c93d05f1fe89d1c`, 이번 시작 HEAD 동일, 최신 중앙 정책 `1e312b53c35ce405c9eb6b905054036bad1bb65e`, 이번 코드 HEAD `c1ca72ce355ce2c4b37e862d4526dc17c43284ec`.
- 사용자 직전 제안 직후 ㄱ을 R04~R10 동일 가중치 승인으로 해석하여 기록. orchestrator_score.py + dispatcher/static_scan/report/layout: 명시 슬롯 분모, 분야별 동일 1/7, WARN/FAIL 0, 누락/충돌/취소/합성/정적/근거 미충족 점수 차단. 완전한 범위 관측 시 제한된 카탈로그의 개발 후보 점수만 제공, 전체 룰·lab 기준 최종 수용 및 출시 미승인. 고객 사이트 전체 등급·공식 제품 완성률 아님. 신규 점수 테스트 5개 이번 회차 재실행 PASS.
- performance_status.py → performance.py / orchestrator.py / gui.py / report.py: 5종 지표 정확 ID·단위·수치, 페이지별 전체 측정 및 경로 오류 0 확인, 누락·빈 run 목록·중복·취소·차단 시 full self-test 성공 금지, R09 aggregate 미완료 NOT_RUN, 보고서/CLI 측정 수·누락 목록·경로 오류 카운터 표시. 전 지표 미측정 시 고정 allowlist 사유 코드 MISSING/AUDIT_ERROR/FORMAT/VALUE 또는 기존 혼합 일반 코드; URL/원문 에러 노출 없음. 기존 DELUXE 간헐 오류 근본 원인은 UNCONFIRMED, 재시도 우회 없음, 실제 수정 후 Windows 재현 필요.
- 실제 Linux Python 3.13.5 국소 unittest 11/11 PASS(신규 performance 6, 이전 score 5), compileall PASS(국소 소스). 테스트한 원격 동일 blob performance_status.py `307ccdf72b99977e0f7c6d845a64f2894ea2745e`, tests/test_performance_status.py `2e8ded8a03d20eecaf4b556ac4c350c689c39df7`, orchestrator_score.py `ed5427b70e75d1189562db40d3714087c5037233`, tests/test_score_gate.py `942728a22e32631e93913aa2ba4c4a7c6d0dcc1b`. 통합 변경 performance.py `1b9ab425fa9b2c69ead5cdcc97724f2e6b7dafb4`, orchestrator.py `677ef0f94b4b42053a62631cc1354dd3c84d7466`, gui.py `de6255b1d784416bd4270e7dc843ca6c6c42d83e`, report.py `d584c914591cdcb4839cd37ff20374584e5ea3ae` 원격 readback 일치, 전체 호출/GUI/PDF/회귀/Windows 재빌드 NOT_RUN. GitHub git DNS 실패 재확인, 현재 Node 22.16.0/Windows 부재. 이전 Luna EXE 및 132 PASS는 이전 SHA의 보고된 실환경 증거로만 유지.
- P1 부분 구현 10/10, 전체 완료 후보 0/10, P2 정식 수용 0/16, 공식 UNASSESSED. 동일 가중치 승인은 제품 공식 진척 가중치 승인과 별개. 누락 배포 고지 4건·실환경 격리·클린 고객 환경·EXE 취소/재빌드·전체 기능·독립 기술/보안 및 UI/UX 검수 잔여. Luna 실환경 역할로 실제 Windows 재현/고지 확인을 요청하는 것이 다음 차단 해소, 현재 추가 실행 NOT_RUN. 비용·권한·원본·운영·가격 불변, RELEASE HOLD, 크몽 미등록. 복구 기준 이번 시작 HEAD.


## 2026-12-04 KST — SWU-09 R14/R13 GUI 증거 연결, SWU-10/R16 배포 고지 재검사
- 시작 HEAD `07038324e13ed86f5d0effba92cf26737cd0feff`, 중앙 정책 `1e312b53c35ce405c9eb6b905054036bad1bb65e`, 코드/테스트 HEAD `6cd33893312b7ad71f8fb7f88c1653a2e34e9241`.
- gui_results.py: 패키지/진단 모드·수신/취소/실패·PREMIUM 관측 점수 후보 또는 INCOMPLETE를 표시, 화면 크기와 기존 결과/중요도/페이지/REQ 결합 필터 및 초기화, 원래 관측 행의 안정 ID로 검사 ID·직접 근거·기록 시각 표시. gui.py 3개 실행 경로에 validate_result 선행 연결, GUI 및 HTML/PDF/JSON 동일 검증 모델 사용. 미기록은 미기록, 판매 승인 아님.
- gui_actions.py: 합성 브라우저 보고서 저장 상태도 명시적 열기 지원; 승인한 상위 폴더 안 실행 디렉터리/일반 파일 확인, reparse/symlink 거부, 실제 SHA256을 manifest와 비교(파일별 128MiB 한도), 변조/누락 시 열기 거부. manifest 자체는 서명되지 않아 외부 신뢰 또는 경쟁적 로컬 변경에 대한 보안 보증 아님. 기존 test_gui_actions의 가짜 0 해시 fixture 실제 해시로 수정.
- scripts/license_inventory.py: 빈 고지 및 자체 생성 inventory 제외, 누락 패키지의 정확 이름/버전/선언/경로 및 컴포넌트 표시. read-only `python -m scripts.license_inventory --bundle <기존 onedir 경로>` 신규 CLI(누락 시 exit 2, 원본 manifest 유지, issue 0이어도 rights UNASSESSED). 기존 Chromium/3 npm 고지 누락 자체는 아직 해결되지 않음; 실제 원본 버전/권리 확인 필요.
- Linux Python3.13.5 실제 신규 unittest 9/9 PASS, 0 SKIP/FAIL, Xvfb 실제 Tk 선택/필터 포함, 국소 compileall PASS. 정확 로컬/원격 blob gui_results.py `308a7eadf50a4b2e354933743ad8759025c04ee1`, tests/test_gui_results_trace.py `7b6ba735718eeec0eee6682eb5fac1bd63e40a29`, gui_actions.py `b93147d46d0746763cf079ac3931df0b88d7d39a`, tests/test_gui_report_integrity.py `36d0cf1a23190ab6cc37cdcb9741ae6b1d617bf9`, license_inventory.py `65c396a01e7581769481c1f62d611d2b0d89663b`, tests/test_license_review.py `9965165f574e8cb08000138dbc5f41abb92f8197`. gui.py `8d3c9de3dc4755a152dfc548c9e42af203ce6d10` 및 test_gui_actions.py `fc08051f59def9a76924123ffc6a44f403474c0f` 원격 readback만, 전체 caller/통합/기존 회귀 NOT_RUN. 전체 clone DNS 차단.
- P1 부분 구현 10/10, 완료 후보 0/10, P2 0/16, 공식 UNASSESSED. 다음 실환경 게이트 Luna EH: 최신 HEAD에서 전체 unittest, Windows onedir 재빌드, 동일 승인 합성 3메뉴 self-test-full 및 DELUXE 반복 실행(실패 기록 보존), 보고서/GUI 및 취소, 위 CLI로 실제 Chromium 및 @puppeteer/browsers·puppeteer-core·speedline-core 고지/정확 버전 원본 확인, 권리 미확인 시 HOLD. 기존 Windows SHA 및 132 PASS는 새 코드 증거가 아님. 비용/권한/원본/가격/운영 변경 없음, RELEASE HOLD, 크몽 미등록. 독립 기술·보안 및 UI/UX 검수 NOT_RUN.
