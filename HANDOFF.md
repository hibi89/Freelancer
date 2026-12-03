# AX Web Inspector HANDOFF — 2026-12-04 KST
1. 임무: 웹사이트 종합 진단 CAT-01, 하나의 로컬 프로그램/3개 메뉴.
2. 승인: 상품 방향 및 가격 75000/125000/225000원, 별도 상업 GO 아님.
3. 산출: 설계·REQ·SWU 큐·상태 문서. 코드/CI/브라우저/실 Windows 검사 NOT_RUN.
4. 상태: P1 0/10 후보, P2 0/16 후보, 공식률 UNASSESSED, C1~C3 UNASSESSED, RELEASE HOLD/미등록.
5. 차단: REA_WEB/FFAX 코드·재사용권 미검증, Playwright/Lighthouse 배포 의존권, 안전 탐색 구현 및 clean install 필요.
6. repo hibi89/Freelancer, branch product/ax-web-inspector, 생성 기준 main 4982ce06cc0e74cbb45fc161b03051b8e0fe2db7, 중앙 기준 20c88e3af60248e931f80ebab391535b5bb44ae4; 이후 최신 원격 HEAD 조회.
7. Production 미적용, 서버/API 비용 없음 목표, 실제 비용/성능 UNMEASURED.
8. 기존 main·다른 브랜치·고객 원본·권한·비밀·등록이력 보존; Git 복구 기준 4982ce06cc0e74cbb45fc161b03051b8e0fe2db7.
9. 다음: 정책/REQ 확인→SWU-01 안전 탐색→독립 READY 웨이브; P1/P2 분리, 2+2 적용. 실제 구현 전 재사용 및 대상 환경 확인.
10. 목표 12/05 등록 신청, 실제 검증/권리/사용자 GO에 종속. 중앙 신규 브랜치 원장 별도 readback 필요.

## 최신 상세화 인계 (2026-12-04)
설계 v1.1 및 [판매가격·납품 정책](docs/COMMERCIAL_PRICING.md)을 먼저 읽고 R01~R16 및 기존 SWU-01~10 기준으로 구현. 상품 브랜치 중앙 등록 readback 완료(a767d36d7e603f3f6599e6bfd2b1a56288075634), 상세화 이전 제품 HEAD 350315d6af4b5cf2c2aab900731f24e6f82d8e67. 구현0/10·검증0/16·공식률 UNASSESSED·RELEASE HOLD. 다음 안전 SWU-01, 코딩/실검사 NOT_RUN. 신규 제품 등록/가격 공개/실판매 GO 아님.

## 2026-12-04 SWU-01 실제 코드 착수
- R01/R02 부분 구현: src/ax_web_inspector/scope.py (승인/정확 URL 범위, 공인 IP DNS/peer pin, TLS 검증 기본, GET/HEAD, redirect 재검사, robots/요청/시간/바이트 제한). tests/test_scope.py. 실제 외부 고객 사이트 접속 없음. 로컬 Python 3.13.5 unittest discover 11 PASS, compileall PASS; 테스트 전용 loopback override는 제품 코드에 없음. 코드 blob ce4d2fe2170ec2041cdf33b1493a24d6d714d91d / test blob a26652e18ee872183f133d25f66459dc8ab819c5 확인 조건.
- SWU-01 PARTIAL_IMPLEMENTATION; 0/10 완료 후보, 0/16 정식 검증, UNASSESSED. 실제 TLS, DNS/시간/바이트 적대 경로, robots 표준 호환, browser/Lighthouse egress 및 Windows 미검증. 쿼리·비승인 경로 보수적 차단은 초기 안전 범위이며 최종 기능 축소 아님. 직접 HTTP transport는 브라우저 격리 증명이 아님. 실사이트 실행/출시 HOLD.
- 다음: 안전한 자원 허용 모델, robots 호환, 브라우저/성능 네트워크 경계 실제 구현 및 최소 안전 검사, 독립 오프라인 분석 경로 준비. 실패 횟수 0(실제 코드 진전). 기준 HEAD ea93749ecc5deceba5f94366a164040032490b0e, 중앙 9ebfcae7551497f8ffbbbc19a83093549eae72b9. 가격/REQ/SWU/등록 상태 불변.
