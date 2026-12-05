# AX Web Inspector Sol Max 독립 Windows 실환경 재검증

- 제품 branch: product/ax-web-inspector
- 최신 원격 제품 HEAD: 1d24a1546d566e5643fbf84484f5e3260cd94e01
- 검증 코드 SHA: 6f0997c3839565e7e3e6816aadf8d72118dc4cee
- 검증 전용 branch: validation/axwi-solmax-independent-20261205
- 판정: FAIL. RELEASE HOLD 유지.
- 범위: Sol Max 수정본의 독립 기술 및 UI 실환경 재확인. 제품 코드 변경 없음. Git diff로 src/packaging/scripts/tests 입력이 검증 코드 SHA와 제품 HEAD 사이에서 동일함을 확인했다.

## 결과 요약

동일한 이전 성공 빌드의 STANDARD·DELUXE·PREMIUM EXE와 런타임 번들을 해시 대조한 뒤 재사용했다. 불필요한 재빌드는 하지 않았다. 세 EXE 자체 실행 중 STANDARD exit 0, DELUXE exit 0 및 Lighthouse 5/5였으나 PREMIUM은 exit 2, 0/5로 LIGHTHOUSE_METRICS_UNAVAILABLE_AUDIT_TRACE가 재발했다.

직렬 Windows 전체 회귀는 327건, 318 PASS / 1 FAIL / 0 ERROR / 8 SKIP, 376.5초였다. 실패는 DELUXE 앱 통합 synthetic-browser Lighthouse 경로에서도 같은 trace 오류를 받았다. 따라서 한 번 성공한 DELUXE 직접 실행은 수정본 전체 PASS를 의미하지 않는다.

## EXE와 보고서

| 프로필 | 상태 | EXE SHA-256 | Lighthouse 결과 | 산출물 |
|---|---|---|---|---|
| STANDARD | PASS | 7458a4ce5526e2b42c15fadae2ce6495f18007062e2eecd62961ff65b58e82ac | 미적용 | HTML/PDF/JSON 및 manifest 생성, 해시 일치 |
| DELUXE | PASS | a33ccc2f294700a7c97085e089e0154fbf3f250a069aa8d159793678d8253108 | 5/5, Lighthouse 13.7.0 / Chromium 158.0.8127.107 | HTML/PDF/JSON 및 manifest 생성, 해시 일치 |
| PREMIUM | FAIL | 5e1b2e2d9c8a40bb3bed1433289121af2b86781479823ca0b9b29a8d2ad1fcc7 | 0/5, LIGHTHOUSE_METRICS_UNAVAILABLE_AUDIT_TRACE | 실패 보고서와 manifest 생성, 해시 일치 |

세 패키지 모두 각 bundle manifest가 6,783개 파일을 대상으로 무결성 검증 PASS했고 release_approved=false였다. 세 보고서 manifest 전부 일치, PDF signature 확인, sale_approved=false. PREMIUM 누락 지표는 LCP, FCP, TBT, Speed Index, CLS다. report integrity 테스트와 history reopen/tamper 테스트도 전체 회귀에서 PASS했지만, 실제 GUI에서 저장 후 재열기한 결과로 승격하지 않는다.

## Lighthouse 단계와 Windows 프로세스

DELUXE Lighthouse 측정 및 Node 종료는 19.841초, context 종료 0.043초, browser Job Object close 0.065초, owned processes 0개, 임시 프로필 정리 0.329초였다. PREMIUM 해당 시간은 14.951초, 0.043초, 0.068초, 0개, 0.330초였다. 이번 직접 실행에서 browser.close 30초 초과는 재발하지 않았다. 전체 EXE 종료 후 제품 번들 경로 프로세스 0개, AXWI 프로필 경로를 쓰는 프로세스 0개였다.

취소, browser close 실패, launch 실패 및 Lighthouse Node 취소 관련 Windows 회귀 테스트가 통과했다. close 실패 경로는 Job Object 안의 트리만 회수하고 외부 sibling을 보존하는 assertion도 통과했다. 사용자 Chrome 메인 프로세스를 종료 대상으로 삼지 않았고 관찰 중 생존했다. Chrome renderer 하나와 유휴 Codex helper Node 두 개는 더 긴 측정 구간에서 자연 종료됐으며 직접 종료하지 않았다.

다만 실제 GUI 자동화 실패 뒤 앱 PID를 종료한 실행에서 임시 Chromium 프로필 폴더 하나가 남았다(147 files, 11,114,743 bytes). 다른 다섯 폴더는 해당 GUI 시도보다 이른 시각 생성 기록이 있다. 폴더 정리 요청은 자동 정책 검토에 거부되어 남겨두었으며 우회하지 않았다. 남은 제품 프로세스는 없다.

