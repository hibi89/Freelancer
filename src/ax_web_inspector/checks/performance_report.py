"""Report boundary for both local lab runs and unverified imported evidence."""
from datetime import datetime
import re
from .performance import ACCESSIBILITY, LAB_HEIGHT, LAB_SCALE, LAB_WIDTH, LIGHTHOUSE_VERSION, METRICS, _number
from ..scope import ScopeError


def _clean_evidence(value, count, *, automated=False):
    source = 'SCOPED_CHROMIUM_LAB' if automated else 'LOCAL_LIGHTHOUSE_JSON_UNVERIFIED'
    if not isinstance(value,dict) or value.get('source') != source:
        raise ScopeError('LIGHTHOUSE_EVIDENCE_INVALID')
    page,version,when=value.get('page'),value.get('version'),value.get('observed_at')
    form,method=value.get('form_factor'),value.get('throttling_method')
    if type(page) is not int or not 0<=page<count or not isinstance(version,str) or not re.fullmatch(r'[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}',version) or form not in ('mobile','desktop') or method not in ('simulate','devtools','provided'):
        raise ScopeError('LIGHTHOUSE_EVIDENCE_INVALID')
    try:
        if not isinstance(when,str) or len(when)>40: raise ValueError
        stamp=datetime.fromisoformat(when)
        if stamp.tzinfo is None: raise ValueError
    except ValueError:
        raise ScopeError('LIGHTHOUSE_EVIDENCE_INVALID') from None
    metrics, audits=value.get('metrics'),value.get('accessibility')
    if not isinstance(metrics,list) or len(metrics)!=len(METRICS) or not isinstance(audits,list) or len(audits)!=len(ACCESSIBILITY):
        raise ScopeError('LIGHTHOUSE_EVIDENCE_INVALID')
    clean_metrics=[];clean_audits=[]
    for (key,unit),row in zip(METRICS.items(),metrics):
        if not isinstance(row,dict) or row.get('id')!=key or row.get('unit')!=unit:
            raise ScopeError('LIGHTHOUSE_EVIDENCE_INVALID')
        number,status=row.get('value'),row.get('status')
        measured = 'MEASURED' if automated else 'IMPORTED_UNVERIFIED'
        if not ((status=='NOT_RUN' and number is None) or (status==measured and _number(number,1e7 if unit=='ms' else 100))):
            raise ScopeError('LIGHTHOUSE_EVIDENCE_INVALID')
        clean_metrics.append({'id':key,'unit':unit,'value':number,'status':status})
    audit_statuses = ('PASS', 'FAIL', 'NOT_RUN') if automated else ('IMPORTED_PASS', 'IMPORTED_FAIL', 'NOT_RUN')
    for key,row in zip(ACCESSIBILITY,audits):
        if not isinstance(row,dict) or row.get('id')!=key or row.get('status') not in audit_statuses:
            raise ScopeError('LIGHTHOUSE_EVIDENCE_INVALID')
        clean_audits.append({'id':key,'status':row['status']})
    clean = {'source':source, 'page':page, 'version':version, 'observed_at':stamp.isoformat(),
             'form_factor':form, 'throttling_method':method, 'metrics':clean_metrics,
             'accessibility':clean_audits, 'score':None, 'sale_approved':False}
    if automated:
        chrome = value.get('chromium_version')
        if (version != LIGHTHOUSE_VERSION or form != 'mobile' or method != 'simulate'
                or not isinstance(chrome, str) or not re.fullmatch(r'[0-9]{1,4}(\.[0-9]{1,6}){3}', chrome)
                or value.get('viewport') != [LAB_WIDTH, LAB_HEIGHT] or value.get('device_scale_factor') != LAB_SCALE
                or not any(row['status'] == 'MEASURED' for row in clean_metrics)):
            raise ScopeError('LIGHTHOUSE_EVIDENCE_INVALID')
        clean.update(chromium_version=chrome, viewport=[LAB_WIDTH, LAB_HEIGHT], device_scale_factor=LAB_SCALE)
    else:
        clean['live_runner_verified'] = False
    return clean


def clean_imported_evidence(value, count):
    return _clean_evidence(value, count)


def clean_lab_runs(runs, count):
    if not isinstance(runs, list) or len(runs) != count:
        raise ScopeError('LIGHTHOUSE_EVIDENCE_INVALID')
    result = []
    counters = ('blocked_requests', 'network_errors', 'http_errors')
    for page, run in enumerate(runs):
        if not isinstance(run, dict) or type(run.get('page')) is not int or run['page'] != page:
            raise ScopeError('LIGHTHOUSE_EVIDENCE_INVALID')
        status, reason, evidence = run.get('status'), run.get('reason'), run.get('evidence')
        if status == 'MEASURED' and reason is None:
            evidence = _clean_evidence(evidence, count, automated=True)
            if evidence['page'] != page:
                raise ScopeError('LIGHTHOUSE_EVIDENCE_INVALID')
        elif (status not in ('ERROR', 'NOT_RUN') or evidence is not None or not isinstance(reason, str)
              or not re.fullmatch(r'[A-Z_]{1,64}', reason)):
            raise ScopeError('LIGHTHOUSE_EVIDENCE_INVALID')
        for key in counters:
            if key not in run:
                raise ScopeError('LIGHTHOUSE_EVIDENCE_INVALID')
            value = run[key]
            if status != 'MEASURED' and value is None:
                continue
            if type(value) is not int or not 0 <= value <= 10000000:
                raise ScopeError('LIGHTHOUSE_EVIDENCE_INVALID')
        # Earlier failure rows emitted placeholder zeroes, not observations.
        # Without measured evidence no counter is asserted, even on import.
        result.append({'page':page, 'status':status, 'reason':reason, 'evidence':evidence,
                       **{key:run[key] if status == 'MEASURED' else None for key in counters}})
    return result
