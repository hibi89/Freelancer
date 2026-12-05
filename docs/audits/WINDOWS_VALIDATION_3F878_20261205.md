# AX Web Inspector — pinned Windows validation

Date: 2026-12-05 KST
Product repository/branch: `hibi89/Freelancer` / `product/ax-web-inspector`
Pinned source: `3f8783678f50548fa6da0877a4917ea2a41fb739`
Evidence branch: `validation/ax-web-inspector-20261205`
Scope: Windows runtime, EXE, Chromium/Lighthouse and offline fixture integration. No product source edits.

## Summary

- The validation worktree stayed on the pinned product SHA; `src/`, `packaging/`, `scripts/`, and `tests/` are identical to that SHA. No product commits or merges were made.
- A DELUXE onedir build using isolated Python 3.13.17, Node 24.23.0, Chromium 158.0.8127.107, and Lighthouse 13.7.0 launched on this Windows host. Its offline synthetic full run measured all five Lighthouse metrics and generated HTML, PDF, and JSON. It exited successfully without retry.
- The earlier clean Windows Sandbox attempt stopped at a Windows security/firewall permission dialog before the test helper produced any run record. The dialog was left untouched and that exact Sandbox session was closed. The fresh Sandbox startup and `BROWSER_START_TIMEOUT` reproduction are **BLOCKED_ENV / NOT_RUN**. No firewall or policy setting was changed.
- Full unittest: 283 run, 275 passed, 1 error, 7 skipped. The error is a test fixture missing `content_type`, not an observed runtime failure. The full suite is therefore not green.
- The new Chromium candidate bundle has one license inventory issue: no Chromium component notice. Rights remain `UNASSESSED`; release remains blocked.

## Runtime and build evidence

| Component | Selected version | Provenance / evidence |
|---|---:|---|
| Python | 3.13.17 x64 | Python.org installer SHA-256 `5da012101ba2e17113a9a1cd901e9ce1441086f2b7ecb5de06ec94163899a190`, exact official checksum match; Authenticode `Valid`, signer Python Software Foundation. Installed into a task-local user directory with PATH/system settings untouched. |
| OpenSSL in Python build runtime | 3.5.9 | `ssl.OPENSSL_VERSION` reported by Python 3.13.17. |
| Playwright Python | 1.64.0 | Isolated Python 3.13.17 environment; actual Chromium and Lighthouse tests passed. |
| Node.js | 24.23.0 x64 | Official Node `SHASUMS256.txt` match for Windows zip, SHA-256 `7f8cb5585b380e593928948c25f94dedea987f5f5a8d51fbbf3b2a1511cc8772`; executable Authenticode `Valid`, OpenJS Foundation. |
| Chromium for Testing | 158.0.8127.107 x64 | Google Chrome for Testing official stable listing and Google Storage URL; downloaded zip SHA-256 `D0A7815AE8A34213D3EBF1A212F012B19465D85D2D1518158E3FE27126214337`. No upstream checksum was published by the CfT availability listing; `chrome.exe` Authenticode is `NotSigned`, so the locally computed hash is recorded as evidence, not as an independently authenticated checksum. |
| Lighthouse | 13.7.0 | Reused exact-version Lighthouse tree from the prior local run6 bundle; package version verified at build and in output. This does not establish upstream tree provenance or redistribution rights. |
| PyInstaller | 6.22.3 | Installed in isolated Python 3.13.17 venv and used for candidate build. |

