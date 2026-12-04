# AX Web Inspector — 실행 순서 (사용자 지시 2026-12-04 KST)
기준 중앙 정책 1e312b53c35ce405c9eb6b905054036bad1bb65e, 제품 시작 HEAD 2daa5cef9fdc4aebb9fec47f45a15f018f0b0355. 기존 최종설계/REQ/SWU 및 승인·안전 관문 유지. 이 문서는 작업 순서이며 기존 수용 조건을 변경하지 않는다.

| 단계 | 담당 | 작업 | 통과 기준 |
|---|---|---|---|
| 1 | 웹 GPT | 백엔드: UI/접근성 근거, SEO/구조, 판정·점수·우선순위, 보고서 재현, 안전 경계, 코드 통합 | REQ별 실제 호출과 정상/핵심 실패 경로, 국소 검사, 정확 SHA |
| 2 | 웹 GPT | 프론트엔드: 설정·진행·결과·필터·상세 근거·성능/점수 시각화·보고서 디자인·작은 화면·도움말 | 실제 GUI 연결, 기존 기능 보존, 국소 검사 |
| 3 | Codex Luna EH | Windows 전체 회귀, 기존 실패 3건, Lighthouse 반복/원인 로그, EXE 빌드/3메뉴/취소·종료, 고지 4종/manifest, clean 고객 Windows 및 egress, 캡처/증거 | 최신 SHA 실제 증거; 단순 환경 문제만 직접 해결, 복잡한 결함은 웹 GPT 반환 |
| 4 | GPT-6.2 Sol Max | 독립 기술/코드/보안/권리 조건 및 별도 UI/UX 검수 | 독립 보고서 2종, 정확 검수 SHA, 수정 후 필요한 재검수 |
| 5 | 웹 GPT + 사용자 | 최종 수정·전체 수용·C1~C3 확인·GO | 최종 설계 전수 인수와 사용자 명시 승인 |
| 6 | Codex Luna EH | 승인된 크몽 상품 등록 | 실제 게시 URL·일자 |

현재 단계 1. 실환경 전용 차단은 단계 3의 선행 요청으로 분리하고 다른 READY 계속. 단계 1/2 사이에는 의존성에 따라 실제 caller까지 연결해도 됨. 반복 불필요 문서 작업 금지. 1~6 READY SWU 웨이브, 안전한 후속 웨이브 진행. 같은 ref 동시 쓰기 금지.
매회 보고: 현재 단계/세부 작업, 실제 경과시간(측정 가능 시, 아니면 UNMEASURED), 완료 SWU/전체, 부분 구현 범위/전체, P2 수용 REQ/전체, 정확 SHA, 검사 PASS/FAIL/SKIP/NOT_RUN, 다음 작업과 차단. 공식 %는 정본 수용 분모와 근거 충족 시만; 부분 구현 10/10은 구현률 100%가 아니다. 회차 작업 수/전체 계획 수는 공식 제품 완성률과 별도로 명시한다.
Luna/Max 실행 및 가용성 미확인 MODEL_UNVERIFIED, 실행 NOT_RUN. 원본·비용·권한·보안·운영 변경 및 상용 GO 별도 승인. RELEASE HOLD.

