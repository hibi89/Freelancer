"""Normalize only allowlisted Lighthouse measurements and audit IDs."""
import json
import math
import re
from datetime import datetime
from pathlib import Path
from ..scope import ScopeError, normalize_url
from .performance_status import unavailable_reason

METRICS = {
    'largest-contentful-paint': 'ms',
    'first-contentful-paint': 'ms',
    'total-blocking-time': 'ms',
    'speed-index': 'ms',
    'cumulative-layout-shift': 'unitless',
}
ACCESSIBILITY = ('image-alt', 'label', 'button-name', 'link-name', 'html-has-lang', 'color-contrast')
MAX_INPUT = 8 * 1024 * 1024
LIGHTHOUSE_VERSION = "13.7.0"
LAB_WIDTH, LAB_HEIGHT, LAB_SCALE = 390, 844, 2


def _number(value, maximum):
    return type(value) in (int, float) and 0 <= value <= maximum and math.isfinite(value)


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ScopeError('LIGHTHOUSE_DUPLICATE_KEY')
        result[key] = value
    return result


def _parse(raw, expected, page_index, *, automated=False):
    if not isinstance(raw, bytes) or len(raw) > MAX_INPUT:
        raise ScopeError('LIGHTHOUSE_INPUT_LIMIT')
    try:
        data = json.loads(raw, object_pairs_hook=_unique)
    except (ValueError, UnicodeError, RecursionError):
        raise ScopeError('LIGHTHOUSE_JSON_INVALID') from None
    if not isinstance(data, dict) or data.get('runtimeError'):
        raise ScopeError('LIGHTHOUSE_RUN_FAILED')
    version = data.get('lighthouseVersion')
    timestamp = data.get('fetchTime')
    if not isinstance(version, str) or not re.fullmatch(r'[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}', version):
        raise ScopeError('LIGHTHOUSE_VERSION_INVALID')
    try:
        if not isinstance(timestamp, str) or len(timestamp) > 40:
            raise ValueError
        when = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
        if when.tzinfo is None:
            raise ValueError
    except ValueError:
        raise ScopeError('LIGHTHOUSE_TIME_INVALID') from None
    for key in ('requestedUrl', 'finalDisplayedUrl'):
        if normalize_url(data.get(key)) != expected:
            raise ScopeError('LIGHTHOUSE_TARGET_MISMATCH')
    audits = data.get('audits')
    config = data.get('configSettings')
    if not isinstance(audits, dict) or not isinstance(config, dict):
        raise ScopeError('LIGHTHOUSE_SCHEMA_INVALID')
    form = config.get('formFactor')
    method = config.get('throttlingMethod')
    if form not in ('mobile', 'desktop') or method not in ('simulate', 'devtools', 'provided'):
        raise ScopeError('LIGHTHOUSE_SETTINGS_INVALID')
    metrics = []
    for key, unit in METRICS.items():
        audit = audits.get(key)
        value = audit.get('numericValue') if isinstance(audit, dict) else None
        accepted_units = ('ms', 'millisecond') if unit == 'ms' else (unit,)
        valid = (isinstance(audit, dict) and audit.get('scoreDisplayMode') == 'numeric'
                 and audit.get('numericUnit') in accepted_units and not audit.get('errorMessage')
                 and _number(value, 1e7 if unit == 'ms' else 100))
        measured = 'MEASURED' if automated else 'IMPORTED_UNVERIFIED'
        metrics.append({'id': key, 'unit': unit, 'value': value if valid else None, 'status': measured if valid else 'NOT_RUN'})
    accessibility = []
    for key in ACCESSIBILITY:
        audit = audits.get(key)
        score = audit.get('score') if isinstance(audit, dict) else None
        outcome = 'NOT_RUN'
        if isinstance(audit, dict) and audit.get('scoreDisplayMode') == 'binary' and not audit.get('errorMessage') and _number(score, 1):
            outcome = 'PASS' if score == 1 else 'FAIL'
            if not automated:
                outcome = 'IMPORTED_' + outcome
        accessibility.append({'id': key, 'status': outcome})
    if automated:
        chrome = data.get('chromiumVersion')
        screen = config.get('screenEmulation')
        if (version != LIGHTHOUSE_VERSION or form != 'mobile' or method != 'simulate'
                or not isinstance(chrome, str) or not re.fullmatch(r'[0-9]{1,4}(\.[0-9]{1,6}){3}', chrome)
                or screen != {'width': LAB_WIDTH, 'height': LAB_HEIGHT, 'deviceScaleFactor': LAB_SCALE}):
            raise ScopeError('LIGHTHOUSE_SETTINGS_INVALID')
        if not any(item['status'] == 'MEASURED' for item in metrics):
            raise ScopeError(unavailable_reason(audits))
        return {'source': 'SCOPED_CHROMIUM_LAB', 'page': page_index, 'version': version,
                'chromium_version': chrome, 'observed_at': when.isoformat(), 'form_factor': form,
                'throttling_method': method, 'viewport': [LAB_WIDTH, LAB_HEIGHT], 'device_scale_factor': LAB_SCALE,
                'metrics': metrics, 'accessibility': accessibility, 'score': None, 'sale_approved': False}
    return {'source': 'LOCAL_LIGHTHOUSE_JSON_UNVERIFIED', 'page': page_index, 'version': version,
            'observed_at': when.isoformat(), 'form_factor': form, 'throttling_method': method,
            'metrics': metrics, 'accessibility': accessibility, 'score': None,
            'live_runner_verified': False, 'sale_approved': False}


def parse_lighthouse(raw, plan, page_index=0):
    if type(page_index) is not int or not 0 <= page_index < len(plan.pages):
        raise ScopeError('LIGHTHOUSE_PAGE_DENIED')
    return _parse(raw, plan.pages[page_index], page_index)


def load_lighthouse(path, plan, page_index=0):
    with Path(path).open('rb') as f:
        return parse_lighthouse(f.read(MAX_INPUT + 1), plan, page_index)


def main(argv=None):
    import argparse
    from ..scope import ScanPlan
    from ..orchestrator_profile import require_package
    parser = argparse.ArgumentParser(description='Import local Lighthouse JSON; no network or live verification')
    parser.add_argument('--input', required=True)
    parser.add_argument('--url', required=True)
    parser.add_argument('--package', choices=['DELUXE', 'PREMIUM'], required=True)
    parser.add_argument('--authorized', action='store_true')
    parser.add_argument('--terms-checked', action='store_true')
    args = parser.parse_args(argv)
    try:
        require_package(args.package)
        result = load_lighthouse(args.input, ScanPlan(args.url, args.authorized, args.terms_checked))
    except (ScopeError, OSError):
        print(json.dumps({'status': 'IMPORT_REJECTED', 'sale_approved': False}))
        return 2
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
