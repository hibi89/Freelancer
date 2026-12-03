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
