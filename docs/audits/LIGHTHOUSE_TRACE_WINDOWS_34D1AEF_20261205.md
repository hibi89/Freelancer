# AX Web Inspector Lighthouse trace Windows 검증

| 기준 | 값 |
|---|---|
| 제품 | hibi89/Freelancer, product/ax-web-inspector |
| 제품 시작 HEAD | 1d24a1546d566e5643fbf84484f5e3260cd94e01 |
| 이전 독립 검증 증거 | ddcb770f53029508b2407bade9e70a4501c3a403 |
| 수정 코드 | 34d1aef50c26881c9be1f60caac869bfc0fb8123 |
| 범위 | SWU-02/06, R02/R03/R09/R14, T05 |
| Windows | Windows 11 Pro x64, build 26300 |
| 출시 상태 | RELEASE HOLD |

## 1. 내부 오류 식별

기준 앱의 합성 검사에서 DELUXE 1/3회, PREMIUM 2/3회가 0/5였다. 실패 세 건에서 Lighthouse의 다섯 지표 감사가 모두 NO_NAVSTART를 반환했다. lhr.runtimeError는 비어 있었고, Chrome trace에는 TracingStartedInBrowser와 대상 프레임 커밋이 있었다. 대상의 navigationStart는 0개였다. 추적이 렌더러 1에서 시작됐고 대상 문서는 렌더러 2에 커밋됐다. 성공한 기준 앱 실행에서도 렌더러 교체는 있었고, 그 실행에는 대상 navigationStart가 있었다.