## 2026-12-04 KST — 사용자 요청 웹 담당 구현 마무리 진척 분모 고정
아래는 기존 구현 코어를 제외한 **웹 담당 1·2단계 잔여 마무리 묶음 수**의 단순 균등 집계다. 작업자 설정 운영 지표이며 기존 SWU/REQ/공식 제품 완성률·검증률이나 남은 소요시간 비율이 아니다. 각 묶음의 코드 반영 상태만 집계하고 통합 검증은 별도. 이미 구축된 GUI를 0% 구현으로 해석하지 않는다. 분모를 임의로 증감하지 않는다. 기존 최종설계 기능을 축소하지 않으며 발견된 결함은 해당 묶음 재개·완료 상태 정정. 실행시간은 실제 측정한 잔여 근거 없으면 UNMEASURED; 남은 묶음 수/차단 원인 공개.
| ID | 웹 담당 마무리 묶음 | 코드 반영 |
|---|---|---|
| BE1 | 기존 겹침·잘림·저대비 요소별 근거 연결 (R07/R08/R13/R14; 나머지 체크는 BE8 최종 대조) | DONE_CODE / a89d1b7 |
| BE2 | 정적/렌더링 SEO 관측값·내부 구조 경로 연결 (R06/R10/R13) | DONE_CODE / fde8e25 |
| BE3 | 점수 기준·미산정 슬롯 및 HTTP/링크 근거 일치, 개선 우선순위 기존 연결 보존 (R12) | DONE_CODE / 4a40ed45 |
| BE4 | 보고서 재현 메타데이터·manifest·미산정 상세 및 패키지 결과 경계 (R11/R13) | DONE_CODE / 4a40ed45; caller 검증 대기 |
| BE5 | 탐색/취소/실패·안전 경계 코드의 최종설계 대조 및 필수 국소 보안 검사 (R01~R03/R05) | DONE_CODE / 78bf15b; 국소 안전 회귀 22/22 PASS, 실제 Chromium 관리 정책 차단 및 Windows/OS egress 검증 별도 |
| BE6 | Lighthouse 간헐 오류: Luna 실환경 원인 확보, 필요 코드 수정 및 판정·환경 일치 (R09) | BLOCKED_ENV |
| BE7 | 메뉴 분리·배포/런타임·고지 코드 최종 대조 및 잔여 기능 수정 (R11/R15/R16) | DONE_CODE / a514206; Windows caller·실고지·권리 검증 대기 |
| BE8 | 백엔드 전수 통합·호출 및 REQ 누락 결함 수정/수용 후보 확정 | DONE_CODE / a89ca2f; 국소 패키지/보고서 통합 10/10 PASS, 실제 브라우저·Lighthouse 실환경 관문 별도 |
| FE1 | 전체 GUI 디자인·스타일 일관화 | OPEN |
| FE2 | 시작·설정·사전 점검 화면 완성 | OPEN |
| FE3 | 진행/취소/상태·오류 표시 | OPEN |
| FE4 | 결과 대시보드 요약·시각화 | DONE_CODE / fd2781e; 국소 Tk 회귀 PASS, Windows/독립 UX 대기 |
| FE5 | 성능 지표 차트 | DONE_CODE / fd2781e; 국소 Tk 회귀 PASS, Windows/독립 UX 대기 |
| FE6 | PREMIUM 점수/분모/미산정 시각화 | DONE_CODE / fd2781e; 국소 Tk 회귀 PASS, Windows/독립 UX 대기 |
| FE7 | 필터·오류 상세·개선 안내 동선 | DONE_CODE / fd2781e; 국소 Tk 회귀 PASS, Windows/독립 UX 대기 |
| FE8 | HTML/PDF 보고서 디자인 | OPEN |
| FE9 | 작은 화면·키보드·해상도 | OPEN |
| FE10 | 도움말·고객 사용 안내 | OPEN |

기준 회차 시작 BE 2/8(25%), FE 0/10(추가 마무리 기준), 합계 2/18(11.11%). 이번 코드 반영 후 BE 4/8(50%, +25%p), FE 0/10, 합계 4/18(22.22%, +11.11%p). BE4 전체 caller/실 PDF 검증 NOT_RUN, BE3 최신 국소 코드 확인 PASS. 공식 SWU 완료 후보 0/10, P2 0/16, 공식 UNASSESSED 불변. 사용자에게 현재 단계·웹 담당 마무리 진척·회차 증분·남은 작업·시간 추정 불확실성을 보고. 단계 3~6 및 출시 승인 보존.

2026-12-04 KST 다음 웨이브: BE 4/8→5/8(50→62.5%, +12.5%p), FE 0/10, 전체 웹 마무리 4/18→5/18(22.22→27.78%, +5.56%p). BE5 취소 및 안전 경계 보강은 부분 완료로만 기록. BE6 실환경 원인 BLOCKED_ENV, BE8 전체 통합 대기. BE7 코드 기준만 완료, 실제 Windows 및 권리 검증 별도. 잔여 13개, 실측 잔여시간 UNMEASURED. 기존 사용자 지정 6단계·공식 수용 분모 유지. 실환경 차단 의존이 없는 단계 2 FE 작업은 선행 가능(단계 1 최종 종료로 오인 금지).

