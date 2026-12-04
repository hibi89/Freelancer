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
