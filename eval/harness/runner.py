"""Common adapter runner. Real systems arrive in later specs; no model SDK here."""
import json
import time
import uuid
from datetime import datetime,timezone
from pathlib import Path
from typing import Protocol
from .core import validate_gold,score,aggregate,human_sample
from .judge import validate_decision
from src.ingest.review import digest,normalized_json
class Adapter(Protocol):
    system_type:str
    fixture_only:bool
    config:dict
    def answer(self,request:dict)->dict:...

def run(cases,adapter,registry,approvals,*,fixture=False,judgments=None,budget=16,manifests=None,output_root=None,judge=None):
    if adapter.fixture_only!=fixture:raise ValueError('Fixture adapter cannot be presented as a real system')
    if adapter.system_type not in ('lexgraph','flat_rag','no_retrieval'):raise ValueError('Unsupported system adapter')
    for q in cases:validate_gold(q,registry,approvals,fixture)
    if not fixture and not (manifests or {}).get('provider_budget_approved'):raise ValueError('Provider/budget approval required for real runs')
    if not fixture:
        required=('graph_sha256','corpus_sha256','dataset_sha256','split_sha256',
                  'generation_prompt','judge_prompt','generation_model','judge_model','package_versions','seed')
        if any(key not in manifests or manifests[key] is None for key in required):
            raise ValueError('Incomplete reproducibility manifest')
    started=time.perf_counter();records=[];scores=[]
    for q in cases:
        start=time.perf_counter()
        try:
            # Adapter sees no gold answer/evidence IDs or human review fields.
            output=adapter.answer({'id':q['id'],'question':q['question'],'as_of':q['as_of'],'evidence_budget':budget})
            if not isinstance(output,dict) or output.get('status') not in ('ok','error','timeout'):raise ValueError('Malformed adapter record')
            if output.get('status')=='ok' and (not isinstance(output.get('answer'),str) or not isinstance(output.get('claims'),list)):raise ValueError('Missing answer/claims')
            for key in ('supplied_evidence','retrieved_evidence'):
                if not isinstance(output.get(key,[]),list) or any(not isinstance(x,str) for x in output.get(key,[])):raise ValueError('Malformed evidence list')
            mapping=output.get('chunk_mapping',{})
            if not isinstance(mapping,dict) or any(not isinstance(k,str) or not isinstance(v,list) or not v or any(not isinstance(x,str) for x in v) for k,v in mapping.items()):raise ValueError('Malformed chunk mapping')
            for claim in output.get('claims',[]):
                if not isinstance(claim,dict) or not isinstance(claim.get('text'),str) or not isinstance(claim.get('citations'),list) or any(not isinstance(x,str) for x in claim['citations']):raise ValueError('Malformed claim')
            for key in ('supplied_evidence','retrieved_evidence'):
                units={u for identity in output.get(key,[]) for u in mapping.get(identity,[identity])}
                if len(units)>budget:raise ValueError('Evidence budget exceeded')
            if adapter.system_type=='no_retrieval' and (output.get('supplied_evidence') or output.get('retrieved_evidence')):raise ValueError('No-retrieval control must not retrieve evidence')
        except Exception as exc:
            output={'status':'timeout' if isinstance(exc,TimeoutError) else 'error','answer':'','claims':[],'supplied_evidence':[],'retrieved_evidence':[],'abstained':False,'error':str(exc),'usage':{'input_tokens':0 if fixture else None,'output_tokens':0 if fixture else None,'cost':0 if fixture else None}}
        decision=(judgments or {}).get(q['id']);judge_error=None;judge_audit=None
        if judge is not None and output.get('status')=='ok':
            try:
                judge_audit=judge(q,output,registry)
                decision=judge_audit['decision']
            except Exception as exc:
                judge_error=type(exc).__name__
                judge_audit={'error_type':type(exc).__name__}
                decision=None
        if decision is not None:
            try:validate_decision(decision,output,q)
            except (ValueError,KeyError,TypeError) as exc:judge_error=str(exc);decision=None
        scores.append(score(q,output,registry,adapter.system_type,decision));records.append({'id':q['id'],'output':output,'judgment':decision,'judgment_error':judge_error,'judge_audit':judge_audit,'elapsed_seconds':time.perf_counter()-start})
    strata={}
    for q in cases:
        key=q['dataset']+'/'+q['primary_type'];strata[key]=aggregate([s for s in scores if s['dataset']+'/'+s['stratum']==key])
    def total_usage(key):
        values=[(r['output'].get('usage') or {}).get(key) for r in records]
        return sum(values) if all(isinstance(v,(int,float)) and not isinstance(v,bool) and v>=0 for v in values) else None
    logical={'kind':'fixture-only smoke; not benchmark results' if fixture else 'real-evaluation','system_type':adapter.system_type,'config':adapter.config,'evidence_budget':budget,'manifests':manifests or {},'evidence_registry_sha256':digest(normalized_json(registry)),'cases_sha256':digest(normalized_json(cases)),'outputs':[{'id':r['id'],'output':r['output'],'judgment':r['judgment'],'judgment_error':r['judgment_error'],'judge_audit':r['judge_audit']} for r in records],'scores':scores,'aggregate':aggregate(scores),'strata':strata,'human_review_required':[] if fixture else human_sample(cases,scores),'human_review_completed':False if not fixture else None,'costs':{'input_tokens':total_usage('input_tokens'),'output_tokens':total_usage('output_tokens'),'cost':total_usage('cost')},'judge_costs':{'input_tokens':sum((r.get('judge_audit') or {}).get('raw',{}).get('usage',{}).get('input_tokens',0) for r in records if (r.get('judge_audit') or {}).get('raw',{}).get('usage')),'output_tokens':sum((r.get('judge_audit') or {}).get('raw',{}).get('usage',{}).get('output_tokens',0) for r in records if (r.get('judge_audit') or {}).get('raw',{}).get('usage')),'cost':None}}
    logical['logical_sha256']=digest(normalized_json(logical))
    if output_root:
        directory=Path(output_root)/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:8]);directory.mkdir(parents=True,exist_ok=False)
        (directory/'report.json').write_text(json.dumps(logical,indent=2,ensure_ascii=False)+'\n')
        (directory/'evidence.json').write_text(json.dumps(registry,indent=2,ensure_ascii=False)+'\n')
        (directory/'timing.json').write_text(json.dumps({'records':records,'total_seconds':time.perf_counter()-started},indent=2)+'\n')
    return logical
