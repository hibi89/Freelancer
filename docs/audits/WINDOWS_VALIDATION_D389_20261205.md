# AX Web Inspector — Windows 실환경 검증

**종합 결과: FAIL — RELEASE HOLD 유지**

검증일: 2026-12-05 (KST)

제품 기준 브랜치/SHA: `product/ax-web-inspector` / `d3897e84e5866c3755f109f819c773a8486bd569`
검증 브랜치: `validation/ax-web-inspector-d389-20261205` (제품 기준 SHA에서 분기)

이 기록은 Windows 실환경 검증 결과이며 출시 승인이 아니다. 제품 소스, 제품 브랜치, `main`은 수정·병합하지 않았다. 결제, 정책 변경, 보안 정책 우회, 상용 배포를 하지 않았다. 모든 EXE와 manifest의 `release_approved`는 `false`다.

## 확인된 기준

- 저장소: `hibi89/Freelancer`
- 제품 브랜치와 원격 HEAD가 검증 시작 시 `d3897e84e5866c3755f109f819c773a8486bd569`로 일치함을 확인했다.
- 해당 기준의 `AGENTS.md`, `STATUS.md`, `HANDOFF.md`를 읽었다. 기존 실패·HOLD 기록을 덮어쓰지 않고 이 검증 브랜치에 새 기록을 덧붙였다.
- 실제 전체 회귀는 아래 명령으로 수행했다: `python -m unittest discover -s tests -p "test_*.py"` (`PYTHONPATH=src`, 검증용 Python 3.13.17).
- 첫 시도에서 잘못된 Python 선택과 `PYTHONPATH` 누락으로 난 환경 오류를 보존했다. 올바른 검증 venv를 지정하고 저장소의 Chromium notice 줄바꿈 환경 차이도 원본 blob 바이트로 바로잡은 뒤 전체 회귀를 다시 실행했다. 모든 시도 로그는 증거 폴더에 남겼다.

## 결과 요약

| 항목 | 결과 | 관찰 |
|---|---|---|
| 최신 기준 및 지침 확인 | PASS | 기준 SHA와 지침 문서 확인 |
| Windows 전체 회귀 | FAIL | 318개 실행: 296 PASS, 11 FAIL, 2 ERROR, 9 SKIP; 299.150초 |
| STANDARD·DELUXE·PREMIUM 로컬 host-only EXE 재빌드 및 무결성 확인 | PASS | 프로필별 onedir EXE 생성, `verify --bundle` 모두 `BUNDLE_INTEGRITY_PASS` |
| 각 EXE 실제 실행 | PASS | 세 EXE가 Windows에서 실행되어 Chromium을 시작하고 HTML/PDF/JSON을 기록함. 완료 상태와 지표 수집 결과는 아래에서 별도 판정 |
| DELUXE 첫 Chromium 시작 타임아웃 재발 | PASS | 첫 실행에서 시작 1.153초, 재시도 없이 Chromium 시작; 기존 시작 타임아웃 재발 없음 |
| 전체 런타임을 EXE 번들에 통합한 STANDARD 빌드 | FAIL | `scripts/build_dev.py`의 `copytree`가 없는 `runtime/lighthouse` 부모를 요구해 `FileNotFoundError` |
| 앱의 Lighthouse 5개 지표 수집 (DELUXE/PREMIUM) | FAIL | 모두 `LIGHTHOUSE_CLEANUP_DELAYED`, 측정 0/5; 독립 재실행에서도 동일 |
| 독립 Lighthouse 5개 지표 (loopback fixture) | PASS | 다섯 지표 모두 기록; 세부 값 아래 참조. 앱 통합 결과를 대체하지 않음 |
| HTML/PDF/JSON 파일 생성 및 작성 해시 확인 | PASS | 세 프로필 모두 파일 생성; 앱 manifest의 SHA-256과 파일 해시 일치 |
| 생성 보고서 무결성 재열기 | FAIL | 네 개 출력 폴더 모두 `report_folder()`가 `None`; history reopen은 `REPORT_NOT_VERIFIED` |
| 브라우저/Node 취소 처리와 검증 프로세스 종료 | PASS | 취소 회귀 테스트 PASS; 검증 CfT/Node/EXE 프로세스 잔존 0 |
| 실제 GUI 7개 메뉴 및 GUI 저장·불러오기 | NOT_RUN | 화면 제어 어댑터가 Chrome 창 소유자를 확인하지 못해 화면 조작 중단 |
| Windows Sandbox | SKIP | DISM 기능 조회가 `Error 740`(상승 권한 필요); 권한 변경/우회하지 않음 |
| 런타임 버전·해시 수집 | PASS | 아래 값 수집 완료 |
| 런타임 전체 라이선스/재배포 증거 | FAIL | npm notice 및 runtime binary/license inventory 불완전, 권리 미승인 |

