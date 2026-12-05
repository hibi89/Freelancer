# 설치형 Chrome Windows 통합 검증 — 2026-12-06

## 기준과 판정

- 저장소/제품 브랜치: `hibi89/Freelancer` / `product/ax-web-inspector`
- 검증 시작 제품 HEAD 및 검증 코드 SHA: `4cc83e168e06fb6aeb9e669bb4a2e91928c91d27`
- 증거 브랜치: `validation/axwi-installed-chrome-4cc83e1-20261206`
- 대상: SWU-02/06/09/10, R03/R09/R14/R15/R16, T01/T07/T08
- 검증은 승인된 이 Windows 호스트에서 실행했다. Chrome은 사용자 설치본을 사용했고 빌드에 Chrome 본체는 넣지 않았다. 제품 소스 코드는 바꾸지 않았다.
- 개발 후보 기능은 통과했으나 아래 권리·고지·깨끗한 환경 차단이 남아 **RELEASE HOLD 유지**. 빌드 메타데이터도 `release_approved=false`다.

| 항목 | 결과 | 증거/제한 |
|---|---|---|
| 설치 Chrome Google 서명·EXE/DLL 버전 일치 | PASS | Chrome 158.0.8127.109, EXE/DLL Authenticode `Valid`, Google LLC; 두 파일 ProductVersion 일치 |
| Chrome 설치본과 Playwright 호환 경로 | PASS | 실제 Playwright 실행 성공, Playwright 공식 문서가 설치된 Chrome stable/beta를 지원 |
| 이 Chrome 빌드의 상세 CVE/보안 패치 매핑 | NOT_RUN | Stable 채널/버전은 확인했지만 이 Windows 빌드의 패치별 CVE 목록을 독립 대조하지 않음 |
| 독립 출처의 5역할 런타임 lock | PASS | 후보 번들을 역생성하지 않고 Node 공식 릴리스, Playwright 공식 PyPI wheel, Python.org 설치본에서 산출 |
| DELUXE 우선 빌드 및 실측 | PASS | 첫 우선 빌드 후 실제 5/5, HTML/PDF/JSON 생성 및 보고서 무결성 확인 |
| STANDARD/DELUXE/PREMIUM EXE 빌드·실행 | PASS | 세 프로필 EXE 실행 완료, 각 번들 무결성 확인 |
| DELUXE/PREMIUM 10회 연속 측정 | PASS | 각각 10/10, 각 회 5/5, 재시도 0, 실패 0 |
| 3개 검토된 npm 고지 자동 포함 | PASS | 세 패키지 고지 모두 기대 SHA-256과 일치; 각 후보 번들에서 3/3 확인 |
| Chrome 바이너리 비포함 | PASS | 세 후보 번들에서 `chrome.exe`, `chrome.dll`, `chromedriver.exe`, `headless_shell.exe` 0개; manifest `BUNDLE_INTEGRITY_PASS` |
| 전체 직렬 회귀(정확한 런타임 설정) | PASS | 344개 중 335 PASS, 0 FAIL, 0 ERROR, 9 SKIP |
| 전체 직렬 회귀(첫 오구성 실행) | FAIL 기록 보존 | `AX_LIGHTHOUSE_ROOT` 누락으로 329 PASS, 3 FAIL, 1 ERROR, 11 SKIP; 런타임 구성 후 국소 16개와 전체 344개 통과 |
| 실제 데스크톱 GUI 7개 메뉴 조작 | SKIP | 앱의 메뉴 7개는 관찰했지만 입력 중 데스크톱이 사용자 게임 창으로 바뀌어 메뉴 조작/키보드/취소를 진행하지 않음 |
| Windows Sandbox/깨끗한 Windows | SKIP / NOT_RUN | Sandbox 실행파일과 하이퍼바이저는 있으나 기능 상태 조회에 DISM 오류 740(상승 권한 요구); 권한 변경 금지로 Sandbox 미실행 |
| OS egress 정책 검증 | NOT_RUN | 앱의 네트워크 경계 회귀는 PASS, OS 방화벽/정책 차원의 격리 실측은 하지 않음 |
| 배포 권리 및 전체 보안 승인 | UNASSESSED | npm 및 네이티브 구성요소 라이선스·재배포 권리 미승인, Node 런타임 고지 누락 이슈 있음 |

## Chrome 및 런타임 출처

실제 Chrome은 `C:\Program Files\Google\Chrome\Application\chrome.exe` 및 동일 버전 폴더의 `chrome.dll`이었다. 두 파일은 Google LLC 서명 `Valid`, ProductVersion `158.0.8127.109`이었다. SHA-256은 EXE `9b1a5462b2790f296943034921fdf781138272823dcd135bd7e36d85daaed202`, DLL `189c2b3481b7476adbfb31b5ae06f2ff4f3f278beadd9539b1a906553b8dfcb5`다. Google Version History API의 Windows Stable 목록과 대조했고 Playwright 공식 안내의 설치 Chrome 지원 경로로 실제 측정했다. 서명 검증은 최신 패치·전체 파일 안전성·배포 권리 승인을 뜻하지 않는다.

