"""Deterministic gold, citation and denominator checks; semantic scores external."""
import math
from collections import defaultdict
from src.ingest.review import digest,normalized_json

def evidence_registry(bundle):
    registry={v['id']:v for v in bundle['versions']}
    for r in bundle.get('relations',[]):
        registry[r['id']]={**r,'kind':'relation','eval_eligible':r['verified'],'text':normalized_json(r['scope'])}
    return registry

def valid_at(evidence,day):
    return bool(day and evidence.get('verified') and evidence.get('eval_eligible',False) and evidence['covered_from']<=day<evidence['covered_until'])

def validate_gold(question,registry,approvals,fixture=False):
    if not question.get('as_of'):raise ValueError('Missing reviewed as_of')
    from datetime import date
    date.fromisoformat(question['as_of'])
    pin=digest(normalized_json(question))
    record=approvals.get(question['id'])
    if not record or record.get('case_sha256')!=pin or not record.get('reviewer') or not record.get('reviewed_at'):raise ValueError('Gold not approved or changed')
    if record.get('fixture_only') and not fixture:raise ValueError('Synthetic approval cannot authorize real gold')
    if question.get('legal_judgment') and not record.get('judgment_approved'):raise ValueError('Legal judgment pending')
    required=question['required_evidence']+question.get('gold_relations',[])
    if question.get('requires_abstention'):
        if required:raise ValueError('Abstention case must not require answer evidence')
    elif not required or not question['gold_claims']:raise ValueError('Missing gold evidence/claims')
    for identity in required:
        if identity.startswith('spike:') or identity not in registry:raise ValueError('Unknown gold evidence')
        if not valid_at(registry[identity],question['as_of']):raise ValueError('Unreviewed or wrong-date gold')
    claim_ids=[c['id'] for c in question['gold_claims']]
    if len(claim_ids)!=len(set(claim_ids)):raise ValueError('Duplicate gold claim')
    for claim in question['gold_claims']:
        if not claim['evidence'] or not set(claim['evidence'])<=set(required):raise ValueError('Unsupported gold claim')
    return True

def verify_citation(identity,answer,registry,day):
    supplied=answer.get('supplied_evidence',[])
    mapping=answer.get('chunk_mapping',{})
    units=mapping.get(identity,[identity])
    if not isinstance(units,list) or not units:return {'resolved':False,'supplied':identity in supplied,'date_valid':False,'units':[]}
    return {'resolved':all(u in registry for u in units),'supplied':identity in supplied,'date_valid':all(u in registry and valid_at(registry[u],day) for u in units),'units':units}