## Windows 환경 및 런타임 증거

호스트는 Windows 11 Pro 64-bit, build `26300` (`10.0.26300`)이다.

| 런타임 | 버전 | SHA-256 / 라이선스 관찰 |
|---|---|---|
| Python | 3.13.17 | OpenSSL 3.5.9; venv의 PyInstaller 6.22.3, Playwright 1.64.0 |
| Node.js | 24.23.0 | `node.exe`: `1a86b01b32f129527aaf4226c334a8f75a0d318fd021c9f05112f3b8bac08c25`; 배포 폴더의 `LICENSE` 존재 |
| Chrome for Testing | 158.0.8127.107 | `chrome.exe`: `9c481d857073aaeac1129749fa329efda9df5125b956a46c0fffde4b7b419d9d`; `chrome.dll`: `b9d1383ddbc330d81c4d21f667ca89d7955d4d80dbd289853c9d5f6b224b35dd` |
| Lighthouse | 13.7.0 | `package.json`: `6b51000c7eb1e50f9b017b19f20f198d1184bc35407b8f1e9474b3caa646da03`; package license metadata `Apache-2.0`, LICENSE 파일 존재 |
| Lighthouse 의존 npm notice | `@puppeteer/browsers` 3.3.1, `puppeteer-core` 26.0.0, `speedline-core` 1.4.3 | package metadata license는 각각 Apache-2.0, Apache-2.0, MIT. 세 패키지의 LICENSE/NOTICE 파일은 설치본에서 찾지 못함 |

각 host-only 번들의 license inventory는 4 packages/9 notices이며, Chromium과 Node runtime notice를 찾지 못했다는 이슈가 2개다. native inventory는 76개 항목과 Chromium EXE, Chromium DLL, Lighthouse Node의 critical gap 3개를 보고한다. 빌드에 독립 runtime lock을 전달하지 않았다. Chromium 실행 파일의 재배포 권리와 완전한 third-party notice가 승인·입증되지 않았으므로 이 결과는 라이선스 또는 배포 승인이 아니다.

## EXE 재빌드·실행·결과물

세 프로필은 외부 런타임을 번들에 복사하지 않는 host-only 개발 빌드로 생성했다. 이후 EXE 실행 시 로컬 검증 런타임 경로를 명시적으로 환경 변수로 연결했다. 각 번들의 검증 명령은 `python scripts/build_dev.py verify --bundle <bundle>`이며 세 번 모두 1216개 파일의 무결성 검증에 성공했다. 전체 런타임 포함 빌드는 별도이며, STANDARD 첫 시도는 아래 코드 오류로 실패했다.

| 프로필 | EXE SHA-256 | bundle SHA-256 | 번들 크기 | 실행 결과 |
|---|---|---|---:|---|
| STANDARD | `1014b89786d28948960b3b7c7865b0ac8a00d49b189ea98216d306e7fbf8d296` | `db8864df39e38dba20eac3c8e7734500cd747866229075ddf24c7f05da5e8237` | 141,883,296 bytes | 10.41초, exit 0, `PARTIAL_SYNTHETIC_BROWSER_REPORT_SAVED`; Chromium 시작 2.162초 |
| DELUXE | `d1e71db0333bc1213485d9b0022c50f215dadffdd8e659e17807f781d47333` | `88f3ecf1bae41d49bcf164f24a328b1a2400a9fd6731d6c879e124bd22077581` | 141,883,294 bytes | 55.8초, exit 2, 보고서 생성; 첫 Chromium 시작 1.153초, Lighthouse 정리 오류 |
| PREMIUM | `b5db51b967ce36d4f9b75b26a5035c6ce7298f35a9566d67a0d05ed72042f71a` | `3789e2d824eeea62de9bdce6a5d25420d3383b6a5d93c36f82170c8d7476e293` | 141,883,292 bytes | 33.79초, exit 2, 보고서 생성; Chromium 시작 0.700초, Lighthouse 정리 오류 |

