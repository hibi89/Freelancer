# AX Web Inspector — 웹사이트 종합 진단 최종설계 v1.1 — 상세 구현 기준안
2026-12-04 KST · CAT-01 / WEB-01, WEB-03, WEB-04, WEB-05 · 사용자 승인 상품 방향, 신규 설계·구현 후보. 기존 REA_WEB/SITECRAFT 재구축 서비스와 분리: 본 상품은 고객이 직접 반복 사용하는 진단 프로그램이며 재구축·수정 용역이 아니다. REA_WEB 및 FFAX 코드는 권리·실제 호환성 확인 전 복사하지 않는다.

> **[OWNER-EXECUTION-ROLES-V3.2-20261205 · ACTIVE · 사용자 확정 · AX WEB INSPECTOR]** 중앙 [§0J](https://github.com/hibi89/hackathon-command-center-2026/blob/c2640f8a00e21a4061c3f7408633a635bc1e9644/docs/strategy/OWNER_DEV_EXECUTION_CANONICAL_20261116.md) / [§0E](https://github.com/hibi89/hackathon-command-center-2026/blob/c2640f8a00e21a4061c3f7408633a635bc1e9644/docs/strategy/GPT6_HIGH_STANDARD_WORK_UNIT_20261117.md). 기존 V3/V3.1의 Sol Max 정규 감사 2회 의무 배정을 폐기한다. High P0/P1 설계·실제 코드 구현·통합·P2 총괄/수정·사전감사·인수, Luna EH 실제 PC 빌드/실행·오류 재현·전체 검증, 이후 **Codex Luna EH 새 세션 A 독립 기술·아키텍처·코드·보안 감사와 새 세션 B 독립 UI/UX 감사**를 동일 고정 SHA에서 별도 실시한다. 두 감사는 기존 구현/검증 채팅과 분리, 읽기/검사와 결함 반환 중심, 감사 세션에서 제품 코드 수정 금지. 직접 작성/수정한 범위 자기검수는 독립 PASS 아님. 별도 세션 자체가 품질·독립성 보장은 아니며 실제 증거와 수용조건 충족 필요. 확보 불가 시 HOLD. High 수정·Luna 재검증·필요 독립 재감사 및 High 최종 인수 후 사용자 GO → Luna 크몽 등록. 기존 필수 P1/P2 진입·CI·실환경/GUI·보안·권리·기존 감사 지적 및 REQ/SWU 수용조건 유지. 선행 필수 FAIL/NOT_RUN/미해결 차단은 정규 감사 진입 보류. Sol Max는 High/Luna가 실제 진전 불가능한 난제에만 제품 담당자가 실패/원인/대안·예상 순이익·정확 SHA/REQ/SWU/허용경로/안전·승인과 함께 사용자 승인 후 일회성 전문지원 요청. 일반 2+2·격리·재설계·SOLMAX_BATCH_PENDING 이력 유지, 자동 호출 금지. 고위험 임계경로는 무리한 실패 반복 없이 안전한 자체 진전 불가 입증 후 기존 승인 예외. Sol Max 직접 수정 범위도 Luna 별도 독립 감사 대상. 기존 증거 보존 및 동일 SHA/빌드 입력·영향 확인 후 재사용. MODEL_UNVERIFIED/NOT_RUN/UNMEASURED 구분. 주 1개 기본·최대 2개, 50% 가격 및 상품화 사전 게이트·RELEASE HOLD 유지.

> **[OWNER-KMONG-WEEKLY-QUALITY-20261205 · ACTIVE · 사용자 확정]** [중앙 정본 §0J](https://github.com/hibi89/hackathon-command-center-2026/blob/424fffa2c04f9d3a4bd5c091170c6b1b1dedc2c4/docs/strategy/OWNER_DEV_EXECUTION_CANONICAL_20261116.md) / [SWU §0E](https://github.com/hibi89/hackathon-command-center-2026/blob/424fffa2c04f9d3a4bd5c091170c6b1b1dedc2c4/docs/strategy/GPT6_HIGH_STANDARD_WORK_UNIT_20261117.md). 크몽 상품화 주간 기본 1개, 최대 2개 고유 상품(게시 단위), 기존 이틀당 1개·주 3개 속도 목표 및 그 전제의 일정은 현행 확약으로 사용하지 않는다. 품질·권리·보안·필수 검사 미충족 시 이월, 기능 축소·진척 부풀리기·강제 출시 금지. 적정가 평가의 50% 판매 정책 및 기존 상품별 가격 유지. High 핵심 BE 수직 구현 직후 Luna EH 최소 실행물 조기 실환경 검증 → High 호환성 수정·나머지 BE/FE 구현·통합 → Luna 전체 P2 및 High 수정·재검증 → V3.2 선행 게이트 충족 후 Luna EH 별도 세션 A/B 독립 기술·보안 및 UI/UX 두 감사 → High/Luna 최종 재검증·인수 → 사용자 GO 후 등록. AXWI는 이미 전체 실환경 검증 단계이므로 초기 구현 재시작 없이 현 Luna 검증을 유지한다. 기존 필수 CI·안전·권리·승인·SWU/REQ·2+2·임무 잠금 유지. 현재 소스·빌드 입력·요구조건·가격·감사 증거·출시 HOLD 불변. 정책만 변경, 제품 진척 +0, 효율 UNMEASURED.

## 상품 구성 (원)
| 메뉴 | 시장 적정가 추정 | 제안 판매가 50% | 기능 |
|---|---:|---:|---|
| STANDARD | 150000 | 75000 | 접속·깨진 링크·이미지·JS·네트워크 오류 |
| DELUXE | 250000 | 125000 | SEO·모바일·UI·접근성·성능·사이트 구조 |
| PREMIUM | 450000 | 225000 | 양쪽 통합·종합 점수·개선 우선순위·통합 보고서 |
공통: HTML/PDF 보고서, 한글 GUI, URL 입력, 로컬 실행, 재사용. 3개의 별도 제품 개발 금지. 유료 API·서버·GPU 필수 없음으로 설계. 가격은 유사 서비스 참고 추정이며 플랫폼 수수료·실제 판매 및 기능 잠금/납품 범위는 검증·GO 전 미확정. 세 메뉴 독립/통합 구조 유지. 기존 14개 기능 가격표와 구분.

## 설계 비교
A. 클라우드 SaaS: 운영/개인정보·비용·배포 의존, 배제. B. 로컬 Python GUI + Playwright Chromium + 별도 Node/Lighthouse 프로세스: 무료 도구·객관적 진단·고객 반복 실행, 채택. C. HTTP 정적 검사만: 가볍지만 JS/동작/성능 수용 불가, 보조 기능만. Playwright·Lighthouse 자체 라이선스 및 실제 배포 의존성/브라우저/폰트 확인 필요. REA_WEB·FFAX는 재사용 후보이며 코드 검토 NOT_RUN. 설치 크기·실행 성능은 UNMEASURED. 사용자 PC Windows 11/저사양 환경을 고려해 브라우저 직렬 실행 및 제한된 크롤링.

## 아키텍처·실행 계약
GUI/CLI → ScopePolicy → ScanPlan → BrowserRunner / LighthouseRunner → Behavior/SEO/UI/Accessibility/Performance/Structure checks → EvidenceResult → PackageOrchestrator → ReportWriter. 결과 모델: run_id, target, scope, check_id, status(PASS/FAIL/WARN/NOT_RUN/ERROR), severity, evidence, observed_at, tool_version, limitations. 실행마다 격리 임시 브라우저 프로필; 저장된 쿠키·계정 미사용. 네트워크 요청/redirect/subresource 차단·실제 DNS 연결 경계 검증 실패 시 안전 종료. 읽기 전용 허가된 공개 사이트만, robots/약관·rate limit 존중. 로그인, POST/결제/삭제, 취약점 공격, CAPTCHA 우회, 대량 크롤링, 원사이트 변경 금지. 기본 제안 동시성 1, 페이지 10개, 동일 허가 호스트만, 페이지 timeout 30초, 총 10분; 값은 실제 테스트 후 승인 범위로 고정. 외부 자원 검사 필요 시 별도 권한·제한. 테스트는 네트워크 격리된 fixture 또는 승인 사이트만; 테스트용 loopback 예외는 배포 모드에서 불가.
보고서는 스크립트 없는 안전 HTML, PDF 로컬 생성; URL query/토큰/쿠키/PII 로그 금지. 증거 없는 항목 PASS·100점 처리 금지. 자동 UI/접근성/SEO는 객관적 측정이며 전문가 디자인 평가·검색순위·모든 업무 기능·실사용자 지표·무결점 보증 아님.

## REQ 고정 후보
| ID | 기능 | 수용 조건 |
|---|---|---|
| R01 | URL·범위 승인 | HTTP(S) URL·고객 허가 확인, 실행 전 허용 host·페이지 수·속도 표시; 거부·취소 처리 |
| R02 | 안전 탐색 경계 | 사설/loopback/link-local/metadata·비HTTP·비허가 리디렉션 차단; DNS 및 실제 연결 경계 검증; 읽기 전용, 인증/폼 제출 금지 |
| R03 | 진단 실행기 | Playwright 실제 Chromium, 제한된 페이지 탐색, timeout/취소/실패 격리, 오프라인 합성 사이트 테스트 |
| R04 | 접속·링크 검사 | HTTP 상태/리디렉션/깨진 내부 링크, 제한·실패 사유; 일시 오류와 확정 오류 구분 |
| R05 | 리소스·JS 검사 | 이미지 로딩 실패, 콘솔/JS·네트워크 오류, 요청별 증거 및 민감정보 삭제 |
| R06 | SEO 검사 | title/meta/heading/canonical/robots/링크 구조 등 관찰 가능한 항목, 검색 순위 보장 금지 |
| R07 | 모바일·UI 검사 | 정해진 desktop/mobile viewport, overflow·가로 스크롤·터치 영역 등 객관적 UI 검사 |
| R08 | 접근성 검사 | Lighthouse/DOM 기반 접근성 검사, 자동 탐지 한계와 수동 검사 필요 항목 표시 |
| R09 | 성능 측정 | Lighthouse 로컬 lab 측정, 환경·버전·측정 조건·실패 표시, 실사용자 지표/순위 보장 금지 |
| R10 | 사이트 구조 검사 | 허용 범위 sitemap/내부 링크 관계, 고아 페이지는 관측 범위에서만 추정 |
| R11 | 독립 패키지 선택 | STANDARD=R04/R05, DELUXE=R06~R10, PREMIUM=양쪽 및 R12; 동일 코어·독립 메뉴, 각 범위 검증 |
| R12 | 통합 점수·우선순위 | 측정 가능한 항목의 명시 가중치·분모, 미측정 제외 또는 불완전 표시, 중복 제거·개선 제안 |
| R13 | 증거·보고서 | HTML/PDF 보고서, URL/시각/검사 버전/근거/재현 방법/제약; 악성 HTML escape·URL 마스킹; 원본 불변·새 폴더 출력 |
| R14 | 한글 GUI·실행 제어 | URL/패키지/범위/실행·취소/진행/결과/보고서 저장; 실패와 부분 결과 구분 |
| R15 | Windows 배포 | 단일 코드베이스 패키징, 필요 브라우저/런타임 설치·버전 고정/진단, Windows 10/11 대상 실제 깨끗한 환경 설치·실행 |
| R16 | 무료·권리·고객 재현 | C1~C3 실제 확인, 배포 의존성 LICENSE/NOTICE, 계정/유료 API 없이 핵심 작동, 설명서·지원/환불 범위·GO |

## 검증·판매 게이트
P1 각 SWU 실제 caller→callee 및 오류 경로, 최소 syntax/type/smoke와 권한/네트워크·원본 안전 검사 즉시. P2 구현 후보 100% 및 고유 게이트 이후 High 총괄·Luna 실환경 전체 Windows/브라우저·회귀·보안·보고서·UI 검증 → High 일반 결함 수정·Luna 재검증 → 선행 필수 검사/차단 해소 증거 확보 후 Luna EH 동일 기준 SHA 별도 새 세션 A 독립 기술/보안 및 B 독립 UI/UX 검수 → High 수정·Luna 재검증·필요한 독립 재검수·High 최종 인수. [중앙 V3.1 §0J](https://github.com/hibi89/hackathon-command-center-2026/blob/1ce7b9601c55163b16bb801160ee540b019f43f6/docs/strategy/OWNER_DEV_EXECUTION_CANONICAL_20261116.md). 기존 고위험 조기 전문지원·즉시 안전검사·사용자 GO 유지. 테스트 fixture: 깨진 링크, 404/500, 이미지 오류, JS throw, network error, 잘못된 meta, overflow, 접근성 결함, timeout, redirect/private IP 차단, 악성 HTML 보고서 escape, 부분 실패·취소·출력 충돌, 세 메뉴 격리/통합. 실제 지원 Windows 10/11 clean install·Defender/SmartScreen 안내·브라우저/Lighthouse 버전·사용자 PC 성능 검증. 외부 실사이트 접근은 허가 후. C1 무료 구현, C2 합법 배포, C3 고객 동일 실사용 각각 VERIFIED와 사용자 GO 이후만 판매. 기존 전체 P1/P2·독립검수 정책 우선. 12/04~12/05 등록 신청 목표는 일정 가설, 등록완료/판매 보장 아님.


## 상세 설계 v1.1 — 실행·데이터·화면·수용 계약
2026-12-04 KST. 기존 R01~R16, SWU-01~10, 패키지 기능과 가격을 그대로 유지하고 구현에 필요한 세부 사양을 확장한다. [판매가격 및 납품 정책](COMMERCIAL_PRICING.md). 새 수치·기술 선택은 구현 후보이며 안전/사용자 승인에 따라 확정한다.

### 1. 실행 환경 및 공통 구성
- 고객용 Windows 10/11 x64 목표; Python GUI는 Tkinter/ttk 우선 후보, CLI는 동일 코어 사용. Python 3.11 호환성, Playwright/Chromium·Node/Lighthouse 지원 버전은 P1 의존성 조사 및 P2 패키지 시험 뒤 lockfile에 고정. 사용자가 보유한 Windows 11/RAM 16GB/GTX1050Ti 환경에서 GPU 없이 실행하는 것이 목표. 최소 RAM·설치 크기·진단 소요시간은 실측 전 UNMEASURED. 인터넷 필요(웹 진단 자체), 유료 API/AI 모델/호스팅은 불필요하게 설계.
- onedir ZIP/EXE 우선; 대형 브라우저 및 Node 번들 호환성/권리/용량 비교 후 지원 설치 경로 확정. 깨끗한 PC에서 실행, 결손 런타임·버전 불일치 시 명확한 안내와 중단. 자동 유료 결제·관리자 권한 변경·실시간 다운로드 강제 금지.
- 논리 경로: src/ax_web_inspector/{scope,browser,orchestrator,report,gui}, checks/{behavior,seo,structure,ui,performance}; packaging/, scripts/, tests/fixtures/, docs/. 원천 REA_WEB/FFAX는 실제 경로·HEAD·라이선스·API 호환성 검토 후 재사용, 미확인 기술은 신규 독립 구현 후보. 별도 repo 생성·main 수정 없음.

### 2. 사용자 동선 및 화면 설계 (R01,R03,R11,R13~R15)
| 화면 | 구성 | 동작/오류 |
|---|---|---|
| 시작·사전 점검 | 버전, 런타임 상태, 지원 환경/안내 | 필수 의존성 누락 시 검사 시작 금지, 해결법 |
| 진단 설정 | URL, 허가 확인, STANDARD/DELUXE/PREMIUM, 페이지 수·시간·저장폴더 | 비허가/잘못된 URL/한도 초과 거부; 구매 범위 외 메뉴 비활성 |
| 실행 진행 | 현재 페이지/검사·경과·발견 건수, 취소 | UI 비차단 worker, 제한 초과/중단/오류 원인 표시 |
| 결과 대시보드 | 메뉴별 발견 요약, 중요도·페이지·종류 필터, 근거 펼치기 | NOT_RUN/ERROR는 PASS 아님; 부분 완료 표시 |
| 보고서 출력 | HTML/PDF 경로, 버전·검사범위·제약, 폴더 열기 | 쓰기 실패/기존 파일 충돌 시 원본 보존, 재시도 |
| 도움말 | 설치·사용·측정 한계·권리 및 개인정보 | 고객지원/버전정보; 숨은 외부 전송 없음 |
한글 UI, 키보드 탐색, 명확한 실행/취소 상태, 작은 화면 스크롤, 읽기 쉬운 보고서. 실제 시각·접근성 독립 검수 P2. 화면 시안/가짜 점수를 구현 완료로 간주하지 않는다.

### 3. 안전 탐색과 상태 모델 (R01~R03)
- ScanPlan: 승인된 scheme/host/port, 정규화된 시작 URL, 허용 페이지 집합/상한, request/time/byte budget, robots/약관 확인, package, 저장 경로. 기본 제안 10페이지, 동시성1, 페이지 30초, 전체 10분; redirect·subresource·Lighthouse에도 공통 예산/정책 적용. 총 요청·바이트 등 세부 상한은 실행 전 구현/실측으로 확정.
- URL 사용자정보/비정상 IP 표현·DNS 변조·IPv4/IPv6 사설/예약/loopback/link-local·metadata·다른 호스트 이동 차단. 사전 URL 검사만으로 충분하지 않다. 연결 시 실제 목적지 강제(격리 egress/검증 프록시 등 설계 후보) 및 Chromium/Lighthouse/리디렉션/하위 자원에서 우회 불가능함을 검증. 불가능한 경우 해당 실행은 HOLD; 제한을 조용히 제거하지 않는다. 외부 CDN 등은 승인 정책 내 검토; 차단 자원은 정책상 미검사와 실제 사이트 결함을 구분.
- GET/HEAD 읽기만 허용. 브라우저가 자동으로 보내는 상태변경 요청, websocket/service worker 등 우회 채널도 기본 차단 대상. 읽기 요청이라도 상태 변경 가능 URL은 제외; 허가되지 않은 클릭/폼 제출/로그인 금지. robots·대상 정책 거부 시 우회 없음. 임시 프로필, 인증정보 미수집, 실행 후 자원 해제.
- 상태: CREATED→PRECHECK→APPROVED→RUNNING→COMPLETED/PARTIAL/CANCELLED/FAILED→REPORT_SAVED(별도 저장 결과). 개별 체크 PASS/FAIL/WARN/NOT_RUN/ERROR. 중단·예외에서도 subprocess/browser 종료, 정상 증거만 보존. 안전 경계가 깨지면 전체 해당 실행 실패, 재시도 전 재승인/원인 해결.

### 4. 패키지별 실제 진단 알고리즘
| ID | 기능/방법 | 출력 및 수용 예시 |
|---|---|---|
| R04 | 승인 URL 브라우저 navigation 상태, 내부 href 정규화·fragment 제외·중복 제거·허용 범위 내 GET/HEAD 확인 | URL/상태/redirect chain/발견 페이지; fixture 404/500 탐지, 403/429·timeout은 확인 불가/제한 구분, HEAD 불지원 단독으로 깨진 링크 판정 금지 |
| R05 | 브라우저 pageerror/console/requestfailed/response events 및 DOM 이미지 complete/naturalWidth; lazy loading은 명시된 관찰 범위 | 유형/페이지/자원/증거, 의도적 차단·광고 추적과 실제 오류 구분; JS throw/깨진 이미지/요청 실패 fixture 탐지 |
| R06 | DOM title/meta description/H1/canonical/robots, 링크·인덱싱 관련 관찰, 동일 범위 중복 메타 비교 | 항목별 실제 값/문제/개선 방향, missing/duplicate fixture; 검색 엔진 색인 여부·순위 추정 금지 |
| R07 | desktop 1280×720, mobile 390×844 제안; viewport별 overflow·잘림·겹침 후보·터치 영역 등 DOM 측정 | viewport/selector/측정치·조건; 정상/overflow fixture 비교, 의도적 스크롤·동적 요소 오탐 표시 |
| R08 | Lighthouse 자동 접근성 검사·DOM label/alt/contrast 등 지원 검사 | rule id·대상·근거·수정 제안; 수동 확인 필요 항목 및 자동 검사 한계 표시, 전체 WCAG 준수 보증 금지 |
| R09 | 고정 버전 Lighthouse 로컬 lab run, 지정 viewport/환경·throttling 조건·측정 시각 기록 | 지원되는 LCP/CLS/TBT 등 실제 반환 지표, 오류·제한·편차; 현장 Core Web Vitals/CrUX와 구별, 측정 실패에 점수 부여 금지 |
| R10 | 승인 범위 링크 관계/redirect·사이트맵(접근 허가 시) 탐색, 관찰 노드/엣지 생성 | 페이지 구조·연결·발견 경로·범위 한계; 전체 사이트 누락 없음/고아 페이지 확정 주장 금지 |
| R11 | 공통 dispatcher에서 A=R04/05, B=R06~10, P=A+B+R12 | A 실행은 B 결과 미제공, B 실행은 A 결과 미제공, P 통합 증거; CLI/GUI 모두 범위 검사. 기본 탐색 공통 사용과 유료 메뉴 결과 구분 |
| R12 | 유형/정규화 URL/selector/rule 기반 이슈 중복 정리 및 severity, 영향 페이지, 개선 순서 | 원래 체크별 근거 보존. 제안 severity Critical/High/Medium/Low, 객관적 오류 기준을 규칙표로 정의. 점수 산식·가중치 검토 전 판매 점수 확정 금지 |
| R13 | 구조화 결과→안전 HTML/PDF 렌더, 텍스트 escape, URL/메시지 민감값 제거, 로컬 폰트 권리 확인 | 새 출력 폴더, 파일 검증, 페이지 잘림·한글 렌더·오프라인 열기; 악성 DOM/로그 삽입 fixture 무실행 |

STANDARD의 "동작"은 공개 페이지 접속·리소스·오류 관측으로 한정하며 모든 업무 시나리오(예: 결제/회원가입)의 기능 성공을 의미하지 않는다. DELUXE의 디자인 평가는 객관적 규칙 기반. PREMIUM 통합 시 같은 페이지를 중복 탐색하지 않도록 가능한 근거를 공유하되 Lighthouse 측정 조건에 필요한 별도 실행은 표시.

### 5. 데이터 및 보고서 계약 (R12,R13)
- ScanResult = schema_version, run_id, package, target_redacted, scope, started_at, finished_at, status, engine_versions, limits, coverage, checks[], findings[], warnings[]. Check = check_id, req_id, page_id, outcome, severity, evidence_ids, rule_version, observed_at, limitations. Evidence = id, kind, redacted_value, source, timestamp; raw secret/쿠키/PII/응답 본문 전체 저장 금지. 개인정보가 섞일 수 있는 메시지/스크린샷은 기본 비저장 또는 안전 확인 후 제한; 원격 전송 금지.
- 출력: index.html, report.pdf, 내부 구조화 result.json(동일 안전 필터, 고객 제공 여부 선택), manifest(버전/해시/결과 상태). 고유 새 디렉터리, 원자적 쓰기, 충돌 거부, 실패 시 부분 저장 명시. 보고서 HTML은 외부 스크립트/원격 자원 호출 없이 열 수 있어야 한다.
- 보고서 목차: 개요/패키지·범위, 측정 환경/시각, 발견 요약, 페이지별 상세(관찰 근거·영향·개선안), 미측정/제한·오류, 재현 안내·면책. PREMIUM에 분야별 점수·전체 점수·우선순위 추가.
- 점수 설계 후보: 적용되는 객관적 검사별 명시 가중치와 PASS/FAIL 기준을 rule catalog에 고정. 실행된 평가 가능 검사 가중치 합을 분모로 하고 PASS 가중치 합을 분자로 환산하되 NOT_RUN/ERROR/미측정 비율 별도 공개; 필수 체크가 빠지면 전체 점수 대신 INCOMPLETE. WARN은 규칙별 점수 반영 여부를 명시. 제품 공식 개발/검증률과 사이트 진단 점수는 전혀 별개. 실제 룰·가중치·최소 커버리지 검증/승인 전 점수 정책 미확정.

### 6. 구현 웨이브 및 인수 테스트
기존 SWU-01~10 및 REQ-ID 그대로. 1: 안전 scope→브라우저; 2: 동작·SEO/구조·UI/접근성·성능 독립 경로(각 의존성 충족 후 CPAA); 3: dispatcher/통합→보고서→GUI→패키징. 실제 난이도 S/C/I/D/U에 따라 SWU 분할 후보 검토, 기존 ID/수용조건 이력 보존. R16 출시 관문은 코드 단위로 허위 완료 처리하지 않는다.
- P1: 실제 호출 연결 및 최소 문법/타입/smoke, SWU-01/02/06의 네트워크 경계 필수 즉시 검사. 미검증 상태 IMPLEMENTED_UNVERIFIED.
- P2: 합성 허가 사이트 실제 브라우저에서 오류/정상 fixture 대비; 메뉴별 결과/미구매 접근·통합 parity, 안전 redirect/DNS/서브리소스 및 Lighthouse 경계, 취소/timeout/부분 실패/복구, 한글 HTML/PDF/인쇄/오프라인·악성 입력, clean Windows 10/11 설치·Defender·SmartScreen(우회 강제 금지), 대상 PC 성능, 라이선스 및 고객 안내 검증. 외부 실사이트는 허가 후. 독립 코드/보안 및 UI/UX 검수, High 최종 인수, 사용자 출시 GO. 테스트는 정확 SHA별 기록하고 수행하지 않은 모델/테스트 NOT_RUN.
- C1: 필수 런타임 무료 설치와 로컬 실제 실행, 추가 유료 API/장비 없음 확인. C2: 자체/제3자 권리 체인, 전 의존성·브라우저/폰트 LICENSE/NOTICE·배포 조건/사이트 권리 확인. C3: 신규 고객 환경에서 구매 메뉴 설치→실제 실행→보고서 열기→오류 복구를 독립적으로 확인. 3대 게이트 최종 VERIFIED 전 판매 금지.
- 가격 및 고객 계약/수정·환불 등은 [판매가격 문서](COMMERCIAL_PRICING.md). 기준 SHA 350315d6af4b5cf2c2aab900731f24e6f82d8e67; 중앙 정본 a767d36d7e603f3f6599e6bfd2b1a56288075634. 현재 설계 상세화만, 제품 기능 구현/검증 변화 없음.


## 2026-12-06 KST — 사용자 승인 설치형 Chrome 공급 후보 (SWU-02/06/09/10 · R03/R09/R14/R15/R16 · T01/T07/T08)
- 사용자 승인: 고객 PC에 별도 설치된 정식 Google Chrome 사용, 배포물에 Chrome 본체를 넣지 않는 방향. 기존 합성 검증·CfT 개발 빌드·원본·실패 이력 보존. 실제 상용 GO/관리자 권한 변경/유료 의존성/설치 자동 실행 승인은 아님.
- 시작 HEAD 13fbb521642c052f004983deec76602a37258aec. 실제 코드 커밋 31678a8edb33e23eefeba0c8968ce61fa7158706 (installed_chrome.py, gui_runtime.py, tests/test_installed_chrome.py), 8031a699d1bca08d4c3d27116dc0a606e6b767b0 (build_dev/runtime_lock/native_inventory/license_inventory 및 회귀), c4142b2b0b9841872ce43db8d1947b3ffba2fd0f (chromium-bidi 일반 라이브러리 오탐 방지 및 테스트). 기준 중앙 V3.2 c2640f8a00e21a4061c3f7408633a635bc1e9644.
- 새 Windows 개발 후보는 `scripts/build_dev.py windows --installed-chrome --profile STANDARD|DELUXE|PREMIUM --output <새 로컬 출력 부모> --node-exe <승인된 Node> --lighthouse-root <승인된 Lighthouse root> --runtime-lock <독립 installed-Chrome lock>`을 사용. profile에 BROWSER_SUPPLY=INSTALLED_CHROME 고정, Chromium/고지 입력과 동시 사용 거부, 기존 동봉 모드는 개발·복구용으로 보존. 실제 출력 모드는 명시 옵션이며 기존 배포물이 자동 변경되지 않는다. PyInstaller가 브라우저 파일을 우발적으로 포함한 경우 알려진 경로/바이너리 이름 검사로 중단. 정상 chromium-bidi npm 라이브러리 허용. 브라우저 비동봉 사실은 실제 최종 inventory 및 번들 해시로 재확인해야 한다.
- 고객 실행: 공식 설치 경로(Windows known folders의 Program Files/x86/LocalAppData)에서 Chrome EXE와 동일 ProductVersion 하위 chrome.dll을 찾는다. 파일/부모 reparse 검사와 Windows Authenticode Valid, Google LLC signer, EXE/DLL 버전 일치 확인. 설치 부재/서명 확인 불가/경로 오류 시 중단 및 안내, PATH/AX_CHROMIUM/동봉 브라우저 자동 대체 없음. 공식 Chrome 설치는 고객이 별도 수행하며 계정·유료 API 강제 없음. 서명 검증은 패치 최신성/전체 파일 신뢰/보안 감사/권리 승인이 아니다. 기존 Playwright 임시 프로필·sandbox·deny proxy/offline route·Windows Job Object·Lighthouse 측정 로직 불변. 실제 OS에서 기본 사용자 프로필 미접근, 외부 Chrome 생존, 호환성 및 OS egress를 별도로 증명해야 한다.
- 새 lock은 schema 1, kind EXPECTED_NATIVE_RUNTIME_INSTALLED_CHROME, files 정확히 5개(lighthouse_node, playwright_node, python_runtime, openssl_ssl, openssl_crypto). 기존 role/path/version/sha256 검증 및 preflight/postbuild 동일 lock snapshot 비교. 기존 동봉 7개 role lock과 혼용 금지. Chrome은 외부 설치물로 별도 검증하고 inventory에는 external_browser_status=NOT_RUN, rights/security=UNASSESSED 유지. 실제 독립 원천 lock은 미확보(후보 EXE에서 역생성 금지).
- 실제 Linux 국소: /tmp/axwi-installed-chrome-20261206. 원격과 일치한 blobs: installed_chrome.py 67bc97df5dce5dc40296268f61b1ac387e1d52ae, gui_runtime.py 69c406c9664d9cc1ba1fd52eaf742621498b1a4b, tests/test_installed_chrome.py e2aa4006f1a04501dd65c2cf5a5e881fe75e440f, native_inventory.py 8bf2b7466fe1d8eabac066d49ddd2622ba4b6f99, runtime_lock.py f763b5a4319d1459252ca52b9dee8e223fa9a666, bundle_manifest.py fd734f87a4d36815242f9dbd99cbfb1113857376. 해당 모듈 py_compile PASS. 실제 저장소 테스트 5/5 PASS(정상/누락/서명 거부/버전 불일치/링크/override 분리; ScopeError 동일 기초 클래스 fixture와 Windows signature/known-folder mock); 실제 파일 기반 별도 lock harness 7/7 PASS(5 role/7 role 분리, 해시 변조·누락, preflight, 브라우저 본체 차단/BiDi 허용, snapshot, 승인 불가; PE version mock). 합계 12/12 국소. build_dev/license_inventory 전체 및 새 저장소 packaging/runtime_lock/license/native tests는 원격 코드 반영·review만, 로컬 전체 실행/Windows PE/Authenticode/EXE/GUI/CI NOT_RUN. 직접 git ls-remote DNS 실패. 실제 서명·브라우저·Windows 빌드 결과로 확대 금지.
- 다음 Luna EH 동일 제품 SHA, 별도 검증 브랜치: 기존 승인 설치 환경에서 실제 공식 Chrome EXE/DLL publisher·버전·호환성·패치·공급원 검증(권한/정책 변경 금지), independently sourced 5 role lock 및 실제 Windows 개발 EXE DELUXE 먼저, 정상 실행되면 3종 재빌드·연속 측정·보고서·프로세스·GUI·clean Windows·OS egress·전체 회귀. 신규 번들에서 Chrome 본체 없음/고지 3개 자동 포함/잔여 의존성 권리 및 manifest 확인. 별도 Chrome 설치 필요 시 사용자에게 안내, 자동 설치나 서명 검증 우회 금지. 기존 34d1aef 실측은 기존 브라우저/번들 증거로만 보존. R12 점수 정책 승인·T01/T02/T07/T08·독립 감사 A/B·고객용 안내/지원·출시 GO 여전히 HOLD. P1/P2 공식률 UNASSESSED, 기존 SWU/REQ 분모 불변. RELEASE HOLD, Sol Max 추가 호출 없음.
- 공식 근거: https://playwright.dev/python/docs/browsers ; https://developer.chrome.com/blog/remote-debugging-port ; https://learn.microsoft.com/powershell/module/microsoft.powershell.security/get-authenticodesignature . 설치된 Chrome 지원은 실제 호환성 보증이 아니며 Chrome 136+ 기본 사용자 프로필 원격 디버깅 제한 및 기업 정책을 준수한다.