2026-12-04 KST — 단계 2 독립 READY FE4/5/6/7 선행: BE 5/8(62.5%, 변동 없음), FE 0/10→4/10(40%, +40%p), 전체 5/18→9/18(50%, +22.22%p), 잔여 9묶음. BE5/6/8 미종결, FE1/2/3/8/9/10 READY. 실환경/독립 검수/공식 수용 별도. 잔여시간 UNMEASURED(시간 가중치 및 환경 차단 불확실). 기존 코어 제외 마무리 묶음 균등 지표.


2026-12-04 KST — 사용자 최신 지시: 백엔드 먼저 마무리. FE 기존 구현 보존, 신규 프론트엔드 디자인/고도화는 사용자와 시안 후보를 비교·선택하기 전까지 보류한다. 이전 FE2/FE3 코드 111eab7은 미검증으로 기존 DONE_CODE 개수에 포함하지 않는다. BE5 국소 코드 및 회귀 완료, 실제 Chromium/Windows 관문은 여전히 HOLD. BE 5/8→6/8(62.5→75%, +12.5%p), FE 4/10(40%), 전체 9/18→10/18(50→55.56%, +5.56%p). BE6 Lighthouse 실환경 원인 및 BE8 전체 통합 미완료. 정본 전체 P1/P2 수용 및 출시 관문 불변. 실제 소요시간 측정 분모 없음.


2026-12-04 KST — 단계 1 BE8 웹 담당 통합 마무리: BE 6/8→7/8(75→87.5%, +12.5%p), FE 4/10(40% 동결), 전체 10/18→11/18(55.56→61.11%, +5.56%p). 실제 Chromium 오프라인 DOM→세 패키지→검증·보고서 HTML/PDF/JSON·manifest 파일 해시 경로 국소 PASS. 기존 안전성 국소 회귀와 함께 웹 담당 코드 통합 완료 상태; 전체 실제 scoped 브라우저, Lighthouse 실환경, Windows/EXE/OS egress 및 P2 수용은 별도. BE6 BLOCKED_ENV가 유일하게 남은 백엔드 마무리 묶음. BE8 완료 표기는 국소 코드 반영 기준이며 전체 P1 수용 후보 또는 공식 제품 완성률이 아님. 사용자 지시로 FE 디자인/고도화 동결 유지, 백엔드 잔여 실환경 증거·필요 수정 이후 시안 공동 선택. 실제 잔여시간 UNMEASURED.

2026-12-04 KST — 사용자 디자인/구현 방식 위임으로 FE 동결 해제. Tkinter 유지 및 다크 대시보드 선택, FE1/2/9 부분 실코드 238e33b9d4010d12163980329add8a41cf364001 / 5d1ce0e7a34a24810ccb345fc0557e534584158d. 실제 국소 Tk 3/3 PASS, 전체 InspectorApp/Windows/EXE/시각 검수 NOT_RUN. 운영 완료 BE 7/8, FE 4/10, 전체 11/18 변동 없음. BE6 UNCONFIRMED 및 출시 차단 유지. 다음 FE2/3/8/9/10와 전체 UI 연결·검증. 상세 STATUS/HANDOFF 참조.

2026-12-04 KST — FE2/3/10 실제 부분 코드 b3e0e3da05071490d01d09131588ef7cdfa9dea7, FE8 DONE_CODE f25791cceec7ee8c6cc70eceb8b43968719ac547. 국소 10 PASS 및 정확 GUI 호출부 발췌/통제 worker 4 PASS, 전체 앱/Windows/독립 검수 NOT_RUN. BE 7/8, FE 5/10, 전체 12/18 운영 묶음. 공식 UNASSESSED, BE6 UNCONFIRMED 및 출시 보류. 다음 FE1/2/3/9/10 잔여와 전체 UI 통합. 상세 STATUS/HANDOFF 참조.