## 전체 회귀 재현

실행은 Windows 직렬, system Python 3.11.9, PYTHONPATH=src, AXWI_TEST_FULL_LAB=1 및 재사용 번들의 Chromium/Lighthouse/Node를 지정했다.

1. 재사용 DELUXE 번들 경로를 AX_CHROMIUM, AX_LIGHTHOUSE_ROOT 및 Node PATH에 지정한다.
2. python -m unittest discover -s tests -p 'test_*.py' -v 를 직렬 실행한다.
3. test_gui_web_engine.EngineWebTests.test_three_packages_actual_browser_and_lab의 DELUXE / SYNTHETIC_BROWSER_FIXTURE subtest가 모든 Lighthouse 상태 MEASURED assertion에서 실패한다.
4. 반환은 status ERROR, reason LIGHTHOUSE_METRICS_UNAVAILABLE_AUDIT_TRACE이며 다섯 metric 모두 미측정이다.

초기 별도 시도는 PYTHONPATH 누락으로 72 import errors와 1개 환경 의존성 assertion failure였다. 원 실행 기록을 보존했고 경로와 의존성이 올바른 위 직렬 실행을 최종 결과로 사용했다. 초기 오류를 제품 실패로 섞지 않았다. 실패 로그와 요약은 evidence 폴더에 있다.

## 실제 GUI 및 Sandbox

실제 STANDARD headful 앱 실행과 대상 제목 창의 출현은 확인했다. GUI 도구는 대상 Chrome 창의 소유자 연결 오류를 냈고 허용된 한 번의 재시도 후에도 같은 오류였다. computer-use 절차에 따라 상호작용을 중단했다. source상 7개 화면은 dashboard, web scan, inspection history, reports, settings, license, help다. 각 메뉴 실조작, 보고서 저장·재열기, 취소 및 키보드 조작은 NOT_RUN이다. 관련 GUI/Tk 자동 테스트 PASS는 보조 자료로만 적는다.

WindowsSandbox.exe는 존재하지만 Containers-DisposableClientVM 상태를 조회한 DISM이 Error 740, elevated permissions required를 반환했다. 현재 권한 및 기능 상태를 변경하지 않았다. Sandbox 상태 확인과 실행은 NOT_RUN이다.

## 기술 감사 지적사항 재확인

기준 문서 docs/audits/INDEPENDENT_TECH_SECURITY_20261205.md. PASS는 이번 실행에서 확인한 범위로 한정한다.

| ID | 상태 | 이번 증거 |
|---|---|---|
| T01 런타임 보안/공급망 | FAIL | 독립 runtime lock 없음, security/rights UNASSESSED. Python/OpenSSL/Playwright 보조 Node 런타임은 현재 패치보다 뒤처진 것으로 확인 |
| T02 Chromium/CDP/OS egress 경계 | NOT_RUN | Sandbox 및 OS 네트워크 격리 실증 불가. 단위테스트만으로 OS 경계 PASS를 주장하지 않음 |
| T03 미측정 상태의 보고서 완료 표시 | PASS | PREMIUM 오류 보고서가 0/5 및 명시적 ERROR reason을 보존, sale_approved=false. 실제 GUI 문구는 미검증 |
| T04 승인된 XML sitemap 후처리 | PASS | scope/entity/index 및 structure 회귀 테스트 통과. 실제 외부 승인 사이트 테스트는 하지 않음 |
| T05 브라우저 프로세스 수명 | PASS | Windows Job Object·cancel·failed-close·launch-failure 관련 테스트 및 실제 종료 프로세스 검사 통과. Lighthouse trace 오류는 별도 FAIL로 유지 |
| T06 보고서 manifest/hash 처리 | PASS | 세 보고서 해시와 history/tamper/swap 검사 통과. manifest는 외부 디지털 서명이 아님 |
| T07 깨끗한 Windows 초기 구동 | NOT_RUN | 이 호스트에서 DELUXE 실행은 성공했으나 별도 clean Windows 환경 없음 |
| T08 라이선스/재배포권 | FAIL | 고지 4건 미발견, rights UNASSESSED, release_approved=false |

## UI 감사 지적사항 재확인

기준 문서 docs/audits/INDEPENDENT_UI_UX_20261205.md. 실제 GUI 검수를 수행할 수 없었으므로 전부 NOT_RUN이다.

