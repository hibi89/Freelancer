"""Local, redacted provenance for actual scoped HTTP responses.

No response bodies, URL paths, hostnames, cookies or raw errors are persisted.
The digest identifies the exact approved URL within an ordered scope; it is
not a guarantee of anonymity or proof of external verification.
"""
from datetime import datetime, timezone
from hashlib import sha256
from uuid import uuid4
import re
from .scope import ScopeError


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def start_evidence(plan):
    return {'run_id':uuid4().hex,'started_at':utc_now(),'finished_at':None,
            'engine':'AXWI_HTTP_RULES_V1',
            'pages':[{'page':i,'url_sha256':sha256(url.encode('utf-8')).hexdigest(),
                      'status':None,'final_page':None,'observed_at':None}
                     for i,url in enumerate(plan.pages)]}


def record_response(evidence, plan, index, response):
    row=evidence['pages'][index]
    row['status']=response.status
    row['final_page']=plan.pages.index(response.final_url or plan.pages[index])
    row['observed_at']=utc_now()


def _stamp(value):
    try:
        if not isinstance(value,str) or len(value)>40: raise ValueError
        dt=datetime.fromisoformat(value)
        if dt.tzinfo is None: raise ValueError
        return dt.astimezone(timezone.utc)
    except (ValueError,OverflowError):
        raise ScopeError('EVIDENCE_TIME_INVALID') from None


def clean_evidence(value, count, received):
    if not isinstance(value,dict) or value.get('engine')!='AXWI_HTTP_RULES_V1' or not isinstance(value.get('run_id'),str) or not re.fullmatch('[0-9a-f]{32}',value['run_id']):
        raise ScopeError('EVIDENCE_INVALID')
    start,end=_stamp(value.get('started_at')),_stamp(value.get('finished_at'))
    if start>end: raise ScopeError('EVIDENCE_TIME_INVALID')
    pages=value.get('pages')
    if not isinstance(pages,list) or len(pages)!=count: raise ScopeError('EVIDENCE_PAGE_INVALID')
    cleaned=[]; observed=0
    for i,row in enumerate(pages):
        if not isinstance(row,dict) or type(row.get('page')) is not int or row['page']!=i or not isinstance(row.get('url_sha256'),str) or not re.fullmatch('[0-9a-f]{64}',row['url_sha256']):
            raise ScopeError('EVIDENCE_PAGE_INVALID')
        status,final,when=row.get('status'),row.get('final_page'),row.get('observed_at')
        if status is None:
            if final is not None or when is not None: raise ScopeError('EVIDENCE_PAGE_INVALID')
        else:
            if type(status) is not int or not 100<=status<=599 or type(final) is not int or not 0<=final<count: raise ScopeError('EVIDENCE_PAGE_INVALID')
            dt=_stamp(when)
            if not start<=dt<=end: raise ScopeError('EVIDENCE_TIME_INVALID')
            when=dt.isoformat();observed+=1
        cleaned.append({'page':i,'url_sha256':row['url_sha256'],'status':status,'final_page':final,'observed_at':when})
    if observed!=received: raise ScopeError('EVIDENCE_COVERAGE_MISMATCH')
    return {'run_id':value['run_id'],'started_at':start.isoformat(),'finished_at':end.isoformat(),'engine':'AXWI_HTTP_RULES_V1','pages':cleaned}
