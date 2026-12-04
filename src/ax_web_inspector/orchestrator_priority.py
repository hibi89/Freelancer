"""Premium improvement ordering from existing evidence; no invented score."""

ADVICE = {
    'http_missing': '해당 페이지의 존재 여부와 주소를 확인하고 잘못된 연결을 수정하십시오.',
    'link_http_missing': '내부 링크가 가리키는 페이지를 확인하고 올바른 주소로 수정하십시오.',
    'http_server_error': '서버 오류 로그를 확인하고 동일 조건에서 재측정하십시오.',
    'link_http_server_error': '링크 대상 서버 오류를 확인하고 재측정하십시오.',
    'http_unconfirmed': '접근 제한 또는 응답 상태를 확인한 뒤 허가 범위에서 재측정하십시오.',
    'link_http_unconfirmed': '대상 링크의 접근 제한 및 응답 상태를 확인하십시오.',
    'javascript_exception': '브라우저 개발자 도구에서 예외를 재현하고 원인 코드를 확인하십시오.',
    'console_error': '콘솔 오류를 재현하고 애플리케이션 및 자원 상태를 확인하십시오.',
    'broken_image_candidate': '이미지 경로와 실제 로딩 여부를 확인하십시오. 차단된 자원은 별도로 확인하십시오.',
    'missing_title': '페이지를 설명하는 고유한 제목을 작성하십시오.',
    'missing_description': '페이지 내용에 맞는 설명 메타 태그를 검토하십시오.',
    'h1_count_not_one': '문서의 제목 계층과 주요 제목을 검토하십시오.',
    'canonical_count_not_one': '대표 URL 지정 필요성과 중복 선언을 검토하십시오.',
    'duplicate_robots_meta': 'robots 메타 선언의 중복과 충돌을 검토하십시오.',
    'rendered_missing_title': '렌더링 후 제목이 없으므로 자바스크립트 실행 및 제목 설정을 확인하십시오.',
    'rendered_missing_description': '렌더링 후 설명 메타 태그 설정을 확인하십시오.',
    'rendered_h1_count_not_one': '렌더링 후 주요 제목 구조를 확인하십시오.',
    'rendered_canonical_count_not_one': '렌더링 후 대표 URL 선언을 확인하십시오.',
    'rendered_duplicate_robots_meta': '렌더링 후 robots 메타 선언 중복을 확인하십시오.',
    'duplicate_title': '관측된 페이지 간 제목 중복이 의도된 것인지 확인하십시오.',
    'duplicate_description': '관측된 페이지 간 설명 중복을 확인하십시오.',
    'overlapping_control_candidates': '겹침 후보의 위치와 클릭 가능 영역을 PC·모바일에서 수동 확인하십시오.',
    'clipped_control_candidates': '버튼 및 입력 요소의 내용이 잘리는지 확인하고 크기와 overflow 설정을 조정하십시오.',
    'solid_background_contrast_candidates': '단색 배경에서 글자 대비가 낮은 후보를 확인하고 실제 색상과 접근성 기준을 검토하십시오.',
    'horizontal_overflow': '해당 화면 너비에서 고정 폭 요소와 레이아웃 넘침을 확인하십시오.',
    'small_control_candidates': '조작 요소의 크기 및 간격을 수동 확인하십시오.',
    'missing_image_alt': '정보성 이미지의 대체 텍스트와 장식용 이미지 처리를 확인하십시오.',
    'unnamed_field_candidates': '입력 요소의 접근 가능한 이름과 라벨 연결을 확인하십시오.',
    'unnamed_button_candidates': '버튼의 접근 가능한 이름을 확인하십시오.',
    'missing_document_language': '문서의 주 언어에 맞는 lang 속성을 확인하십시오.',
}


def improvement_plan(rows):
    """Group by check rule, not by viewport; counts are evidence not defects.

    Input rows must be trusted internal findings or validated report rows.
    Never score partial scans or treat unavailable tests as passed.
    """
    groups = {}
    severity_rank = {'HIGH': 0, 'MEDIUM': 1, 'INFO': 2}
    for row in rows:
        if row['outcome'] not in ('WARN', 'FAIL') or row['severity'] not in ('HIGH','MEDIUM'):
            continue
        key = (row['req'], row['rule'])
        groups.setdefault(key, []).append(row)
    result = []
    for (req, rule), items in groups.items():
        pages = sorted({r['page'] for r in items if r['page'] >= 0})
        viewports = sorted({r['viewport'] for r in items if r['viewport']})
        severity = min((r['severity'] for r in items), key=severity_rank.get)
        result.append({'req':req,'rule':rule,'severity':severity,'pages':pages,
                       'viewports':viewports,'evidence_rows':len(items),
                       'confirmed_failure':any(r['outcome']=='FAIL' for r in items),
                       'advice':ADVICE.get(rule,'해당 검사 근거를 확인하고 재현한 뒤 개선 여부를 판단하십시오.')})
    result.sort(key=lambda r:(severity_rank[r['severity']],not r['confirmed_failure'],-len(r['pages']),r['req'],r['rule']))
    return {'score_status':'INCOMPLETE','priorities':result,
            'unmeasured_rows':sum(r['outcome'] in ('NOT_RUN','ERROR') for r in rows)}