Official release references: [Python 3.13.17](https://www.python.org/downloads/release/python-31317/), [Node.js 24.23.0](https://nodejs.org/en/blog/release/v24.23.0), [Chrome Stable update, Dec. 1](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop.html), and [Chrome for Testing availability](https://googlechromelabs.github.io/chrome-for-testing/).

Candidate build:

- EXE: `C:\Users\haein\AppData\Local\AXWI-vcand-3f878367-20261205\axwi-dev-windows\dist\AXWebInspector-DEV\AXWebInspector-DEV.exe`
- Size: 3,857,954 bytes; SHA-256: `23d8d89577c1ff46492f83aab50bfc99b901196dcc2cf21fa4df75673e1b880c`
- Bundle manifest SHA-256: `88a101d77f10fd5b973f506c4f1f0478f03561c91f9dd7b84665e1183ca41d28`; 6,784 files / 792,005,209 bytes; `BUNDLE_INTEGRITY_PASS`, `release_approved=false`.
- Candidate output is local validation material only; no binary was added to Git.

## Executed checks

| Check | Result | Evidence / scope |
|---|---|---|
| Python 3.11.9 `compileall -q src packaging scripts tests` | PASS | Pinned source tree. |
| Python 3.13.17 `compileall -q src packaging scripts tests` | PASS | Candidate runtime environment. |
| Full Windows unittest with local Chromium/Lighthouse | FAIL | 283 run / 275 PASS / 1 ERROR / 7 SKIP, 309.890s. Error details below. |
| Chromium, Lighthouse and package integrated lab under Python 3.13.17 + Node 24.23.0 + Chromium 158.0.8127.107 | PASS | Three tests, 118.977s: all-package actual browser/lab/report/history integration; Lighthouse-to-HTML/JSON/PDF; Lighthouse cancellation reaps Node. |
| Latest Chromium rendered DOM check | PASS | `test_actual_dynamic_dom`, one test. Test lookup was supplied the explicit Chromium executable because that test uses `shutil.which('chromium')` and ignores `AX_CHROMIUM`; no test/source edits. |
| DELUXE candidate EXE `--self-test-full` | PASS | One host run, no retry; `PARTIAL_SYNTHETIC_BROWSER_REPORT_SAVED`, `sale_approved=false`, one synthetic page, no browser failures. Lighthouse 13.7.0 / Chromium 158.0.8127.107, 5/5 metrics, blocked/network/HTTP errors all 0. |
| EXE report integrity | PASS | Manifest SHA-256 matched `index.html`, `result.json`, `report.pdf`; PDF opened with 6 pages. Report outputs: `index.html` `d082f66ea0b30a8c06e1dd58ead4098eb41aa24a4bb5c6240483cf255b3004c3`; `result.json` `78f761235205b94e1d5d95eb77921d912ae74dcf571fbc739c071904d94103fa`; `report.pdf` `6d07154ba18017462f70207dc029cb5f2b6748b9ae4ff9ff346c3113c27193aa`. |
| Candidate bundle verification | PASS | 6,784 files / 792,005,209 bytes; manifest digest above. |
| Candidate license inventory | FAIL / HOLD | 77 packages, 96 notices, one issue: `runtime/chromium/` / `COMPONENT_NOTICE_NOT_LOCATED`. `rights_status=UNASSESSED`, `release_approved=false`. |
| Cancellation/child cleanup | PASS (test scope) | Updated-runtime `test_lighthouse_cancellation_reaps_node` passed. After the successful EXE run, no process executable path remained under the candidate bundle directory. Actual GUI cancel was not exercised. |
| GUI screenshot, headful EXE interaction, DPI/small-window/keyboard | NOT_RUN | No interactive inspection was performed. |
| OS-level egress proof / clean customer installation | NOT_RUN | Local fixtures and in-process network controls are not OS isolation evidence. |
| Fresh clean Sandbox DELUXE run and `BROWSER_START_TIMEOUT` reproduction | BLOCKED_ENV / NOT_RUN | Sandbox permission modal occurred before helper/test output. No permission choice or security change was made. |

### Full-suite error and skips

The one error is `tests/test_audit_progress.py:14`, `test_only_measured_page_emits_progress`. Its `SimpleNamespace` response provides `status=200` but no `content_type`; `src/ax_web_inspector/checks/performance_runner.py:238` now reads `response.content_type`. This is a test-double contract mismatch; it does not reproduce with actual HTTP response objects. Web GPT should add the field to the fixture and rerun the full suite. Do not weaken the response validation.

The 7 skips were: case-insensitive collision filesystem (1), symlink support unavailable (4), Windows-only test without approved build dependencies (1), and `test_actual_dynamic_dom`'s hard-coded PATH lookup (1). The rendered DOM case was separately run and passed with the explicit Chromium path.

Network/cancel regression cases that passed in the full suite include `test_browser_native_channels_do_not_reach_loopback` (native WebSocket/STUN channels), unapproved redirect/budget stop, mixed DNS, cancellation during DNS/response, scope/robots redirect, request budget, worker retirement, and actual browser cancellation. These are loopback/fixture tests and do not prove OS-level egress isolation.

## Sandbox attempt record

WSB configuration: `outputs/validation-3f878367-20261205/deluxe-clean-sandbox.wsb`, SHA-256 `22d7134bc419836e8ed56a5f2206156543fcdd12972b5dad0f77f6e63afa1b9e`; it requested `Networking=Disable` and read-only bundle mapping. The run helper SHA-256 is `4bceb04c94d1e30a4a1abcd78b97f1fd90d8bed059ec25bdfffe8f836f0c2e45`. Windows Sandbox session PID 28344 was verified against the WSB command line and closed after the security prompt appeared. The output share remained empty. No firewall allow/deny selection, elevation, or policy adjustment was made. The previous BROWSER_START_TIMEOUT was not reproduced because the new executable never ran inside Sandbox.

The successful host EXE reported startup stages: Playwright driver plus local proxy ready 1.186 s; Chromium process launch 1.051 s; initial context 0.023 s; proxy check 0.271 s. These host synthetic timings do not replace the missing clean Sandbox timing.

## Runtime notice and High handoff

The new CfT archive did not contain a `LICENSE`/`NOTICE` file. The inventory reports the component notice missing. `scripts/chromium_notice_stage.py` is pinned to version `156.0.8078.4` and notice hash `368cca1106be99d39ecd32a38d8305585d802a475effb66380b91ffc9bcf709b`; it cannot currently establish a matching notice for `158.0.8127.107`. High should acquire an authoritative notice for the exact Chromium distribution/version, record its source and digest, and update the staging/validation contract. Do not copy the old notice or claim redistribution permission without evidence.

Other remaining work: correct the single test fixture contract; obtain a clean Windows Sandbox run without security-policy changes; GUI headful/cancel, customer install and OS egress evidence; verify Lighthouse tree provenance and all redistribution rights. Do not promote this candidate to a customer build. Official completion percentages are unchanged: UNASSESSED; RELEASE HOLD.