DELUXE 추가 확인은 한 번만 실행했다(26.79초, exit 2, 시작 0.683초). 재시작 루프는 돌리지 않았다. 첫 시작 타임아웃은 재발하지 않았지만, 앱의 Lighthouse cleanup 오류는 다시 발생했다.

앱이 기록한 파일 SHA-256은 실제 파일과 모두 일치했고 `result.json`은 JSON으로 파싱되며 PDF는 `%PDF-` 헤더를 갖는다.

| 프로필 | `index.html` | `result.json` | `report.pdf` |
|---|---|---|---|
| STANDARD | `fa0a31bcad3eb9c7e878f35bc2cf387b30f52d3194f433b00071c1d57a666fe3` | `4dd514330a0a25d8b28e5bba5677b9d16b724d5733c15f2f14a9ebce1f3f6450` | `b74998b3424369578c5ecefe8e6a60c3786853d26d2309833a075175046004e0` |
| DELUXE | `04e332cd7dd80927e3280a62eca73f5465e8b16fb259abedb6ee4c1eaf4fe204` | `878f8dd32436c3dc2d6a99a5d48571302a224dfa72be0207d8992baecdb3f42a` | `07aadc201bad703645d17b7bc9ff2ca50fe425f3e97ad7fbe48e561299402431` |
| PREMIUM | `66d0611a66ba776d14a113179b3decdf908f4e41aea2e6848133566271f046fa` | `c5017c588c57ffee880238e1e8410f554f8bf56c221f92ca8b193f79c10b74aa` | `860d3314a422a70738ce199969d613dac1a0fe622c42deb887165f72181a692c` |

DELUXE 추가 실행에서도 HTML/JSON은 동일했고 PDF가 새로 생성되어 SHA-256은 `1f4dd3f8ad489a5b5f8119c6892ea25c91d23dafc5fe9ccdc514fefa34f05f8e`였다.

## Lighthouse 성능 지표

앱 통합 검증은 DELUXE와 PREMIUM 모두 `LIGHTHOUSE_CLEANUP_DELAYED`로 종료되어 요청한 5개 지표를 전혀 측정하지 못했다. 별도로 Lighthouse 13.7.0을 loopback 전용 합성 페이지(`127.0.0.1`)에 실행해 도구 자체의 측정 경로를 확인했다. 이 별도 결과는 앱 통합 FAIL을 상쇄하지 않는다.

| 지표 | 결과 |
|---|---:|
| First Contentful Paint | 850.778 ms |
| Largest Contentful Paint | 850.778 ms |
| Speed Index | 1,247.604 ms |
| Total Blocking Time | 262.5 ms |
| Cumulative Layout Shift | 0 |
| Lighthouse performance score | 0.95 |

기계 판독용 Lighthouse 결과의 SHA-256은 `40ea391f5d9304dcb8c292db6abdf451e30d52f1a124b4f3379aee793ad9b73b`이다. HTML/PDF/JSON 생성 결과는 위 프로필 표에 기록했다.

## GUI, 보고서 무결성, 취소 및 프로세스

앱 웹 GUI에 표시된 메뉴는 `대시보드`, `웹 검사`, `검사 기록`, `보고서 관리`, `설정`, `라이선스`, `도움말`이다. 실제 메뉴를 누르고 GUI에서 저장·불러오기를 확인하는 단계는 실행하지 못했다. 화면 제어 어댑터가 창을 다시 조회한 뒤에도 두 차례 `window id 2885922 no longer belongs to Chrome; current owner is Chrome`를 반환하여 GUI 자동화를 중단했다. UI 조작을 대체하는 스크립트 자동화는 하지 않았다.

생성된 STANDARD, DELUXE, DELUXE 추가 실행, PREMIUM 출력 폴더 각각에 대해 보고서 선택/재열기 경로를 확인했다. 네 폴더 모두 `report_folder()`가 `None`을 반환했고 history 재열기는 `REPORT_NOT_VERIFIED`로 실패했다. `src/ax_web_inspector/report_paths.py:50-69`의 `_identity()`가 Windows 파일 identity에 `st_ctime_ns`를 포함하고 `lstat`와 열린 파일의 `fstat` identity 전체를 비교한다. Windows NTFS에서 새로 쓴 파일을 즉시 열면 creation/change timestamp 표현이 달라져 `REPORT_FILE_CHANGED`가 발생하는 것을 별도 12회 재현에서 9회 확인했다. 재현 스크립트와 출력은 증거 폴더에 있다.

