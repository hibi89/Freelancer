"""Bounded read-only index of existing report folders; no new database."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re

from .gui_actions import _plain, report_folder
from .orchestrator_profile import allowed_packages, require_package
from .report import MODES, validate_result
from .scope import ScopeError

RUN = re.compile(r'axwi-[0-9a-f]{32}')
MAX_ENTRIES = 2000
MAX_RECORDS = 50
MAX_RESULT = 16 * 1024 * 1024


def _candidate(root, run_id):
    if type(run_id) is not str or not RUN.fullmatch(run_id):
        raise ValueError('HISTORY_ID_INVALID')
    path = root / run_id
    _plain(path, directory=True)
    if path.resolve(strict=True).parent != root:
        raise ValueError('HISTORY_PATH_INVALID')
    manifest = path / 'manifest.json'
    info = _plain(manifest)
    if not 0 < info.st_size <= 16384:
        raise ValueError('HISTORY_MANIFEST_INVALID')
    with manifest.open('rb') as f:
        data = json.loads(f.read(16385))
    if (not isinstance(data, dict) or data.get('manifest_version') != 1
            or data.get('sale_approved') is not False or data.get('package') not in allowed_packages()
            or data.get('mode') not in MODES or data.get('status') != MODES[data['mode']][0]):
        raise ValueError('HISTORY_MANIFEST_INVALID')
    return path, data, info.st_mtime


def list_reports(root):
    root = Path(root).resolve(strict=True)
    records = []
    limited = False
    with os.scandir(root) as entries:
        for index, entry in enumerate(entries):
            if index >= MAX_ENTRIES:
                limited = True
                break
            if not RUN.fullmatch(entry.name):
                continue
            try:
                _, data, stamp = _candidate(root, entry.name)
                records.append((stamp, {'id': entry.name, 'package': data['package'], 'mode': data['mode'],
                                         'modified_at': datetime.fromtimestamp(stamp, timezone.utc).isoformat(),
                                         'integrity': 'UNVERIFIED'}))
            except (OSError, ValueError, TypeError, OverflowError, RuntimeError, RecursionError):
                continue
    records.sort(key=lambda item: (item[0], item[1]['id']), reverse=True)
    return {'records': [r for _, r in records[:MAX_RECORDS]], 'limited': limited or len(records) > MAX_RECORDS}


def verified_report(root, run_id):
    root = Path(root).resolve(strict=True)
    try:
        path, manifest, _ = _candidate(root, run_id)
        require_package(manifest['package'])
        verified = report_folder(path, root, manifest['status'])
        if verified is None:
            raise ValueError('HISTORY_INTEGRITY')
        result_path = verified / 'result.json'
        if not 0 < _plain(result_path).st_size <= MAX_RESULT:
            raise ValueError('HISTORY_RESULT_SIZE')
        with result_path.open('rb') as f:
            raw = f.read(MAX_RESULT + 1)
        if len(raw) > MAX_RESULT:
            raise ValueError('HISTORY_RESULT_SIZE')
        result = validate_result(json.loads(raw))
        if (result['package'], result['mode']) != (manifest['package'], manifest['mode']):
            raise ValueError('HISTORY_RESULT_MISMATCH')
        return verified, result
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RuntimeError, RecursionError):
        raise ScopeError('REPORT_NOT_VERIFIED') from None