2026-12-04 KST — 실제 결과 요약/반응형 필터 d6fcdb962e8d8a96a71bdcb969cc46f2fe005b0d 및 실제 도움말 b642b271c5656e9f7574443610558fc676526c6d. 국소 Tk 5 PASS 및 정확 기존 caller/metric 함수 발췌 연결 2 PASS. FE10 DONE_CODE, BE 7/8, FE 6/10, 전체 13/18. 공식 P1 0/10, P2 0/16, UNASSESSED. 전체 앱/Windows/EXE/독립 검수 NOT_RUN. 다음 FE1/2/3/9 및 전체 통합 검증. BE6 및 출시 HOLD 유지. 상세 STATUS/HANDOFF 참조.

2026-12-04 KST — FE2/3 실제 코드 마무리 d49c0c23b0b6b0bf80df4c6a01de8906263e8da8 / 8a3ecd6de4ab2262343c143c05cdadec96c7cf1a, 국소 16/16 PASS, 전체 InspectorApp/Windows/EXE/독립 검수 NOT_RUN. BE 7/8, FE 8/10, 전체 15/18. FE1/9 부분 구현, 전체 화면 실환경 확인 및 필요 수정 대기. 공식 P1 0/10, P2 0/16, UNASSESSED. BE6 UNCONFIRMED 및 출시 HOLD. 다음 실제 Windows/전체 앱 검증 환경 확보; 상세 STATUS/HANDOFF 참조.

2026-12-04 KST — FE9 고배율 상태 버튼 결함 실제 재현·수정 7c9b96872e892774992e791db305cb079c529adb. 발췌 Tk 회귀 기존 1 FAIL→수정 1 PASS; 전체 GUI/Windows/EXE NOT_RUN. BE 7/8, FE 8/10, 전체 15/18 유지, 공식 UNASSESSED. 기존 문서 게이트 SUCCESS는 기능 PASS 아님. 다음 실환경 Luna 실행 요청(미실행/MODEL_UNVERIFIED), FE1/9 및 BE6 증거 수집. 상세 STATUS/HANDOFF.

2026-12-04 KST — 사용자 레퍼런스 재구현 지시로 HTML/CSS/JS UI 병행 경로 개시. 실제 코드 0af152a2817e942a0041605e1be407228f346814, offline Chromium unittest 1/1 PASS, 실제 캡처. 기존 Tkinter/BE 보존. 기존 운영 집계 BE 7/8 FE 8/10 전체 15/18은 이전 경로 이력이며 새 웹 UI 진행률로 전용 금지. 새 웹 UI 및 공식 P1/P2 UNASSESSED. 실제 Python host/실행/결과/보고서/기록/Windows 연결 미완료. 다음 기존 안전 게이트 유지한 host+IPC 실제 연결. 상세 STATUS/HANDOFF 참조. RELEASE HOLD.
2026-12-04 KST — 사용자 승인 프론트엔드 제3방식 [Direct Web Reference Implementation](FRONTEND_METHOD_03_20261204.md) 등록, 중앙 SHA e5faa30a8392879890a5cbf3c4c1e877be2ad490. 코드 변경 없음; 웹 UI BE 연결/검증은 이전 단계대로 진행. 기존 방식·공식 완성률·출시 HOLD 유지.