def score(question,answer,registry,system,judgment=None):
    if system not in ('lexgraph','flat_rag','no_retrieval'):raise ValueError('Unknown adapter type')
    control=system=='no_retrieval';claims=answer.get('claims',[]);failed=answer.get('status')!='ok'
    cited=[c for c in claims if c.get('citations')];verified=[]
    for claim in cited:
        verified.append([verify_citation(x,answer,registry,question['as_of']) for x in claim['citations']])
    decisions={d['claim_index']:d for d in (judgment or {}).get('claim_support',[])}
    supported=0;covered=set()
    gold_ids={c['id'] for c in question['gold_claims']}
    all_support_decided=all(i in decisions for i,c in enumerate(claims) if c.get('citations'))
    for index,claim in enumerate(claims):
        checks=[verify_citation(x,answer,registry,question['as_of']) for x in claim.get('citations',[])]
        decision=decisions.get(index,{})
        if checks and all(x['resolved'] and x['supplied'] and x['date_valid'] for x in checks) and decision.get('supported'):
            supported+=1
            cited_units={u for x in checks for u in x['units']}
            for gold in question['gold_claims']:
                if gold['id'] in decision.get('gold_claim_ids',[]) and set(gold['evidence'])<=cited_units:covered.add(gold['id'])
    flattened=[x for group in verified for x in group]
    retrieved=set()
    for identity in answer.get('retrieved_evidence',[]):
        retrieved.update(answer.get('chunk_mapping',{}).get(identity,[identity]))
    required=set(question['required_evidence']+question.get('gold_relations',[]));recall=len(required&retrieved)
    accuracy=0 if failed else (judgment or {}).get('accuracy')
    if accuracy is not None and (isinstance(accuracy,bool) or accuracy not in (0,1,2)):raise ValueError('Accuracy must be 0/1/2')
    abstain=bool(answer.get('abstained'))
    temporal=question['primary_type']=='temporal' or 'temporal' in question.get('secondary_tags',[])
    temporal_ok=False if failed else (judgment or {}).get('temporal_correct')
    if not control and any(not x['resolved'] or not x['supplied'] or not x['date_valid'] for x in flattened):temporal_ok=False
    abstention_ok=False
    if abstain and not failed and not claims:
        abstention_ok=None if accuracy is None else accuracy==2
    if question.get('requires_abstention'):temporal_ok=abstention_ok
    elif abstain:temporal_ok=False
    def metric(n,d,reason=None,pending=False):return {'numerator':n,'denominator':d,'value':None if reason or pending or not d else n/d,'reason':reason or ('judgment-pending' if pending else ('zero-denominator' if not d else None))}
    absent='not applicable to no-retrieval research control'
    return {'id':question['id'],'dataset':question['dataset'],'stratum':question['primary_type'],'failed':failed,'failure':answer.get('error') if failed else None,'accuracy':metric(accuracy or 0,2,pending=accuracy is None),'required_abstention':metric(int(bool(abstention_ok)),1,pending=abstention_ok is None) if question.get('requires_abstention') else metric(0,0,'not an abstention case'),'temporal':metric(int(bool(temporal_ok)),1,pending=temporal_ok is None) if temporal else metric(0,0,'not a temporal case'),'citation_resolution':metric(sum(x['resolved'] for x in flattened),len(flattened),absent if control else None),'citation_membership':metric(sum(x['supplied'] for x in flattened),len(flattened),absent if control else None),'citation_date':metric(sum(x['date_valid'] for x in flattened),len(flattened),absent if control else None),'support_precision':metric(supported,len(cited),absent if control else None,pending=not all_support_decided and not failed),'citation_completeness':metric(len(covered),len(gold_ids),absent if control else None,pending=not all_support_decided and not failed),'retrieval_recall':metric(recall,len(required),absent if control else None),'all_gold_recall':metric(int(bool(required) and required<=retrieved),1 if required else 0,absent if control else ('no required evidence' if not required else None)),'judge_disputed':bool((judgment or {}).get('disputed'))}

def aggregate(items):
    result={}
    for name in ('accuracy','temporal','required_abstention','citation_resolution','citation_membership','citation_date','support_precision','citation_completeness','retrieval_recall','all_gold_recall'):
        values=[i[name] for i in items];usable=[v for v in values if v['denominator'] and v['reason'] not in ('not applicable to no-retrieval research control',)]
        n=sum(v['numerator'] for v in usable);d=sum(v['denominator'] for v in usable);pending=sum(v['reason']=='judgment-pending' for v in usable)
        result[name]={'numerator':n,'denominator':d,'value':None if pending or not d else n/d,'pending':pending,'excluded':len(values)-len(usable),'reason':'judgment-pending' if pending else ('not-applicable/zero-denominator' if not d else None)}
    result['attempted']=len(items);result['failures']=sum(i['failed'] for i in items)
    return result

def human_sample(questions,scores,seed='human-review-v1'):
    ids=sorted((q['id'] for q in questions),key=lambda identity:digest(seed+identity));count=min(len(ids),max(10,math.ceil(len(ids)*.1)))
    required=set(ids[:count]);required.update(q['id'] for q in questions if 'boundary' in q.get('secondary_tags',[]));required.update(s['id'] for s in scores if s.get('judge_disputed'))
    return sorted(required)