회귀 중 `test_lighthouse_cancellation_reaps_node`, `test_actual_slow_response_cancel`, `test_cancel_during_response`는 PASS였다. 테스트 완료 후 검증용 Chrome for Testing, Node 24, AXWebInspector 프로세스는 0개였다. 시작 전부터 실행 중이던 사용자 Chrome과 Codex의 Node 프로세스는 종료하지 않았다.

## Windows Sandbox

`WindowsSandbox.exe`는 존재했지만 DISM의 `Containers-DisposableClientVM` 기능 조회가 `Error 740: Elevated permissions are required`로 중단됐다. 상승 권한이나 Windows 기능 설정을 바꾸지 않았으므로 Sandbox 검증은 `SKIP`이다.

## 웹 GPT용 코드 오류 재현 자료

복잡한 코드는 수정하지 않고 재현·로그를 보존했다. 다음 두 문제를 별도 수정 후 다시 검증해야 한다.

1. **보고서 identity의 Windows timestamp 불안정성** — `report_paths.py:50-69`; 12개 즉시 작성 파일 중 9개가 `ValueError: REPORT_FILE_CHANGED`. 이 경로는 GUI 보고서 열기 비활성/`REPORT_NOT_VERIFIED` 오류와 연결된다.
2. **전체 런타임 빌드의 `copytree` 대상 부모 누락** — `scripts/build_dev.py:192-195`; `target_modules`는 `runtime/lighthouse/node_modules`인데 `runtime/lighthouse` 부모를 만들기 전에 `shutil.copytree()`를 호출한다. Windows 실제 런타임 입력으로 STANDARD 빌드가 PyInstaller 작업 후 `FileNotFoundError`와 `BUILD_FAILED`를 반환했다.

상세 재현 절차, 해당 로그, 전체 회귀 로그, 초기 환경 오류 기록은 [`evidence/windows-d389-20261205`](evidence/windows-d389-20261205/)에 있다. 앱 GUI의 7개 메뉴와 실제 저장/불러오기, Windows Sandbox, 앱 통합 Lighthouse의 정상적인 5/5 측정은 아직 통과로 판정할 수 없다.

## 최종 판정

현재 기준은 Windows 전체 실환경 수용 기준을 충족하지 못했다. 보고서 열기 identity 오류, 런타임 번들 빌드 오류, DELUXE/PREMIUM Lighthouse 정리 오류, 실제 GUI 미검증, Sandbox 권한 제한, 런타임 라이선스/권리 증거 미완료가 남아 있다. 이 검증 브랜치는 실패를 기록하는 용도이며 제품 브랜치에 병합하지 않는다. **RELEASE HOLD 유지.**

## 종료 시점 최신 HEAD 확인

검증을 진행하는 동안 원격 `product/ax-web-inspector`가 `d3897e84e5866c3755f109f819c773a8486bd569`에서 `3ec5cd1284be7cb59053aa4cf9762560f6ef77e2`로 전진했다. 새 커밋의 부모는 요청된 `d3897e8`이며, 변경 파일은 `AGENTS.md`, `STATUS.md`, `HANDOFF.md`, `docs/FINAL_BLUEPRINT.md` 네 문서뿐이다. `src/`, `tests/`, `scripts/`, `packaging/` 및 의존성/빌드 입력 파일의 차이는 없음을 확인했다. 최신 `AGENTS.md`, `STATUS.md`, `HANDOFF.md`도 읽었다. 최신 AGENTS의 실행 역할 지침은 사용자 PC의 실제 Windows 검증 후 복잡한 코드 결함을 High에 재현 자료와 함께 반환하라는 것으로, 이 검증 절차와 일치한다. 따라서 검증 기준은 사용자가 지정한 구현 SHA `d3897e8`로 유지하며, 정책 문서 전용 후속 SHA에 구현 변경이 없어 재실행하지 않았다. 이 검증 기록 브랜치는 제품의 `3ec5cd1`에 병합하지 않았다.
