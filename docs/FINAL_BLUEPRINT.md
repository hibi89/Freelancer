# AX Web Inspector — 웹사이트 종합 진단 최종설계 초안 v1.0
2026-12-04 KST · CAT-01 / WEB-01, WEB-03, WEB-04, WEB-05 · 사용자 승인 상품 방향, 신규 설계·구현 후보. 기존 REA_WEB/SITECRAFT 재구축 서비스와 분리: 본 상품은 고객이 직접 반복 사용하는 진단 프로그램이며 재구축·수정 용역이 아니다. REA_WEB 및 FFAX 코드는 권리·실제 호환성 확인 전 복사하지 않는다.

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
P1 각 SWU 실제 caller→callee 및 오류 경로, 최소 syntax/type/smoke와 권한/네트워크·원본 안전 검사 즉시. P2 구현 후보 100% 이후 전체 Windows/브라우저·회귀·보안·보고서 검증·독립 기술/UX 검수·최종 인수. 테스트 fixture: 깨진 링크, 404/500, 이미지 오류, JS throw, network error, 잘못된 meta, overflow, 접근성 결함, timeout, redirect/private IP 차단, 악성 HTML 보고서 escape, 부분 실패·취소·출력 충돌, 세 메뉴 격리/통합. 실제 지원 Windows 10/11 clean install·Defender/SmartScreen 안내·브라우저/Lighthouse 버전·사용자 PC 성능 검증. 외부 실사이트 접근은 허가 후. C1 무료 구현, C2 합법 배포, C3 고객 동일 실사용 각각 VERIFIED와 사용자 GO 이후만 판매. 기존 전체 P1/P2·독립검수 정책 우선. 12/04~12/05 등록 신청 목표는 일정 가설, 등록완료/판매 보장 아님.