| Lock 역할 | 버전 | SHA-256 | 출처/서명 |
|---|---:|---|---|
| lighthouse_node | 24.22.3.0 | `86fc4785327db5f5c7558dc6156c543b433c313e813a222e088086222ab4afa6` | Node 공식 v24.22.3 SHASUMS 대조, OpenJS Foundation 서명 Valid |
| playwright_node | 24.21.0.0 | `ba4e6d110e8c1592a1ecd390f6b05f3da124b13871a5be62b341a07a853c6c32` | Playwright 1.64.0 공식 PyPI wheel SHA-256 `2c14d105548876b15bea5e7eca77bf0d8ff4ba0c607c1ae931067f3d1b010369`; wheel의 driver와 설치본 일치, OpenJS Foundation 서명 Valid |
| python_runtime | 3.13.17150.1013 | `26026530507a7389e7892ce130e7c1753b32a2df03ec3721d45ad8c1705d40eb` | 공식 Python.org 3.13.17 바이너리, PSF 서명 Valid |
| openssl_ssl | 3.5.9.0 | `8957182a9c385bfd9f3f790921de2ddc614cf91f99edbed4e9e5446a46504e32` | 공식 Python runtime 구성요소, PSF 서명 Valid |
| openssl_crypto | 3.5.9.0 | `75495fe0e079ab00d49be740d3c710a0b94e3f74f9648cb7cc9f768fc7f52319` | 공식 Python runtime 구성요소, PSF 서명 Valid |

독립 lock SHA-256은 `d099c0173005b506810c520e21554f15705dc35407396398af7be62b909bcc06`이다. Lighthouse 13.7.0 의존성은 npm registry에서 생성한 73개 패키지 lock(`lighthouse-package-lock.json`, SHA-256 `2e873f7cf4bd612613c98cc4b99d8f4c87e2635c64b9be65a1c2e7cea3f337de`)에 고정했다.

## 빌드·측정·회수 결과

| 프로필 | EXE SHA-256 | Bundle SHA-256 | 파일/크기 | 실행 |
|---|---|---|---:|---|
| STANDARD | `e9c2fd6253a7f83b0b912ae617755f6a7b50b20e10161507ff503dd9485de1ad` | `9792cf0c71b1ff561f587e091dce8032dabcc65b3f4be906f7e0fb3f27e584b8` | 6,479 / 322,858,896 bytes | PASS, STANDARD 합성 보고서 |
| DELUXE | `c9fc11996e235a8c07501bc8f207897f9b3da8edae24a04dff3d85ed4654281f` | `1d9d98c18b22b500f59fc22d027493c718ca68af9b888e6341980a23ce44ae98` | 6,479 / 322,858,895 bytes | PASS, 실제 Lighthouse |
| PREMIUM | `4804406cf2852d058049014fc9dbf2d3234b31cef38b943df5ef2198af517b10` | `3c30048171739a3c9255e7bcfda1b99413f08ecaba0947057becbf795653bfb6` | 6,479 / 322,858,894 bytes | PASS, 실제 Lighthouse |

DELUXE와 PREMIUM은 각 10회 첫 시도에서 모두 Lighthouse 13.7.0 + Chrome 158.0.8127.109, 측정 지표 5/5, 차단 요청/네트워크 오류/HTTP 오류 0으로 종료했다. 매 실행마다 HTML/PDF/JSON/manifest 파일 해시와 `verified_report()` 재열기를 확인해 10/10 통과했다. 결과는 합성 승인 페이지에서 외부 사이트 요청 없이 생성됐다.

| 단계 평균 | DELUXE | PREMIUM |
|---|---:|---:|
| Lighthouse 측정 + Node 종료 | 10.434초 | 10.433초 |
| Lighthouse context 종료 | 0.027초 | 0.026초 |
| Lighthouse browser 종료 | 0.044초 | 0.042초 |
| Chromium Windows 작업 개체 회수 | 0.046초 | 0.049초 |
| 임시 프로필 정리(단계당) | 0.062초 | 0.058초 |
| 실행 전체 평균 | 21.839초 | 22.165초 |

각 실행의 소유 Chromium/Node 잔존 수는 0이었다. 취소 후 Node 회수 및 실패한 browser.close 후 소유 트리만 회수하는 회귀도 통과했다. 기존 사용자 Chrome 루트 프로세스는 20/20 실행 동안 생존했고 종료 대상으로 취급하지 않았다. 다만 수동 GUI 세션을 남긴 현재 시점에는 제가 띄운 GUI EXE 1개, Playwright Node 1개, 해당 임시 프로필 Chromium 8개가 실행 중이며 고아가 아니다. 데스크톱에 사용자 게임 입력이 감지되어 이 창의 종료 입력은 보내지 않았다. 따라서 “현재 시스템의 모든 테스트 프로세스 0개”라고 판정하지 않는다.

