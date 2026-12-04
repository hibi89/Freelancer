"""Bounded reproduction context, without storing approved URL text."""
from hashlib import sha256
from importlib.metadata import PackageNotFoundError, version
import platform
import re
from html import escape
from .scope import ScopeError

LIMITS = {'max_pages': 10, 'max_requests': 120, 'max_bytes': 16 * 1024 * 1024,
          'total_seconds': 600, 'request_seconds': 30}
VERSION = re.compile(r'[0-9]+(?:\.[0-9]+){1,3}(?:[a-z0-9.+-]{0,20})?\Z', re.I)
DIGEST = re.compile(r'[0-9a-f]{64}\Z')


def safe_version(value):
    return value if isinstance(value, str) and len(value) <= 40 and VERSION.fullmatch(value) else None


def capture_context(plan, mode):
    try:
        playwright = safe_version(version('playwright')) if mode == 'SCOPED_BROWSER_PARTIAL' else None
    except PackageNotFoundError:
        playwright = None
    return {'rule_version': 'AXWI_RULES_V1', 'python': safe_version(platform.python_version()),
            'playwright': playwright, 'limits': {key: getattr(plan, key) for key in LIMITS},
            'resources': [{'id': i, 'url_sha256': sha256(url.encode('utf-8')).hexdigest()}
                          for i, url in enumerate(plan.resources)]}


def clean_context(value, page_count, mode):
    if mode not in ('SCOPED_HTTP_PARTIAL', 'SCOPED_BROWSER_PARTIAL') or not isinstance(value, dict) or set(value) != {'rule_version', 'python', 'playwright', 'limits', 'resources'} or value['rule_version'] != 'AXWI_RULES_V1':
        raise ScopeError('SCAN_CONTEXT_INVALID')
    for key in ('python', 'playwright'):
        if value[key] is not None and safe_version(value[key]) is None:
            raise ScopeError('SCAN_CONTEXT_VERSION_INVALID')
    if mode == 'SCOPED_HTTP_PARTIAL' and value['playwright'] is not None:
        raise ScopeError('SCAN_CONTEXT_VERSION_INVALID')
    limits = value['limits']
    if not isinstance(limits, dict) or set(limits) != set(LIMITS) or any(type(limits[k]) is not int or not 1 <= limits[k] <= maximum for k, maximum in LIMITS.items()) or limits['max_pages'] < page_count:
        raise ScopeError('SCAN_CONTEXT_LIMIT_INVALID')
    resources = value['resources']
    if not isinstance(resources, list) or len(resources) > 40:
        raise ScopeError('SCAN_CONTEXT_RESOURCE_INVALID')
    clean = []
    for i, row in enumerate(resources):
        if not isinstance(row, dict) or set(row) != {'id', 'url_sha256'} or type(row['id']) is not int or row['id'] != i or not isinstance(row['url_sha256'], str) or not DIGEST.fullmatch(row['url_sha256']):
            raise ScopeError('SCAN_CONTEXT_RESOURCE_INVALID')
        clean.append(dict(row))
    if len({r['url_sha256'] for r in clean}) != len(clean):
        raise ScopeError('SCAN_CONTEXT_RESOURCE_INVALID')
    return {'rule_version': value['rule_version'], 'python': value['python'], 'playwright': value['playwright'], 'limits': dict(limits), 'resources': clean}


def context_html(context):
    e = lambda x: escape(str(x), quote=True)
    labels = {'max_pages': '최대 페이지', 'max_requests': '최대 요청', 'max_bytes': '최대 응답 바이트',
              'total_seconds': '전체 제한(초)', 'request_seconds': '요청 제한(초)'}
    limits = ' · '.join(e(labels[k]) + ': ' + e(context['limits'][k]) for k in LIMITS)
    rows = ''.join('<tr><td>'+e(r['id'])+'</td><td>'+e(r['url_sha256'])+'</td></tr>' for r in context['resources'])
    return ('<h2>재현 조건 및 승인 자원</h2><p>규칙 계약: '+e(context['rule_version'])+' · Python '+e(context['python'] or '미확인')+' · Playwright '+e(context['playwright'] or '미기록')+'</p><p>'+limits+'</p>'
            '<p>승인 자원 '+e(len(context['resources']))+'개. 동일한 승인 입력과 검사 모드로 다시 실행하십시오. 해시만으로 원래 주소를 복원하거나 실제 접근 권한을 입증할 수 없습니다.</p>'
            '<table><thead><tr><th>자원 ID</th><th>URL 식별값</th></tr></thead><tbody>'+(rows or '<tr><td colspan="2">승인 자원 없음</td></tr>')+'</tbody></table>')
