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