Lighthouse의 NO_NAVSTART는 탐색이 실행되지 않았다는 뜻으로 해석할 수 없다. 이 사례에서 탐색은 커밋됐으나 trace에서 지표 계산의 기준 이벤트를 찾지 못했다. Node와 전용 브라우저는 실패 표본에서도 정상적으로 정리됐다. 예전 ddcb770 증거는 audit 원문 대신 TRACE 분류를 보관했으므로, 그 개별 표본의 하위 오류 코드는 확인할 수 없다. 이번 재현에서 NO_NAVSTART를 직접 확인했다. [이전 독립 검증](https://github.com/hibi89/Freelancer/blob/ddcb770f53029508b2407bade9e70a4501c3a403/docs/audits/INDEPENDENT_SOLMAX_REVALIDATION_6F0997_20261205.md) · [Lighthouse #15382](https://github.com/GoogleChrome/lighthouse/issues/15382)

## 2. 브라우저와 앱 통합 경로 분리

브라우저와 Lighthouse/Node/Puppeteer 파일은 동일한 로컬 번들을 사용했다. Windows 작업 개체로 실험용 Chrome·Node만 소유했다. 대상은 테스트용 메모리 문서 또는 루프백 서버였고 브라우저 프록시는 실험 문서 외 연결을 거부했다. 직접 경로는 Puppeteer가 Chrome을 만들어 파이프로 연결한다. 앱 경로는 Playwright가 브라우저와 오프라인 route를 소유하고 Node/Puppeteer가 별도의 루프백 CDP 연결로 같은 페이지를 관측한다.

| 독립 실행 조건 | 시도 | 5/5 | 측정 실패 | 도구 오류 |
|---|---:|---:|---:|---:|
| Puppeteer 단독 HTTP, 기존 합성 헤더 | 3 | 3 | 0 | 0 |
| Puppeteer 단독 HTTP, COOP same-origin 추가 | 3 | 3 | 0 | 0 |
| Puppeteer 단독 HTTPS 및 요청 가로채기, 기존 합성 헤더 | 3 | 3 | 0 | 0 |
| Puppeteer 단독 HTTPS 및 요청 가로채기, COOP same-origin 추가 | 3 | 0 | 0 | 3 |
| Puppeteer 단독 HTTPS, 로컬 CONNECT socket reset 처리 후, 기존 합성 헤더 | 3 | 3 | 0 | 0 |
| Puppeteer 단독 HTTPS, 로컬 CONNECT socket reset 처리 후, COOP same-origin 추가 | 3 | 3 | 0 | 0 |

완료된 Puppeteer 단독 표본에서는 NO_NAVSTART가 재현되지 않았다. 이 호스트에서 동일 바이너리 조합의 실패는 기존 앱의 이중 CDP 연결과 오프라인 route를 사용한 경로에서 관찰됐다. 공식 이슈에는 다른 패치 버전에서 앱 없이 재현한 보고가 있다. 이 데이터만으로 이중 연결 자체를 원인으로 확정할 수 없다.

초기 진단 도구에서 Windows 임시 프로필 파일 잠금, COOP 실험용 Python import 누락, 독립 HTTPS 실험 프록시의 CONNECT 소켓 reset을 각각 확인했다. 이 시도들은 제품 측정 실패 집계에서 제외하고 원래 기준 앱 실패와 별도 보존했다. 모든 재현에는 같은 브라우저·Node·Lighthouse 바이너리를 사용했다.

## 3. 지원 버전과 실행 구조

| 항목 | 공식 기준 | 검증 환경 |
|---|---|---|
| Lighthouse 13.7.0 | Node >=22.19, puppeteer-core ^26.0.0 | Node 24.23.0, puppeteer-core 26.0.0 |
| Puppeteer 26.0.0 | Chrome for Testing 158.0.8127.91 기준 매핑 | Chrome for Testing 158.0.8127.107, 같은 주요 버전의 다른 패치 |
| Playwright 1.64.0 | 동봉 Chromium 156.0.8078.4. 실행 경로를 별도 지정하는 경우 브라우저 호환성 확인 필요 | CFt 158.0.8127.107을 사용하므로 이 Windows 실측 범위에서 검증 |

Lighthouse 13.7.0의 Chrome 161 DevTools 통합 예정 표기는 Node 실행의 Chrome 최소 버전을 의미하지 않는다. [Lighthouse 13.7.0 릴리스](https://github.com/GoogleChrome/lighthouse/releases/tag/v13.7.0) · [Lighthouse 패키지](https://github.com/GoogleChrome/lighthouse/blob/v13.7.0/package.json) · [Puppeteer 브라우저 매핑](https://pptr.dev/supported-browsers) · [Playwright 1.64.0 브라우저 목록](https://github.com/microsoft/playwright/blob/v1.64.0/packages/playwright-core/browsers.json)

| 구조 | 비용과 유지보수 | 범위와 보안 |
|---|---|---|
| 기존 Playwright/Puppeteer CDP 연결 | 기존 설치로 실행. about:blank에서 첫 탐색 중 렌더러가 바뀌는 구간에서 실패 재현 | 기존 Windows 작업 개체, 강제 차단 프록시, 정확한 페이지 route 사용 |
| 같은 정책의 빈 문서로 렌더러 준비 | 채택. 같은 런타임에서 브라우저 내부 로컬 커밋 한 번 추가. 실제 문서와 자원 캐시를 미리 적재하지 않음. 측정은 준비된 렌더러에서 시작 | 대상 URL과 원래 응답 헤더를 사용. 빈 문서에 스크립트나 외부 자원이 없고 브라우저 컨텍스트는 오프라인 |
| Puppeteer 또는 chrome-launcher가 Chrome을 직접 소유 | 공식 API에서 문서화한 대안. 앱 코드에서 브라우저 소유, HTTP 및 WebSocket route, 취소 및 작업 개체 경계 재설계 필요 | 자체 실험으로 비교. 제품 경로 변경에는 승인 범위 및 OS 경계 재검증 필요 |
| 공급되는 Chrome/런타임 변경 | 공급원, 업데이트, 독립 lock, 권리와 해시 검증 필요 | 기존 권리 상태 UNASSESSED. 실행 조합 변경은 별도 승인 대상 |

채택한 구현은 Playwright route가 승인된 정확한 최상위 GET에 대해 실제 응답의 보안 헤더와 no-store를 포함한 빈 문서를 한 번 커밋하도록 한다. 임시 page route가 끝나면 원래 context route에서 실제 응답 본문을 측정한다. Lighthouse의 공개 skipAboutBlank 설정에 따라 준비한 페이지에 다시 about:blank를 로드하지 않는다. 임시 route는 다른 프레임·메서드·URL 및 하위 자원을 막고 transport를 호출하지 않는다. COOP/COEP/CSP, Chromium 샌드박스, Node 입력 전 작업 개체 등록, CDP 주소, 기존 timeout과 취소 경로를 유지했다. 앞으로 같은 내부 코드가 관측되면 raw 메시지·URL 없이 LIGHTHOUSE_METRICS_UNAVAILABLE_AUDIT_TRACE_NO_NAVSTART를 반환한다. [Lighthouse Puppeteer 통합](https://github.com/GoogleChrome/lighthouse/blob/v13.7.0/docs/puppeteer.md) · [Lighthouse 설정 타입](https://github.com/GoogleChrome/lighthouse/blob/v13.7.0/types/lhr/settings.d.ts)

## 4. DELUXE·PREMIUM 연속 측정

검증 코드 SHA의 패키징 진입점에서 --self-test-full을 직렬로 호출했다. DELUXE 1~10 이후 PREMIUM 1~10을 실행했다. 각 회차는 첫 결과를 기록했다. Python 3.13.17, Chrome for Testing 158.0.8127.107, Node 24.23.0, Lighthouse 13.7.0이었다.

| 프로필 | 5/5 측정 | 보고서 재열기 | 새 임시 프로필 | 측정·보고서 소요 시간 합계 |
|---|---:|---:|---:|---:|
| DELUXE | 10/10 | 10/10 | 0 | 229.384초 |
| PREMIUM | 10/10 | 10/10 | 0 | 231.258초 |

LCP, FCP, TBT, Speed Index, CLS 다섯 값의 단위와 유효 범위를 검사했다. 모든 실행에서 차단 요청·네트워크 오류·HTTP 오류가 각각 0이었다. 모든 보고서 파일을 manifest로 검증하고 재열었다. 이 조합과 합성 문서에 대한 검증이며, 렌더러를 준비한 뒤의 실제 문서 탐색을 측정한다.

## 5. 작업 개체와 보안 경계

국소 회귀 28 PASS. COOP/COEP 응답에서 Lighthouse 5/5, 브라우저와 Lighthouse의 문서가 승인된 합성 transport의 robots 및 원본 문서 두 요청만 사용하는 것을 확인했다. 준비용 GET의 프레임·URL·메서드 검증과 CSP 추가 정책 보존 테스트도 통과했다. Chromium 시작 오류, 브라우저 닫기 실패, Lighthouse 도중 취소 및 작업 개체 밖 sibling 프로세스 생존 검사를 통과했다. 20회 모두 앱의 Chromium과 Lighthouse 작업 개체가 각각 소유 프로세스 0개로 종료됐다. Lighthouse 브라우저 회수는 0.054~0.069초였다. 새 EXE 실행이 끝난 뒤 이전·새 EXE 번들 경로를 조회한 결과 잔존 프로세스 0개였다.

## 6. 전체 Windows 회귀와 EXE 재빌드

연속 측정 통과 후 AXWI_TEST_FULL_LAB=1과 같은 동봉 런타임으로 전체 회귀를 직렬 실행했다. Python 3.11.9 기준 329건, 321 PASS / 0 FAIL / 0 ERROR / 8 SKIP (359.212초), 기존 trace 오류 0건. Windows의 지원되지 않는 파일 기능 및 테스트 조건에 따른 SKIP 세부 사항은 전체 로그에 있다.

첫 직렬 실행에서는 Windows 체크아웃이 Chromium 고지 파일을 LF에서 CRLF로 변환해 네 가지 해시/고지 검사가 실패했다. 첫 실행을 보존하고 Git 커밋 원본 바이트를 동일 worktree에 복원한 뒤 다시 실행했다. Git blob과 소스 SHA는 같으며 Windows/Git 권한과 설정을 변경하지 않았다.

동일한 기존 런타임 파일과 고지 입력을 사용해 세 프로필을 Python 3.13.17/PyInstaller 6.22.3으로 빌드했다. 각 번들의 manifest를 검증한 뒤 동봉 런타임만으로 실행했다. 결과 보고서 재열기 3/3였다. EXE stdout은 Windows CP949로 출력됐다. 초기 UTF-8 전용 판정의 디코딩 오류를 보존하고, 재실행 없이 원본 출력과 보고서로 검증했다.

| 프로필 | 실행 | Lighthouse | EXE SHA-256 | 번들 SHA-256 |
|---|---|---|---|---|
| STANDARD | PASS (exit 0) | 해당 없음 | 2a833f1c5cc0cc267c70973f3ee60ddef46ed79a243e4474f674f9bfedc84951 | 3a905b8d8b5d9dcf1a6ee751b1e766e89c8cf4eb53daeb3e880dce5382d11c96 |
| DELUXE | PASS (exit 0) | 5/5 | d9cbb471f2586c17c1fd25354c252b750cbed34d7f1343dfdc010fe9c93eb94f | 1749484d126a3f98d340a93e5c9a6956a65739f91b756312117befe2579c6d78 |
| PREMIUM | PASS (exit 0) | 5/5 | fb9d158e4fd3a676d9c174442692f465980c4667c32c84946e6cd5bf75eae2af | fcb393845e2273ceaf2a5b5f3a8dd5d9498097d64a23e8746a8ad6105d08f5db |

배포 승인과 런타임 독립 lock, 상용 재배포 권리 확인은 별도 단계다. RELEASE HOLD.

## 증거

[evidence/lighthouse-trace-34d1aef-20261205](evidence/lighthouse-trace-34d1aef-20261205/)에 기준 실패, 독립 비교와 각 회차 결과, 직렬 회귀 로그, 빌드와 실행 무결성 자료를 보관했다. 원복 기준은 제품 HEAD 1d24a1546d566e5643fbf84484f5e3260cd94e01이다.
