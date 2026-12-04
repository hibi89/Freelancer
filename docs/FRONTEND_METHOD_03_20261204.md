# 프론트엔드 방식 03 — Direct Web Reference Implementation

2026-12-04 KST 사용자 승인. 중앙 정본: [프론트엔드 구현 방식 03](https://github.com/hibi89/hackathon-command-center-2026/blob/kmong-productization/docs/strategy/FRONTEND_METHOD_03_DIRECT_WEB_20261204.md), 등록 SHA e5faa30a8392879890a5cbf3c4c1e877be2ad490.

- 기존 1·2번 방식의 번호·명칭·구현체 보존. 이 제품의 새 웹 UI 경로를 제3방식으로 기록한다.
- 사용자 확정 레퍼런스 → 순수 HTML/CSS/JS 및 SVG/CSS → 실제 Chromium 렌더·비교·수정 → 기존 Python BE와 제한된 로컬 연결 → 실기능/오류/반응형/접근성 검증.
- 적용 소스: src/ax_web_inspector/gui_web/index.html, test_webui.py. 기능 SHA 0af152a2817e942a0041605e1be407228f346814, 기존 기록 HEAD 618bddb65a1cbae2316d500e80a5978b130f24a4.
- FFAX/별도 AI 디자인 모델/React/Electron/외부 UI 라이브러리를 필수로 사용하지 않는 직접 작성 방식. 새 프레임워크 도입 없이 기존 Chromium 활용. UI 자체 오프라인.
- 기존 기록상 오프라인 Chromium 테스트 1/1 PASS, 외부 요청 0, JS 오류 0. 1534/1280/900/650/390px 폭 검사. 로컬 file navigation 관리자 정책 차단은 보존, offline set_content로 검사. 화면 1:1 정량 일치 및 독립 감사 미검증.
- 다음: 제한된 로컬 host/IPC 선정 및 구현, 기존 ScanPlan/require_package/worker/report integrity 연동, 실행·취소·결과·기록·보고서 및 Windows 통합. 가짜 데이터/라이선스 표시 금지. 권한/범위/안전/비용/출시 관문 및 기존 Tkinter/BE 보존.
- 방법론 등록만으로 새 구현률·검증률을 올리지 않는다. 공식 UNASSESSED, RELEASE HOLD.
