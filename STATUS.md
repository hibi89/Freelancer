# AX Web Inspector STATUS — 2026-12-04 KST
- 상품 방향·3개 제안가 사용자 승인, 설계 초안/작업 큐 작성. 원본 기준 main 4982ce06cc0e74cbb45fc161b03051b8e0fe2db7, 중앙 정책 기준 20c88e3af60248e931f80ebab391535b5bb44ae4.
- P1 0/10 SWU 구현 후보, P2 0/16 REQ 검증 (제안 분모, 공식 가중률 UNASSESSED). 코드 구현/실제 검사 NOT_RUN, C1/C2/C3 UNASSESSED, RELEASE HOLD, 크몽 미등록.
- 다음 READY: SWU-01 (네트워크 범위 안전). 후속 의존 큐 docs/SWU_QUEUE.md. REA_WEB/FFAX 실제 소스·권리 검토 필요. 신규 독립 개발 repo 생성·상용 배포·비용·권한 변경 없음.
- 정본 docs/FINAL_BLUEPRINT.md; 실행 대상 이 상품 branch, 기존 main/다른 product 브랜치 불변.

## 2026-12-04 상세설계 및 판매가격 보강
- 설계 v1.1과 [판매가격·납품 정책](docs/COMMERCIAL_PRICING.md) 저장. 75,000 / 125,000 / 225,000원 유지. 기존 16 REQ·10 SWU 보존, 분모/상태 불변.
- 문서-only; 구현/검증 NOT_RUN, C1~C3 UNASSESSED, RELEASE HOLD/미등록. 기준 350315d6af4b5cf2c2aab900731f24e6f82d8e67; 중앙 a767d36d7e603f3f6599e6bfd2b1a56288075634. 가격·기능 방향 외 상세 기술값/지원 조건은 제안 및 검증·승인 대상.

## 2026-12-04 SWU-01 실제 코드 착수
- R01/R02 부분 구현: src/ax_web_inspector/scope.py (승인/정확 URL 범위, 공인 IP DNS/peer pin, TLS 검증 기본, GET/HEAD, redirect 재검사, robots/요청/시간/바이트 제한). tests/test_scope.py. 실제 외부 고객 사이트 접속 없음. 로컬 Python 3.13.5 unittest discover 11 PASS, compileall PASS; 테스트 전용 loopback override는 제품 코드에 없음. 코드 blob ce4d2fe2170ec2041cdf33b1493a24d6d714d91d / test blob a26652e18ee872183f133d25f66459dc8ab819c5 확인 조건.
- SWU-01 PARTIAL_IMPLEMENTATION; 0/10 완료 후보, 0/16 정식 검증, UNASSESSED. 실제 TLS, DNS/시간/바이트 적대 경로, robots 표준 호환, browser/Lighthouse egress 및 Windows 미검증. 쿼리·비승인 경로 보수적 차단은 초기 안전 범위이며 최종 기능 축소 아님. 직접 HTTP transport는 브라우저 격리 증명이 아님. 실사이트 실행/출시 HOLD.
- 다음: 안전한 자원 허용 모델, robots 호환, 브라우저/성능 네트워크 경계 실제 구현 및 최소 안전 검사, 독립 오프라인 분석 경로 준비. 실패 횟수 0(실제 코드 진전). 기준 HEAD ea93749ecc5deceba5f94366a164040032490b0e, 중앙 9ebfcae7551497f8ffbbbc19a83093549eae72b9. 가격/REQ/SWU/등록 상태 불변.

## 2026-12-04 SWU-02 실제 Chromium 관측 부분 구현
- src/ax_web_inspector/browser.py, tests/test_browser.py: Playwright Chromium의 developer-controlled in-memory synthetic HTML 렌더, 1280×720 / 390×844 관측, title/meta/H1/canonical/robots/link/image/alt/overflow 측정, JS 및 console/network 이벤트 개수 수집, 취소와 브라우저 자원 정리. live URL은 BrowserHold. HTTP status 미측정(null), live browser egress/실사이트/Lighthouse/Windows 미검증. 고객용 기능 완료 아님.
- 최초 로컬 .test URL navigation 실구현 시도 2 ERROR(ERR_BLOCKED_BY_ADMINISTRATOR), 해당 관리자 정책 우회하지 않고 about:blank의 메모리 fixture set_content로 재설계. 최종 로컬 전체 15 PASS, compileall PASS, 실제 Chromium 두 viewport 포함. 최초 실패 이력 보존(부분 경로 해결, 2+2 무진전 집계 대상 아님). code blob 2abd7ae73bf55e0a1004d21ed36a962d839844d4, tests blob 1b14cc83ba3a14f18a155ddc2061fc14a1eade68 일치 확인 조건.
- SWU-01과 02 PARTIAL_IMPLEMENTATION, 전체 SWU 완료 0/10, REQ 공식 검증 0/16, UNASSESSED. 다음 실제 안전 브라우저 네트워크 경계(별도 실행환경 검증/승인 필요), 승인된 resource scope 및 Lighthouse. 독립 실행 가능한 분석 기능 검토. 브랜치 기준 dd7fe4793d68d30e0307dbca96487814efdbc5cd; 중앙 9ebfcae7551497f8ffbbbc19a83093549eae72b9. 실사이트·출시 HOLD, 등록 없음.