## 회귀 및 실패 이력

정확한 런타임 설정으로 실행한 전체 명령은 `python -m unittest discover -s tests -v`이며 `AX_LIGHTHOUSE_ROOT`, `AX_CHROMIUM`, `AXWI_TEST_FULL_LAB=1`을 지정해 직렬 실행했다. 344개 중 335개 통과, 9개는 Windows 심볼릭 링크/파일시스템 능력 및 승인된 외부 빌드 입력이 없어 SKIP, 실패·오류는 0이다. 관련 국소 회귀 `test_gui_web_engine` + `test_browser_live` 16개도 모두 통과해 실제 HTML/PDF/JSON, 3개 패키지 UI 엔진 경로, HTTPS COOP/COEP, 취소 Node 회수를 확인했다.

실패 기록을 보존했다. 첫 전체 회귀는 고정 Lighthouse root를 지정하지 않아 라이브 단계가 의도한 `LIGHTHOUSE_RUNTIME_MISSING`을 반환했고 보고서가 없어지는 후속 assertion/error가 발생했다. 코드 수정 없이 올바른 런타임 환경을 지정한 국소·전체 재실행에서 통과했다. 첫 DELUXE 빌드는 PyInstaller가 수집하던 Playwright 문서 경로가 Windows MAX_PATH를 넘어서 실패했으며 출력 루트를 더 짧게 하자 통과했다. 권한/시스템 설정 변경 없이 해결했다. 원본 콘솔 로그는 작업 scratch에 유지되고, 분류/건수는 `failure-records.json` 및 `regression-summary.json`에 기록했다.

## GUI, Sandbox, 권리 및 남은 차단

실제 GUI 창의 접근성 트리에서 Dashboard, Web Scan, History, Reports, Settings, License, Help 7개 메뉴를 확인했다. 메뉴 클릭 직후 사용자 입력 감지 이벤트가 발생했고 다음 화면에서 무관한 전체 화면 게임을 관찰해 입력을 멈췄다. 실제 마우스/키보드 메뉴 이동, GUI 취소, 수동 저장/열기 절차는 SKIP이다. 같은 제품 웹 UI를 대상으로 한 Playwright GUI 통합은 스캔·대시보드·보고서 저장/무결성 열기·history 재열기를 통과했다.

Windows 11 Pro x64 build 26300에서 하이퍼바이저와 `WindowsSandbox.exe` 파일은 확인했다. Sandbox Optional Feature 상태 확인은 DISM 오류 740(상승 권한 요구)로 막혔다. 관리자 권한이나 기능 변경을 사용하지 않아 Sandbox/깨끗한 Windows 실증은 수행하지 않았다. 앱 내부 네트워크 경계 테스트는 통과했지만 OS 방화벽·정책 egress 경계는 NOT_RUN이다.

세 검토된 npm 고지(`@puppeteer/browsers` 3.3.1, `puppeteer-core` 26.0.0, `speedline-core` 1.4.3)는 자동 포함되어 각각 기대 SHA-256과 일치했다. 각 bundle 인벤토리에는 npm package 73개 및 npm LICENSE/NOTICE 파일 86개가 기록됐다. 다만 `license-inventory.json`은 `runtime/node/`에 `COMPONENT_NOTICE_NOT_LOCATED`를 남겼다. 이 누락을 고지 전체 PASS로 처리하지 않는다. Node 고지 복구와 npm·Python·OpenSSL·Chrome의 상용 재배포 권리, 상업 사용 조건, 전 의존성 권리 체인은 여전히 **UNASSESSED**다. 보안 서명/해시가 전체 보안 감사나 권리 허가를 대신하지 않는다.

## 근거 파일 및 외부 출처

- 반복 측정 원본: [`evidence/installed-chrome-4cc83e1-20261206`](evidence/installed-chrome-4cc83e1-20261206/)
- Chrome Stable feed: [Google Version History API](https://versionhistory.googleapis.com/v1/chrome/platforms/win/channels/stable/versions?pageSize=100)
- Chrome 배포 공지: [Chrome Stable update for Desktop, December 2026](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop.html)
- 설치형 Chrome 지원: [Playwright browser documentation](https://playwright.dev/python/docs/browsers)
- Node: [Node.js v24.22.3 release](https://nodejs.org/en/blog/release/v24.22.3)
- Playwright wheel: [PyPI Playwright 1.64.0 metadata](https://pypi.org/pypi/playwright/1.64.0/json)
- Python: [Python 3.13.17](https://www.python.org/downloads/release/python-31317/)

기존 실패/검증 문서와 제품 이력은 수정·삭제하지 않았다. 독립 기술/UI 감사 A/B는 이번 범위가 아니며 이 결과는 RELEASE HOLD 해제나 상용 승인으로 해석하지 않는다.