# AX Web Inspector

웹사이트 종합 진단 프로그램 — STANDARD 75,000원 / DELUXE 125,000원 / PREMIUM 225,000원 (제안가). [최종설계](docs/FINAL_BLUEPRINT.md) · [REQ](REQUIREMENTS.md) · [SWU](docs/SWU_QUEUE.md) · [상태](STATUS.md). 개발 부분 진단 · RELEASE HOLD. 기존 Freelancer 인덱스는 main에 보존.

[판매가격·패키지별 기능·납품 범위](docs/COMMERCIAL_PRICING.md) — 시장 추정가 150,000/250,000/450,000원, 50% 제안가 유지. 상세설계 v1.1 기준.

## 승인 범위 Chromium 개발 진단

- Python 3.11 이상과 로컬 Playwright Chromium을 사용한다. 설치된 별도 Chromium을 지정할 때는 `AX_CHROMIUM`에 실행 파일의 경로를 설정한다.
- DELUXE와 PREMIUM의 자동 측정에는 Node.js 22.19 이상과 로컬 Lighthouse 13.7.0이 필요하다. 무료 npm 패키지를 작업 디렉터리에 설치하고 `AX_LIGHTHOUSE_ROOT`에 그 디렉터리의 절대 경로를 설정한다. 예를 들어 `npm install --prefix <runtime-dir> --ignore-scripts --save-exact lighthouse@13.7.0`을 사용한다. 실행 중 자동 설치는 없으며 결손 런타임은 보고서에 `NOT_RUN`으로 기록한다.
- GUI는 `SCOPED_BROWSER_PARTIAL`을 선택한다. CLI는 `PYTHONPATH=src`를 설정하고 `python -m ax_web_inspector.static_scan --development-partial --browser --authorized --terms-checked --package DELUXE --url <승인-URL>`을 실행한다. 추가 페이지와 하위 자원은 각각 `--page`, `--resource`를 반복하여 지정하고, HTML/PDF/JSON 저장에는 기존 디렉터리를 `--output`으로 전달한다. CLI 부분 결과의 종료 코드는 2이며 Ctrl+C의 종료 코드는 130이다.
- Chromium은 사이트로 직접 연결하지 않고, 승인된 응답을 기존 HTTP 전송 계층에서 받아 렌더링한다. 보안 헤더와 승인된 페이지 리디렉션을 적용하며 하위 자원 리디렉션은 차단한다. Lighthouse는 같은 승인 응답으로 모바일 390×844 시뮬레이션을 실행한다. 측정값의 범위는 해당 렌더링 조건이며, 원본 회선 지연과 실사용자 지표는 별도 검증 대상이다.