## 2026-12-04 KST — 오늘 프론트엔드 마무리 작업 종료 지점 (SWU-09/R14)
- 사용자 범위: 오늘 FE 구현 및 국소 검사까지만. 시작 HEAD 661efaa3ee8547990685b045c38402306aa4e5a8; 중앙 HEAD e5faa30a8392879890a5cbf3c4c1e877be2ad490. 코드 SHA 33c7ca115bc0bf3ec244aafef98245d18c4cdac7 (필터/저장 위치/안내), 37fc39a896372f61e54b8642507e97d9b4040560 (오류 안내·회귀). 확정 레퍼런스 외관/기존 Python BE와 Tk fallback 유지.
- 실제 gui_web_finish.py→gui_web_host.py→index.html: 전체 검증 결과 최대 5000행에 상태·중요도·REQ·페이지 필터, 100행 단위 이전/다음, 전체/일치 분모 표시, 잘못된 필터 거부, 실행 중 잠금, 새 결과/출력 변경 시 초기화. 페이지 ID -1 공통. 저장 위치는 명시적으로 OS-native Tk 폴더 대화상자를 열어 기존 로컬 폴더만 선택; renderer가 임의 경로를 제공하는 요청 거부, Windows UNC/네트워크 드라이브 제한 코드, 기존 파일 무변경, 취소 시 이전 폴더 유지, 새 폴더 기록 조회. OS 실환경 대화상자/Windows 경계 실제 검증은 미실행. 도움말·설정·오류별 한글 안내·키보드 focus 보강, 보고서 열기 전 기존 파일 해시·result/package/mode 재검증 강화. 저장 위치는 이번 실행 세션에 적용되며 다음 실행 시작 경로는 기존 --output 인자. 별도 서버/DB/유료 의존성 없음.
- 국소 검사: 실제 확보 Python helper 4/4 PASS (5000행 분류·페이지, 거부 입력, 실제 로컬 경로, 공통/빈 결과), py_compile PASS, 로컬/원격 helper blob 0575f923a05cbeee63b6ef002b9808259916f73a 일치. 정확 host blob bfd1ffbb3b4fc971ac2cc5a581b4ae64fc448adb py_compile PASS 및 실제 Linux Chromium Playwright IPC 1/1 PASS: 통제 worker/profile/summary/history/chooser 등 의존성 fixture 사용, 시작·결과 필터 300행/다음 페이지·잘못된 offset·임의 저장 경로 거부·폴더 선택/취소·실행 중 거부. 실제 OS 폴더 선택 UI나 전체 진단 엔진 아님. 원격 HTML blob fd86b2c7e754113ce1d67c88480915251a4c7e37의 실제 JavaScript를 V8의 통제 DOM/host에서 실행하여 1개 연동 시나리오 PASS (필터/이전·다음/저장 위치 변경·결과 초기화), 후속 HTML JavaScript 문법/정적 ID 참조 계약 PASS. 실제 전체 HTML 렌더/레이아웃/엔진 통합 검사 NOT_RUN; 신규 tests/test_gui_web_finish.py, tests/test_gui_web_connected.py 저장했으나 해당 저장소 전체 회귀는 NOT_RUN. git ls-remote DNS 실패로 repo 전체 로컬 checkout 불가; GitHub connector 원격 반영. 기존 2+2 무진전 횟수 추가 없음.
- 오늘 FE 마무리 4개 계획: 필터 코드, 저장 폴더 선택 코드, 설정/도움말/오류 안내 코드 3/3 반영 및 국소 연동 검사 1/1 계획 수행(위 제한). 전체 실제 Chromium HTML+실제 진단 엔진 및 Windows 통합, 독립 UI/UX 검수 미실행이므로 FE 구현 마무리 후보, 최종 FE VERIFIED 아님. SWU-09 PARTIAL_IMPLEMENTATION 유지, 공식 P1 완료 후보 0/10·P2 수용 0/16·UNASSESSED. 출시 HOLD/미등록. 구형 Tk 15/18 집계 전용 금지. 기존 P1/P2, REQ/SWU, 권리/안전 게이트·main·원본·타상품·비용·권한·Production 불변.
- 다음 재개 순서/담당: (웹 GPT) 실제 전체 FE/BE 합성 통합 및 발견 코드 결함 수정, Windows EXE 패키징 코드/웹 진입점 및 HTML 동봉 → (Codex Luna EH) 최신 SHA Windows 전체 회귀·EXE 실제 빌드/실행·3패키지·Lighthouse 기존 간헐 오류 원인/로그·취소/보고서/재실행 기록/저장 폴더·DPI/화면/clean install/OS egress 증거 → (웹 GPT) 복잡 코드 결함 수정·통합 재검증 총괄, Luna 실환경 재검증 → (Codex Sol Max) 동일 정확 기준 SHA의 독립 기술/아키텍처/보안 및 별도 UI/UX 감사 → (웹 GPT) 수정·최종 인수·판매 자료 → (사용자) 명시 상용 GO → (Codex Luna EH) 승인 후 등록, 실제 게시 URL/일자 확인. 실제 Codex 가용성 MODEL_UNVERIFIED, 실행 NOT_RUN. Luna 인계 범위 gui_web*, tests/, 기존 scripts/packaging 실행환경; SWU-09/10 R14/R15 및 SWU-06 R09. 코드 기준 37fc39a896372f61e54b8642507e97d9b4040560(문서 후속 SHA 코드 동일). 사용자 별도 승인 없는 권한/유료/외부 고객 사이트/운영/상용 변경 금지. 복구 기준 시작 HEAD. 오늘은 이 FE 지점에서 중단, 다음 사용자 ㄱ에서 위 순서 재개.

