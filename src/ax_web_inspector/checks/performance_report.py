"""Report boundary for imported, explicitly unverified Lighthouse evidence."""
from datetime import datetime
import re
from .performance import METRICS, ACCESSIBILITY, _number
from ..scope import ScopeError


def clean_imported_evidence(value, count):
    if not isinstance(value,dict) or value.get('source')!='LOCAL_LIGHTHOUSE_JSON_UNVERIFIED':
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
        if not ((status=='NOT_RUN' and number is None) or (status=='IMPORTED_UNVERIFIED' and _number(number,1e7 if unit=='ms' else 100))):
            raise ScopeError('LIGHTHOUSE_EVIDENCE_INVALID')
        clean_metrics.append({'id':key,'unit':unit,'value':number,'status':status})
    for key,row in zip(ACCESSIBILITY,audits):
        if not isinstance(row,dict) or row.get('id')!=key or row.get('status') not in ('IMPORTED_PASS','IMPORTED_FAIL','NOT_RUN'):
            raise ScopeError('LIGHTHOUSE_EVIDENCE_INVALID')
        clean_audits.append({'id':key,'status':row['status']})
    return {'source':'LOCAL_LIGHTHOUSE_JSON_UNVERIFIED','page':page,'version':version,'observed_at':stamp.isoformat(),'form_factor':form,'throttling_method':method,'metrics':clean_metrics,'accessibility':clean_audits,'score':None,'live_runner_verified':False,'sale_approved':False}