| ID | 상태 | 자동 증거 및 제한 |
|---|---|---|
| U01 좁은 화면의 위계/대비 | NOT_RUN | compact tabs/scroll 및 widget resize 테스트 PASS. 대비와 실배율은 미측정 |
| U02 합성/실사이트 및 승인 범위 | NOT_RUN | mode/state 단위 테스트 통과. 화면 혼동 가능성을 직접 관찰하지 못함 |
| U03 결과 행에서 근거 이동 | NOT_RUN | result details/focus 자동 테스트 통과. 실제 클릭·포커스 복귀 미검증 |
| U04 짧은 화면/키보드 포커스 | NOT_RUN | compact layout 자동 테스트 통과. Tab/Enter 실제 조작 미검증 |
| U05 패키지·결과·상태 구분 | NOT_RUN | 상태 및 카운트 자동 테스트 통과. 화면상 선택 동선 미검증 |
| U06 보고서/설정/라이선스 흐름 | NOT_RUN | history/output cancel/settings 테스트 통과. 전체 사용자 동선 미검증 |
| U07 PDF 문구/읽기 순서 | NOT_RUN | 실제 PDF 생성 및 signature 검사 통과. pagination·한글 폰트·읽기 순서의 시각 검수 미실행 |

## 런타임, 라이선스 및 권리 상태

정확한 해시는 runtime-rights-evidence.json과 binary-hashes.json에 저장했다. 세 빌드의 런타임 파일 해시는 일치한다.

- CfT Chromium 158.0.8127.107; chrome.exe SHA-256 9c481d857073aaeac1129749fa329efda9df5125b956a46c0fffde4b7b419d9d.
- Lighthouse 13.7.0 및 Node 24.23.0; Node SHA-256 1a86b01b32f129527aaf4226c334a8f75a0d318fd021c9f05112f3b8bac08c25.
- Playwright 1.64.0 번들 드라이버 Node 24.21.0; SHA-256 ba4e6d110e8c1592a1ecd390f6b05f3da124b13871a5be62b341a07a853c6c32.
- Python 3.13.17; OpenSSL 3.5.9. 별도 독립 runtime lock은 제공되지 않았고 bundle native inventory의 runtime_lock은 NOT_PROVIDED, security_status와 rights_status는 UNASSESSED다.
- license inventory는 77 packages / 93 notices, rights_status UNASSESSED, release_approved=false. @puppeteer/browsers 3.3.1, puppeteer-core 26.0.0, speedline-core 1.4.3, runtime/chromium component의 고지가 inventory에서 발견되지 않았다. embedded PDF font 권리는 NOT_RUN.
- Python 3.13.17 이후 3.13.18, OpenSSL 3.5.9 이후 security update가 포함된 3.5.10 릴리스가 확인됐다. Lighthouse Node 24.23.0과 별개로 Playwright 내부 드라이버 Node 24.21.0도 있다. 이는 유지보수 증거이며 특정 취약점의 악용 가능성을 단정하지 않는다.
- CfT는 테스트 용도의 신뢰 가능한 콘텐츠 사용 안내가 있으며, Chrome 실행 파일의 약관·codec·전체 Chromium binary 배포 권리 검토는 OSS 고지 파일 수집과 별도다. 상업 배포 권리는 확인하지 않았다.

참고: [Chrome for Testing 안내](https://developer.chrome.com/docs/automation-and-testing/chrome-for-testing), [Chrome 추가 약관](https://www.google.com/chrome/terms/), [Node 24.23.0](https://nodejs.org/en/blog/release/v24.23.0), [Node 24.x 보안 릴리스](https://nodejs.org/en/blog/vulnerability/november-2026-security-releases), [Python 3.13.17](https://www.python.org/downloads/release/python31317/), [OpenSSL 3.5 notes](https://www.openssl-library.org/news/openssl-3.5-notes/), [Node LICENSE](https://github.com/nodejs/node/blob/v24.23.0/LICENSE), [Playwright 1.64 LICENSE](https://github.com/microsoft/playwright/blob/v1.64.0/LICENSE), [Lighthouse 13.7 LICENSE](https://github.com/GoogleChrome/lighthouse/blob/v13.7.0/LICENSE).

## 결론 및 인계

복잡한 Lighthouse trace 오류는 정확한 재현 증거와 함께 담당 웹 GPT에 전달한다. 이 검증에서 제품 코드를 고치지 않았고 실패를 재시도나 결과 완화로 숨기지 않았다. GUI, Sandbox, clean Windows, 독립 runtime lock, 재배포 권리 문제를 완료로 간주하지 않는다. RELEASE HOLD 유지.

증거는 docs/audits/evidence/solmax-6f0997-20261205/ 에 있다.