## 2026-12-04 KST — Luna 이전 웹 코드 마무리/일괄 실환경 인계
- 시작 HEAD 014bc8939598d56dae3ad90cbb0d344146d26953, 중앙 e5faa30a8392879890a5cbf3c4c1e877be2ad490. 실제 코드 502e1f85bc0827235a9b6b760cc391ebee47b1d2, ec1d8f6f15a1a998f614809a81b4eec30f3659d7, 최종 090978886e757942684886a69103146bcb7125a3.
- 웹 UI가 패키지 기본 실행으로 연결되고 소스 archive/Windows onedir에 HTML 동봉 및 exact digest 확인, zipimport/frozen 자산 로딩, 명시 저장폴더 선택·취소, 기존 Tk fallback/CLI/self-test 보존. 전체 합성 브라우저/Lighthouse UI mode→실제 기존 worker/engine/report 경로 연결, R12 필터, 취소 실패와 report IPC 잠금, 실제 3패키지 end-to-end test 추가. Windows EXE 빌드/설치 자체는 NOT_RUN.
- 이번 회차 웹 코드 준비 묶음 3/3 (launcher/asset packaging, 3패키지 synthetic caller/검증 경로, 취소/실패 보강). 로컬 제한 시험 9/9 PASS, 최종 JS 문법/ID PASS; 정확 launcher/test_launcher/asset blobs 일치. 일부 시험 실제 함수 발췌와 controlled dependencies/fixture이며 전체 repo·실제 Chromium/Lighthouse/HTML→엔진 integration 아님. 새 실제 통합 회귀 작성·반영, 실행 NOT_RUN. DNS checkout 실패·PyInstaller 없음·Windows 접근 불가. 전체 통합 실환경 증거는 Luna로 이관; 코드 결함 수정은 여전히 웹 GPT. 공식 P1 0/10 후보, P2 0/16 수용, UNASSESSED 유지. RELEASE HOLD.
- 일괄 실행 인계 정본: [LUNA_EH_HANDOFF_20261204.md](LUNA_EH_HANDOFF_20261204.md)  정확 repo/branch/code SHA, Windows suite/실제 UI/EXE 4프로필(개발+3상품)/Lighthouse 반복/고지·권리·clean install/OS egress·결함 반환, 허용 작업·승인 기준. Luna 실행 NOT_RUN, MODEL_UNVERIFIED. 작업자 실환경 전용 차단 사유 확정, 사용자 요청에 따라 이제 Luna 투입 가능. 다음 웹 GPT는 실제 결과를 인수하여 발견 결함 수정/통합, 후속 독립 Sol Max 감사·최종 인수·GO. 비용/권한/운영/원본/main/타상품/출시 상태 변경 없음.

