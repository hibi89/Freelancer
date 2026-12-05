# Web GPT 재현 인계 — DELUXE/PREMIUM Lighthouse 정리 타임아웃

- 제품 기준: `hibi89/Freelancer`, branch `product/ax-web-inspector`, SHA `ff9e3d8891eceb876c435320df1e881b2f5b2d7f`
- 재현 환경: Windows 11 Pro x64 build 26300, Python 3.13.17, Playwright 1.64.0, Node 24.23.0, Chromium for Testing 158.0.8127.107, Lighthouse 13.7.0
- 확인된 EXE: full-runtime DELUXE/PREMIUM; bundle 경로와 해시는 [`runtime-hashes-and-rights.json`](evidence/windows-ff9e3d8-20261205/runtime-hashes-and-rights.json)

## 재현 절차

새로 만든 기존 로컬 출력 디렉터리에서 각 EXE를 한 번씩 실행한다. 재시도하지 말고 stdout/stderr와 종료 코드를 보존한다.

```powershell
& '<DELUXE-bundle>\AXWebInspector-DEV.exe' --self-test-full --package DELUXE --output '<existing empty local directory>'
& '<PREMIUM-bundle>\AXWebInspector-DEV.exe' --self-test-full --package PREMIUM --output '<existing empty local directory>'
```

## 관찰 결과

- DELUXE: exit 2, 60.733s; Chromium start 1.317s; Lighthouse context close 0.042s; Lighthouse browser close timed out at the configured 30s; 0/5 metrics; `LIGHTHOUSE_PROFILE_CLEANUP_FAILED`.
- PREMIUM: exit 2, 59.801s; Chromium start 1.236s; Lighthouse context close 0.041s; Lighthouse browser close timed out at the configured 30s; 0/5 metrics; `LIGHTHOUSE_PROFILE_CLEANUP_FAILED`.
- 두 실행 모두 오류 보고서 HTML/PDF/JSON 및 manifest를 기록하고, 이후 `report_folder` 및 `verified_report`에서 무결성 검증과 재열기에 성공했다. 로그는 `exe-deluxe-*` 및 `exe-premium-*` 파일이다.
- browser close가 끝나지 않을 때 코드가 profile cleanup check에서 `LIGHTHOUSE_PROFILE_CLEANUP_FAILED`를 반환한다. Windows GUI를 별도로 띄운 때 앱/Playwright Node/Chromium 자식 프로세스 11개가 남았고 검증 전용 bundle 경로 프로세스만 종료했다. 식별한 profile 디렉터리는 원인 분석을 위해 보존했다.

## 코드 관찰 지점

- `src/ax_web_inspector/checks/performance_runner.py:170-179`: audit resource 종료를 30초로 제한.
- `:234`: Lighthouse browser close 호출.
- `:236-237`: close 뒤 profile이 남으면 `LIGHTHOUSE_PROFILE_CLEANUP_FAILED`로 변환.
- `:272`: cleanup 오류 시 후속 Lighthouse 측정을 중단.

context close는 정상 종료됐고 browser close 단계가 한도 초과했다. 프로세스가 Windows에서 종료되지 않는 구체 원인은 아직 입증하지 못했다. 원인 추정으로 PASS 처리하거나 retry로 덮지 않았다.

## 보존 증거

이 디렉터리의 `exe-deluxe-stdout.txt`, `exe-deluxe-stderr.txt`, `exe-premium-stdout.txt`, `exe-premium-stderr.txt`, `report-reopen-results.json`, `process-cleanup.json` 및 세 빌드 로그를 확인해 달라. 경로 필드만 `<VALIDATION_WORKSPACE>`, `<BUILD_WORKSPACE>`, `<PYTHON_RUNTIME>`로 치환했다. 로그의 측정 상태·오류·타이밍은 바꾸지 않았다. 이전 d389 Windows 실패 보고서와 workspace `work/verification-logs/`는 그대로 보존됐다.

복잡한 코드 오류로 분류한다. 종료 경계가 실패해도 안전하게 회수되는 실제 Windows 프로세스 수명 모델을 수정·검증한 후 DELUXE/PREMIUM 5/5를 다시 통과시켜야 한다. 그때까지 전체 회귀, GUI 완료 및 RELEASE HOLD 해제를 승인하지 않는다.
