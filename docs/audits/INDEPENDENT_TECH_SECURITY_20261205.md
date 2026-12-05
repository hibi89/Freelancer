# AX Web Inspector 독립 기술·코드·보안 검수

2026-12-05 KST · `hibi89/Freelancer@product/ax-web-inspector`

- 검수한 원격 HEAD `3dee385bdc5491f36efa57af8878bb7bc28235b3`. 제품 기준 `b045d0c63dbd36022d00f7cb1f07f72d10a9724b`와 `src/`, `packaging/`, `scripts/`, `.github/`가 Git 트리에서 동일했다. 두 SHA 사이의 변경은 테스트와 문서다.
- 제품 구현과 분리된 읽기 및 실행 검수다. 세션에는 GPT-6.2 Sol이 표시되며 요청한 Max 설정은 `MODEL_UNVERIFIED`다. [별도 UI/UX 감사](INDEPENDENT_UI_UX_20261205.md)
- **판정은 RELEASE HOLD.** 알려진 보안 수정 이전의 동봉 런타임, OS 경계 미검증, 실패 표시, XML 포함 실행 순서, DELUXE의 깨끗한 환경 시작 실패와 배포 권리 확인이 차단 사항이다.

## 기존 증거와 이번 실측

| 검사 | 결과와 범위 |
|---|---|
| 기존 Windows 전체 회귀 | 277개 중 269 PASS, 0 FAIL, 8 SKIP. 검증 SHA `22a96a06a2199de70d30f7f1b387759011e77264`, 전체 로그 SHA-256 `b59dab551f63dc8f82ca1067ef9ef5fb2ceea1b0ce562a0da06f8f2c339f8845`. 환경 조건 SKIP 8건을 PASS 수에 넣지 않았다. |
| 기존 run6 EXE 및 Lighthouse | 4개 onedir 빌드·전체 번들 무결성, 3개 합성 패키지·HTML/PDF/JSON, DELUXE·PREMIUM 5/5 지표. 별도 브라우저 full-lab 통합 로그 SHA-256 `f722dc968712c0de994b52522b38f253576019f4c3dbfb155b468fa762baa236`. 간헐 미측정 원인은 `UNCONFIRMED`. |
| EXE 4개 읽기 검증 | 실제 EXE 및 번들 manifest 해시가 이전 빌드 기록과 4/4 일치했다. 모두 x64 PE, PE 인증서 테이블 크기 0이다. 동봉 웹 UI가 소스와 같은 SHA-256 `53276f154fb91217ec82fdf6847e8414a5bd57322dc055e3652e899424bd27fd`. [크기·SHA·버전](evidence/20261205/bundle-readback.json) |
| 깨끗한 Windows Sandbox | 게스트 `10.0.26100.9974`, Python/Node PATH 탐지 없음. 네트워크를 끄고 생산 입력 대신 검증된 기존 번들을 읽기 전용으로 연결해 게스트 로컬로 복사했다. 각 프로필의 `--self-test-full --package <PROFILE>` 1회. **STANDARD PASS**(exit 0), **DELUXE FAIL**(exit 2, Chromium 시작 타임아웃, Lighthouse NOT_RUN), **PREMIUM PASS**(exit 0, Lighthouse 5/5, 차단/네트워크/HTTP 오류 각 0). 세 프로필 보고서 파일 해시·PDF 서명·판매 승인 false 확인. DELUXE의 실패와 보고서 저장 결과는 각각 기록했다. [STANDARD](evidence/20261205/sandbox-standard.json) · [DELUXE/PREMIUM](evidence/20261205/sandbox-lab.json) · [Microsoft Sandbox 설정](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/windows-sandbox-configure-using-wsb-file) |
| 이번 경계·계약 추가 검사 | 정상 XML을 포함한 브라우저 순서 결함, 관측 0건의 저장 성공 표시, 종료 대기 시간 초과, 결손 런타임의 시작 오류 표시 범위를 확인했다. 별도 권한 없이 메모리 fixture와 정상 실패 조건을 사용했다. [실측 결과](evidence/20261205/contract-observations.json) |
| 이번 의존성 확인 | 77개 npm/Python 인벤토리 행 중 중복 제거 72개 패키지·버전으로 OSV 조회. 72개 응답, 매칭 0, 남은 페이지 0. Chromium, Node, CPython 및 네이티브 DLL은 이 조회 범위 밖이다. [조회 집계](evidence/20261205/osv-summary.json) · [OSV API](https://google.github.io/osv.dev/post-v1-querybatch/) |
| GitHub Actions | 기준 HEAD의 [문서 증거 게이트](https://github.com/hibi89/Freelancer/actions/runs/47453349673) SUCCESS. 실행 단계는 설계 증거 검증과 보존이었다. Windows 제품 CI는 `NOT_RUN`. |

기존 전체 빌드와 Lighthouse 반복 측정 증거를 재사용했다. 이번 Sandbox는 고객 개발환경 없이 실행되는지를 보는 별도 합성 시험이며 자동 재시도는 없었다. Windows 10, 실제 고객 PC의 GUI 설치·실행, 실제 배포 경로의 SmartScreen·Defender, 허가된 외부 사이트, 관리 정책 하의 호스트 egress, 장시간 자원 스트레스, 전체 바이너리 취약점 심사 및 재배포 권리 최종 확인은 `NOT_RUN`.

### 테스트 수용의 빈틈

- `tests/test_gui_web_connected.py`의 Worker와 OS chooser는 대체 함수다. 폭 검사는 문서 수평 너비를 비교한다. 이번 캡처에서 같은 너비 검사를 통과했어도 KPI 텍스트가 카드 밖으로 나갔다.
- `tests/test_gui_web_engine.py`는 실제 엔진과 보고서 및 기록을 연결한다. 메모리 자료와 대체 탐색기 호출을 쓰므로 실제 사이트·OS 폴더 열기 판정에는 범위가 좁다. 전체 suite의 opt-in Lighthouse 항목은 SKIP이며 run6 별도 실행이 그 근거다.
- 기존 8 SKIP은 파일시스템 대소문자 충돌 1, symlink 권한 환경 4, opt-in Lighthouse 1, 다른 OS 빌드 조건 1, `chromium` PATH 이름 탐지 1이다. 0 FAIL이 이 조건과 T03/T04를 해소하지 않는다. 수용 회귀에 관측 수·단계 상태·다음 페이지·파일 결과를 함께 넣는다.

## 아키텍처와 통과한 방어 경계

- GUI와 CLI가 같은 `ScanPlan`, 패키지 선택, Worker, 결과 검증기를 사용한다. Web UI는 로컬 HTTP 서비스를 열지 않고 `Session.command`에 제한된 IPC를 사용한다. 시작 요청은 필드·타입·길이가 정해져 있고, binding은 앱의 해당 페이지 및 메인 프레임만 받는다. 허용 프로필은 renderer와 Python에서 모두 확인한다. [웹 IPC](../../src/ax_web_inspector/gui_web_host.py#L28) · [프로필](../../src/ax_web_inspector/orchestrator_profile.py#L11)
- `ScopedTransport`는 정확한 페이지·자원·출처, GET/HEAD, robots, 요청·바이트·시간 상한을 검사한다. 해석된 주소 전체를 심사하고 숫자 IP로 연결해 peer를 대조한다. HTTPS의 인증서 검증과 원 호스트 SNI는 유지된다. Browser/Lighthouse는 실제 승인 응답을 재생하며 공유 예산과 연결의 직렬화를 유지한다. [승인·DNS 및 연결](../../src/ax_web_inspector/scope.py#L106) · [브라우저 경계](../../src/ax_web_inspector/browser_scope.py#L102)
- 기존 회귀에서 범위 밖 redirect, 요청 예산, POST/WebSocket·기본 네이티브 채널, 지연 응답 취소 및 Lighthouse의 Node 회수를 검사했다. 실제 고객 네트워크에 대한 계층 전체 증명은 T02에 남아 있다.
- 로컬 결과는 스크립트가 없는 HTML, 오프라인 PDF 및 검증된 JSON으로 출력된다. URL 원문·본문·오류 문구는 기본 보고서에 저장하지 않고 ID·해시·정규화된 코드로 연결한다. 새 디렉터리와 파일 해시를 사용한다. [보고서 검증](../../src/ax_web_inspector/report.py#L43) · [출력](../../src/ax_web_inspector/report.py#L233)
- 유지보수 관점에서 웹 host가 Tk 모듈의 private Worker를 가져오고 여러 결과 단계가 사전·파생 필드를 다시 계산한다. Worker와 명시적인 상태·결과 계약을 공유 모듈로 옮겨 GUI/CLI/IPC 회귀를 같은 계약으로 검증할 수 있다. 기존 브라우저 안전 및 보고서 검증 계층을 유지해야 한다. [공통 Worker](../../src/ax_web_inspector/gui.py#L104) · [호스트 연결](../../src/ax_web_inspector/gui_web_host.py#L10)

## 발견 사항

### T01 · HIGH · 동봉 런타임에 보안 수정 공백

- **REQ/SWU** R02/R03/R09/R15/R16 · SWU-01/02/06/10. **출시 차단** 예.
- **위치** `scripts/build_dev.py:112,151,174`, `scripts/chromium_notice_stage.py:7`, `src/ax_web_inspector/gui_runtime.py:24`, `checks/performance_runner.py:77`.
- **증거** 4개 EXE에서 브라우저 PE 제품명은 Google Chrome for Testing, 브라우저 및 DLL은 `156.0.8078.4`였다. 같은 156 계열 Windows 보안 수정본 `156.0.8078.73/.74` 및 `156.0.8078.129` 공지에 심각한 수정이 있다. 동봉 드라이버 Node `24.21.0`도 공식 보안 수정 `24.22.3`보다 이전이다. 별도 Lighthouse Node는 `24.22.3`이다. Python DLL `3.11.9` 및 OpenSSL `3.0.13`도 확인했으며, Python 3.11 보안 릴리스에는 이후 HTML 파서 및 SSL 수정이 들어 있다. 이 판정은 공급사 수정 버전과 동봉 파일 대조이며 CVE별 제품 도달성 및 공격 재현은 `NOT_RUN`. [번들 읽기 증거](evidence/20261205/bundle-readback.json) · [Chrome 156 보안 공지](https://chromereleases.googleblog.com/2026/10/stable-channel-update-for-desktop_0562499947.html) · [Chrome Extended Stable](https://chromereleases.googleblog.com/2026/12/extended-stable-update-for-desktop.html) · [Node 보안 릴리스](https://nodejs.org/en/blog/release/v24.22.3) · [Python 보안 릴리스](https://www.python.org/downloads/release/python-31115/)
- **원인과 수정** 개발 입력의 고정 버전과 PyInstaller에 포함된 도구가 그대로 사용되며, 모든 런타임에 적용되는 보안 패치 수용 기준과 잠금 목록이 없다. High가 허용 브라우저 및 드라이버를 지원 버전으로 갱신하고 Python 및 내장 라이브러리까지 버전·출처·해시를 잠근 뒤 기능과 안전 경계를 재검증한다. 개발용 런타임 override와 고객용 검증 경로를 명시한다.

### T02 · HIGH · 브라우저, 디버그 채널, OS egress 경계의 수용 미완료

- **REQ/SWU** R01/R02/R03/R09 · SWU-01/02/06. **출시 차단** 예. 고객 네트워크 검사 기준.
- **위치** `browser_scope.py:59,80,151`, `browser_live.py:104,147`, `checks/performance_runner.py:144,169,194`, `scope.py:139,179,309`.
- **증거** 코드와 기존 로그에서 브라우저 내부 offline/routing, deny proxy의 로컬 HTTP·CONNECT 확인, sandbox 실행, DNS/peer 검사, WebSocket 거부 및 로컬 CDP 수명 관리가 확인된다. 사이트 진단 launch는 `chromium_sandbox=True`를 지정한다. 웹 UI와 PDF는 별도 로컬 launch 옵션을 사용하므로 이 설정을 상속하지 않는다. 이번 Windows Sandbox 합성 실행의 네트워크는 꺼져 있다. 고객 호스트의 Chromium/Node 프로세스별 OS egress 강제, 관리 정책과의 양립, 승인된 TLS의 실제 peer 증거와 경계 우회 재현은 `NOT_RUN`.
- **원인과 수정** 현행 보호의 주요 강제점은 앱 및 브라우저 구성이다. 판매 환경에서 OS 수준 또는 동등한 독립 강제 경계를 정의하고, 합성 환경에서 허용 통신·거부·종료를 독립 관측해 수용한다. CDP의 로컬 노출과 런타임 종료를 최소 범위로 유지한다. 경계 확인 실패 시 승인된 콘텐츠 탐색을 차단하고 사용자에게 사유를 드러낸다.

### T03 · HIGH · 관측 0건을 보고서 저장 완료로 표시

- **REQ/SWU** R02/R03/R13/R14 · SWU-01/02/08/09. **출시 차단** 예.
- **위치** `static_scan.py:61`, `gui.py:80,97`, `report.py:233`, `gui_actions.py:91`, `gui_web_host.py:90`.
- **증거** 안전 사전점검 거부를 반환하는 통제된 브라우저 호출로 새 STANDARD 보고서를 실제 생성했다. `requested=1, received=0, failures=1`, 이유 `BROWSER_PROXY_UNVERIFIED`였지만, 결과 상태 `PARTIAL_BROWSER_REPORT_SAVED` 및 UI 메시지 ‘부분 진단 보고서 저장 완료’가 나왔다. 파일 무결성 확인은 성공했다. [재현 결과](evidence/20261205/contract-observations.json)
- **원인과 수정** 파일 생성 성공과 진단 결과 상태가 같은 표시 경로를 사용한다. 실패·부분 관측·정상 관측과 파일 저장 결과를 독립 상태로 정의하고, 0건 또는 필수 안전 거부를 화면과 보고서 첫 요약에 명시한다. 테스트는 저장 여부와 관측 수·이유·사용자 화면을 각각 판정한다.

### T04 · HIGH · 승인된 XML 사이트맵이 뒤의 HTML 검사와 성능 단계 중단

- **REQ/SWU** R03/R09/R10 · SWU-02/04/06. **출시 차단** 예. DELUXE/PREMIUM의 사이트 구조 검사가 포함된 브라우저 경로.
- **위치** `browser_scope.py:197`, `browser_live.py:123,160`, `checks/structure.py:12`, `orchestrator.py:36`.
- **증거** 실제 Chromium과 메모리 응답에서 HTML, 정상 `application/xml` 사이트맵, HTML 순으로 3개 페이지를 승인했다. 첫 HTML만 렌더링됐다. XML에서 `BROWSER_DOCUMENT_UNSUPPORTED`로 종료했고 3번째 페이지는 요청되지 않았다. 별도 구조 파서는 정상 XML 내 3번째 페이지를 발견해 PASS 행을 냈다. 해당 시험은 Lighthouse를 실행하지 않았다. 코드는 관측 실패가 하나라도 있으면 후속 Lighthouse를 건너뛴다. [재현 결과](evidence/20261205/contract-observations.json)
- **원인과 수정** 구조 파싱용 비HTML과 HTML 렌더 대상을 같은 페이지 반복문에 넣는다. 같은 승인 정책과 공유 예산으로 XML을 데이터로 처리하고, 동작·성능 측정 가능 HTML의 목록과 실패 커버리지를 구분한다. XML 순서 변경과 나머지 승인 HTML 관측·Lighthouse 선택 조건을 회귀한다.

### T05 · MEDIUM · 종료 제한과 실패 근거가 일부 단계에서 불완전

- **REQ/SWU** R03/R09/R13/R14 · SWU-02/06/08/09. **출시 차단** 예. P2 장시간 실행·오류 복구 수용 조건.
- **위치** `browser_live.py:16,132,144`, `browser_worker.py:5`, `gui_web_host.py:170`, `report.py:210`, `checks/performance_runner.py:218,244`.
- **증거** 네트워크 없는 통제된 coroutine에서 0.05초 제한, 0.25초의 정리 지연을 주면 `AUDIT_TIMEOUT`을 반환하기까지 0.328초가 걸렸다. 일반 취소·복구는 웹 UI 실제 시험에서 성공했다. 실제 장시간 hang은 `NOT_RUN`. 코드에서 Lighthouse 예외 시 `unmeasured()`가 차단·네트워크·HTTP 카운터를 0으로 초기화하므로 실패 행의 0을 관측치로 해석할 수 없다. [실측](evidence/20261205/contract-observations.json) · [취소·복구](evidence/20261205/ui-observations.json)
- **원인과 수정** 수명 정리를 await/join으로 기다리되 종료 대기 자체의 별도 상한과 일관된 상태가 없다. 완료·취소·타임아웃별로 정리 유예와 소유 프로세스 회수를 명시하고, 저장 단계도 동일 실행의 취소와 연결한다. 오류 경로의 관측 카운터를 보존하거나 관측 불가로 표시한다.

### T06 · MEDIUM · 파일 해시 검사의 신뢰 경계와 저장 정책 편차

- **REQ/SWU** R13/R14/R15 · SWU-08/09/10. **출시 차단** 조건부. 신뢰할 수 없는 공유 보고서 지원 또는 위변조 방지를 표방할 때 필수.
- **위치** `gui_actions.py:25,34,51,79`, `gui_web_history.py:61`, `gui_web_finish.py:28`, `report.py:233`, `static_scan.py:148`.
- **증거** 파일만 변한 경우 재열기를 거부하는 기존 회귀가 있으며, 실제 합성 보고서 3개를 이번에도 로컬 복사해 검증·불러왔다. 파일과 같은 위치의 서명 없는 manifest를 대조하며 검사와 열기는 별 호출이다. 웹 UI만 로컬 드라이브를 명시적으로 확인하고 CLI/Tk의 출력은 디렉터리 존재 확인에 의존한다. 동시 변경·악의적 교체·공유 저장은 `NOT_RUN`.
- **원인과 수정** 보존 오류 탐지, 작성자 진위 및 경로 신뢰가 하나로 보이기 쉽다. 저장 루트 정책을 entry point 전체에 공유하고 파일을 읽을 때 검증과 사용의 경계를 좁힌다. 고객 UI와 문서에는 해시가 보장하는 범위를 명시한다. 외부 반입 진위가 요구되면 별도 신뢰 앵커를 검토한다.

### T07 · HIGH · 깨끗한 Windows의 DELUXE 시작 타임아웃과 부팅 오류 안내

- **REQ/SWU** R14/R15/R16 · SWU-09/10. **출시 차단** 예. 고객 환경 인수 기준.
- **위치** `browser_live.py:16,104`, `scope.py:129`, `static_scan.py:77`, `gui_web_host.py:192,206,233`, `gui_runtime.py:37`, `scripts/build_dev.py:161,194`.
- **증거** 깨끗한 Windows Sandbox에서 DELUXE EXE의 해시를 확인하고 해당 메뉴를 한 번 구동했다. exit 2, `BROWSER_START_TIMEOUT`, Lighthouse `NOT_RUN / BROWSER_INSPECTION_INCOMPLETE`. 실패 보고서의 세 파일은 manifest와 일치했다. 후속 PREMIUM은 자기 프로필에서 5/5 및 exit 0이었고 STANDARD도 별도 게스트에서 PASS다. 결손 Chromium을 통제한 별도 웹 시작 시험은 exit 2와 콘솔 JSON `CHROMIUM_RUNTIME_MISSING`을 남기고 창을 준비하지 않았다. [DELUXE/PREMIUM 실행](evidence/20261205/sandbox-lab.json) · [부팅 오류](evidence/20261205/contract-observations.json)
- **원인과 수정** 관측된 직접 원인은 관측용 Chromium 프로세스의 시작 단계가 제품의 30초 상한 안에 끝나지 않은 것이다. 지연의 하위 원인은 `UNCONFIRMED`. Node/Lighthouse 측정 전에 실패했다. 부팅 시 단계별 시간과 비식별 오류를 수집하고, 첫 실행의 제한과 종료 정책을 함께 검증한다. 사용자가 시작 오류를 창이나 명확한 안내로 확인하도록 하고, 고친 프로필을 지원 Windows 환경에서 재검증한다. 실패를 재시도 성공으로 덮지 않는다.

### T08 · HIGH · 고지 파일 존재에서 상업 재배포 권리로 이어지는 근거 부족

- **REQ/SWU** R15/R16 · SWU-10 및 P2 권리 게이트. **출시 차단** 예.
- **위치** `scripts/license_inventory.py:67,113`, `scripts/chromium_notice_stage.py:49`, `scripts/build_dev.py:173,189`, `report.py:210`.
- **증거** 기존 인벤토리는 77행, 고지 97개, 탐색 규칙상 누락 0건이다. 실제 Google Chrome for Testing 바이너리에는 Chromium 소스의 BSD 계열 고지 파일이 포함돼 있다. 바이너리 공급·브랜드·코덱·제3자 구성요소에 적용되는 조건의 완전한 목록은 확인되지 않았다. PREMIUM PDF의 Arial/Malgun Gothic 서브셋 4개에서 OpenType `fsType=8`을 읽었다. 샘플의 글꼴은 문서 내 임베딩이며, 전체 납품 구성과 임베딩 조건 충족에 관한 판정은 `UNASSESSED`. [Chrome for Testing 안내](https://developer.chrome.com/docs/automation-and-testing/chrome-for-testing) · [Chrome 실행 파일 약관](https://www.google.com/chrome/terms/) · [Microsoft 글꼴 FAQ](https://learn.microsoft.com/ko-kr/typography/fonts/font-faq) · [OpenType fsType](https://learn.microsoft.com/en-us/typography/opentype/spec/os2)
- **원인과 수정** 인벤토리는 파일 탐색과 메타데이터 기반이다. Chrome 배포물 및 네이티브 구성요소, 실제 사용 폰트까지 버전·공급원·조건·이행 증거가 포함된 배포 SBOM을 만든다. PyInstaller의 배포 예외와 Playwright/Lighthouse의 Apache-2.0, axe-core MPL-2.0 조건은 각각 실제 포함물에 대조한다. 자체 자료 권리·고객 안내·지원/환불·사용자 GO까지 확인한 뒤 C2를 판정한다. [PyInstaller 예외](https://pyinstaller.org/en/stable/license.html) · [Playwright](https://github.com/microsoft/playwright/blob/v1.64.0/LICENSE) · [Lighthouse](https://github.com/GoogleChrome/lighthouse/blob/v13.7.0/LICENSE) · [axe-core](https://github.com/dequelabs/axe-core/blob/v4.14.1/LICENSE) · [Node](https://github.com/nodejs/node/blob/v24.22.3/LICENSE)

## 최종설계 추적

| REQ / SWU | 실제 구현과 이번 판정 |
|---|---|
| R01 / 01 | `ScanPlan`에 승인·정확한 출처·목록이 있고 UI 승인 누락 거부가 확인됐다. 웹의 정규화 사전 확인과 속도 표시는 미충족. UI U02. |
| R02 / 01 | 숫자 IP/실제 peer, TLS, robots, 리디렉션·자원·읽기 범위 보호 코드와 기존 합성 증거가 있다. OS 경계와 패치 상태 미수용. T01~T03. |
| R03 / 02 | 실제 Chromium의 두 viewport와 합성 실행, 기본 취소·복구 증거가 있다. 혼합 타입·시간 제한·고객 환경 미수용. T02/T04/T05. |
| R04 / 03 | HTTP 성공·실패·일시 오류 구분과 승인 링크 대상 상태가 있다. 승인 redirect는 일어난 사실과 최종 페이지로 관측하며 전체 hop 체인 보고는 확인되지 않았다. 고객 입력의 체인·재현 수용은 미확인. |
| R05 / 03 | DOM 이미지 후보·JS/콘솔 집계와 승인 자원의 ID·메서드·응답 근거가 있다. 정책 차단과 수신 오류를 구분한다. 지연 이벤트 및 전체 자원의 관측 범위는 제한이며 실사용 결과 수용 미확인. |
| R06 / 04 | 정적/렌더 SEO, 중복과 페이지·근거 ID를 구현했다. 합성 보고서에서 필드가 실제 확인됐다. 원문 미저장을 유지하며 다양한 문자셋/페이지의 정확한 수용은 미확인. |
| R07 / 05 | desktop/mobile viewport에 overflow와 조작 요소 후보 실측이 있다. 제한된 샘플이며 현장 디자인 판정을 별도로 요구한다. |
| R08 / 05 | DOM과 Lighthouse 일부 접근성 검사, 미측정·한계 표기가 있다. 수동 확인 범위 및 다양한 화면의 검출 수용 미완료. |
| R09 / 06 | 고정 Lighthouse와 시각·버전·모바일 조건·미측정 등록, EXE별 기존 5/5 증거가 있다. 새 Sandbox는 PREMIUM 5/5, DELUXE는 선행 브라우저 실패로 NOT_RUN. OS 경계, 오류 집계 및 기존 간헐 원인 미해결. T01/T02/T04/T05/T07. |
| R10 / 04 | 승인 링크 그래프·고아 후보 및 받은 사이트맵 파서가 있다. 혼합 실행 경로가 T04에서 FAIL. 사이트맵 index는 따라가지 않는 상태로 표기한다. |
| R11 / 07 | 세 EXE의 빌드 프로필, CLI/IPC/dispatcher 제한 및 메뉴별 보고서 결과 증거가 있다. PREMIUM의 양쪽 메뉴 이용은 설계에 부합한다. 실제 구매·고객 인도 정책과 그 환경에서의 수용은 별도 게이트. |
| R12 / 07 | PREMIUM의 슬롯·분모·우선순위·미산정 보호가 있다. 합성 화면과 PDF에서 숫자 없이 INCOMPLETE 확인. 동일 가중치 후보의 기존 이력과 최종 판매용 전체 규칙 승인·수용은 구분한다. |
| R13 / 08 | HTML/PDF/JSON 및 파일 검증, 결과 escape, 페이지·근거 ID·일부 시각의 기록이 있다. UI에는 근거 펼치기가 없고 DOM 행의 개별 관측 시각 일부가 미기록이다. T03/T06 및 UI U03/U07. |
| R14 / 09 | 웹 GUI/Worker 및 Tk fallback, 필터·취소·보고서 연결이 있다. 시작 오류와 실패 상태, 근거·키보드·좁은 창·고객 안내 수용 미완료. T03/T07 및 별도 UI 감사. |
| R15 / 10 | 기존 4종 Windows onedir 증거와 깨끗한 Windows Sandbox 3개 프로필 추가 검증. STANDARD·PREMIUM PASS, DELUXE 시작 FAIL. Windows 10과 실제 고객 GUI 설치·복구 수용 미완료. T01/T07/T08. |
| R16 / P2 | 핵심 합성 실행의 로컬·무계정 작동 증거가 있다. 상용 사용 조건·완전 고지·지원/환불·권한/GO 확인이 남았다. C1 전체 UNASSESSED, C2 UNASSESSED, C3는 Sandbox에서 2개 합성 PASS와 1개 FAIL까지 확인했다. |

공식 **구현률 UNASSESSED · 검증률 UNASSESSED**. 최종설계의 확정 가중치와 전수 고객 수용 근거가 없다. 기존 공식 집계 P1 완료 후보 0/10 및 P2 수용 0/16을 승격하지 않는다. 위 표의 부분 증거는 해당 기능의 관측 범위를 설명한다.

## High 인계

T01/T02/T08을 런타임 및 권리 트랙으로, T03/T04/T05/T07을 진단·복구 트랙으로 처리한다. T06의 신뢰 모델과 UI U01~U07을 결과·고객 화면 트랙에 연결한다. 변경한 정확한 SHA에서 해당 회귀와 Windows 10/11 고객 환경 및 권리 수용을 다시 판정한다. 현 기록은 독립 검수 결과이며 출시 상태는 RELEASE HOLD다.