## 2026-12-05 KST — Luna run5 반환 결함 수정 및 재검증 인계 (SWU-09/R14, SWU-10/R15)
- 시작 HEAD 7923799c23d224213463cc76b45204a59f763cec, 중앙 HEAD e5faa30a8392879890a5cbf3c4c1e877be2ad490. 수정 코드 SHA b045d0c63dbd36022d00f7cb1f07f72d10a9724b. run5의 실제 Windows 결과(검증 SHA 022bf22f783f319d63a6b9ce86b1d1fa52ca9095)는 그대로 보존: 260 PASS/7 ERROR/8 SKIP, 실제 web 3패키지/EXE 4프로필/보고서 12개/DELUXE·PREMIUM Lighthouse 각 5회 PASS; Lighthouse 기존 간헐 원인 UNCONFIRMED. 새 SHA의 PASS로 전용하지 않는다.
- 재현 결함 2/2 코드 수정: (1) InspectorApp.__init__ active_context 초기화, worker start 실패 및 정상/실패/취소 결과 처리 후 reset; 기존 명시 보고서 열기/실패 거부 보존. 기존 test_gui_actions.py의 실제 Tk 회귀에 기본 문맥/실패 후 표시 assertion 추가. (2) source_archive는 제한된 HTML 바이트/기대 digest 확인 후 explicit POSIX 이름으로 writestr, writer 종료 후 새 reader로 실제 HTML 바이트·단일 이름·전체 CRC 검사, 무결성 실패 시 성공 manifest 없음. 기존 프로필 및 덮어쓰기 거부·권리 HOLD 보존. test_packaging.py에 writer에서 읽지 않는 회귀 추가. 추가로 ZIP 오류에 가려진 기존 test_profile --help 기대 계약(빌드 프로필 허용 목록)을 웹 host argparse epilog에 복구. test_gui_web_asset.py에 3개 허용 목록 및 preflight 미호출 회귀 추가. 실제 접근 권한 allowlist 변경 없음. 전체 코드 재작성/테스트 약화 없음.
- Linux Python 3.13.5/Xvfb 국소 하네스 4/4 PASS: 실제 zipfile로 Windows orig_filename 역슬래시 불일치 모사(수정 전 BadZipFile 재현), 수정 함수 4프로필 실제 fixture ZIP/manifest digest·CRC/HTML·profile 확인, 변조/CRC 실패 시 manifest 없음, 실제 Tk StringVar/Button/Progressbar와 통제 report/dashboard 의존성으로 누락 active_context AttributeError 재현→초기 문맥·성공/실패/취소 처리, 실제 argparse 도움말 3개 목록. 원격 발췌 FNV-1a UTF-8 및 문자 길이와 로컬 일치: source_archive a1d8430e/2311, poll 583969ea/1598, main parser 86fe5520/553. 정확 원격 blobs build_dev 0b400057f9ff51b77317ab1185a5422254c1b156, gui 5ff07c112ca47803c2c906f289684bf97676043a, host 4c81afa091741dbe6731e5ac75912d050f525812. 실제 수정된 전체 저장소 tests/compileall·Windows ZIP/EXE/전체 엔진은 NOT_RUN. git checkout DNS 실패 재현; OS 별도 실증 필요. 본 검사는 발췌/통제 의존성 시험으로 독립 감사 아님. 무진전 2+2 횟수 증가 없음.
- 다음 Luna 재검증 범위: 정확 코드 SHA b045d0c63dbd36022d00f7cb1f07f72d10a9724b (문서-only 이후 동일 코드 확인), 먼저 test_gui_actions.py, test_packaging.py, test_profile.py, test_gui_web_asset.py의 기존 7 오류 및 신규 회귀; 전체 compileall/unittest, 새 source/PYZ 프로필 실행·deny 및 web engine, 변경된 EXE 코드 기준 네 프로필 새 부모로 재빌드·해시·보고서·실행 회귀. 이전 run5와 결과 비교하고 불필요한 동일 Lighthouse 10회 반복은 하지 않아도 되나 변경 SHA에 필요한 full-lab/권한·보고서 회귀는 수행. 실 headful chooser/캡처/수동 조작, 고객 clean Windows, OS egress·전체 CI·권리 확인은 미실행/별도 게이트이며 환경 불가 시 정확 BLOCKED_ENV/NOT_RUN. 원본·비용·권한·main·운영 변경/상용 GO 금지. 발견 코드 결함은 High에 반환. Sol Max 독립 기술·보안/별도 UI 감사 NOT_RUN, 모델 가용성 MODEL_UNVERIFIED. P1 0/10 후보, P2 0/16 수용, 공식 UNASSESSED, RELEASE HOLD. 복구 기준 시작 HEAD.
