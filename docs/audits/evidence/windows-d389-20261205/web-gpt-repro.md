# 웹 GPT용 Windows 재현 절차

검증 기준 제품 SHA: `d3897e84e5866c3755f109f819c773a8486bd569`. 아래 두 재현은 Windows 11 Pro build 26300, Python 3.13.17에서 확인했다. 제품 코드는 이 검증에서 변경하지 않았다.

## 1. Windows 보고서 identity / GUI 재열기 오류

**관찰:** `gui_actions.report_folder()`는 생성된 네 프로필 보고서 폴더 모두 `None`을 반환했고, `gui_web_history.verified_report()`는 `REPORT_NOT_VERIFIED`로 실패했다. 전체 회귀에서도 report folder 및 history 관련 실패/오류가 났다.

**재현:** 저장소 루트에서 검증 venv의 Python으로 실행한다.

```powershell
$env:PYTHONPATH = 'src'
python docs/audits/evidence/windows-d389-20261205/repro-report-file-changed.py
```

스크립트는 임시 디렉터리에 파일 12개를 즉시 쓰고 `report_digest()`를 호출한다. 본 호스트 재현은 9/12회 `ValueError REPORT_FILE_CHANGED`, 3/12회 정상 해시였다. 이는 파일 내용 변경을 입증하지 않고, 실패가 간헐적임을 보여준다.

**코드 위치:** `src/ax_web_inspector/report_paths.py:50-69`; `_identity()`가 `(st_dev, st_ino, st_size, st_mtime_ns, st_ctime_ns)`를 포함하고, `checked_file()`가 pathname `lstat()`와 열린 fd `fstat()`의 전체 tuple을 비교한다. NTFS timestamp resolution/semantics를 확인하고 경로를 수정한 뒤 아래를 다시 실행한다.

```powershell
python -m unittest discover -s tests -p "test_*.py"
```

필수 기대 결과: 모든 GUI report-folder/history 검증에서 `REPORT_NOT_VERIFIED`가 사라지고, HTML/JSON/PDF 생성 직후 정당한 파일을 열 수 있어야 한다. 심볼릭 링크 검증을 느슨하게 하지 않는다.

## 2. Windows 전체 런타임 빌드 실패

**관찰:** STANDARD 실제 런타임 입력 빌드가 PyInstaller 단계까지 완료된 뒤 manifest에 `BUILD_FAILED`, reason `FileNotFoundError`를 기록했다. 빌드 로그는 `build-standard-20261205.txt`이다.

**코드 위치:** `scripts/build_dev.py:192-195`. `target_modules` 경로는 `runtime/lighthouse/node_modules`이나, 그 부모 `runtime/lighthouse`가 생성되기 전에 `shutil.copytree()`로 대상 디렉터리를 복사한다. 스크립트는 traceback 대신 실패 manifest JSON만 남긴다.

**재현 절차:** 동일 환경에서 실제 `chrome-win64` 폴더, Node 24.23.0 실행 파일, Lighthouse 13.7.0 npm root를 입력해 실행한다.

```powershell
python scripts/build_dev.py windows `
  --profile STANDARD `
  --output work/build-standard `
  --chromium-dir <Chrome-for-Testing-158.0.8127.107\chrome-win64> `
  --node-exe <node-v24.23.0-win-x64\node.exe> `
  --lighthouse-root <lighthouse-13.7.0-root>
```

**수정 후 검증:** STANDARD뿐 아니라 DELUXE/PREMIUM 각각 완전한 runtime input과 독립 runtime lock, Chromium/npm notice 입력을 제공해 빌드한다. 세 번 모두 bundle manifest/native inventory/license inventory 및 `verify --bundle`을 확인하고 EXE를 실제 실행한다. 임의로 `release_approved`를 올리거나 rights gap을 숨기지 않는다.

## 보존된 핵심 로그

- `windows-full-regression-20261205-real-runtime.txt` — 318 tests, 11 failures, 2 errors, 9 skips.
- `build-standard-20261205.txt` — full-runtime STANDARD build 실패.
- `build-*-host-20261205.txt` — 세 host-only 개발 bundle 빌드 성공.
- `windows-full-regression-20261205.txt`, `...-corrected.txt`, `...-eol-fixed.txt` — 앞선 환경 오류와 해결 과정을 보존.
