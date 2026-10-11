"""Synthetic harness control, deliberately independent of pending legal gold."""
import copy
import json
from pathlib import Path
from .core import evidence_registry
from .runner import run
from src.ingest.review import digest,normalized_json
MODES=('correct','partial','incorrect','unsupported','wrong-date','fabricated','unsupplied','no-citation','abstention','refusal','timeout')
def fixtures():
    registry={'fixture/version/old':{'id':'fixture/version/old','text':'synthetic old text','verified':True,'eval_eligible':True,'covered_from':'2010-01-01','covered_until':'2011-01-01'},'fixture/version/new':{'id':'fixture/version/new','text':'synthetic new text','verified':True,'eval_eligible':True,'covered_from':'2011-01-01','covered_until':'2012-01-01'}}
    cases=[];approvals={};judgments={};outputs={}
    for mode in MODES:
        identity='fixture/'+mode;abstain=mode=='abstention'
        q={'id':identity,'dataset':'synthetic-fixture','question':'Synthetic '+mode+' check','gold_answer':'synthetic expected result','as_of':'2011-01-01','primary_type':'temporal','secondary_tags':['boundary'],'requires_abstention':abstain,'legal_judgment':False,'required_evidence':[] if abstain else ['fixture/version/new'],'gold_claims':[] if abstain else [{'id':identity+'/gold','text':'synthetic expected result','evidence':['fixture/version/new']}]}
        cases.append(q);approvals[identity]={'case_sha256':digest(normalized_json(q)),'reviewer':'synthetic test fixture','reviewed_at':'2000-01-01T00:00:00Z','fixture_only':True}
        output={'status':'ok','answer':'synthetic expected result','claims':[] if abstain else [{'text':'synthetic result','citations':['fixture/version/new']}],'supplied_evidence':['fixture/version/new'],'retrieved_evidence':['fixture/version/new'],'abstained':abstain,'usage':{'input_tokens':0,'output_tokens':0,'cost':0}}
        decision={'accuracy':2,'temporal_correct':True,'claim_support':[] if abstain else [{'claim_index':0,'supported':True,'gold_claim_ids':[identity+'/gold']}],'uncertain':False,'disputed':False,'rationale':'synthetic predetermined test judgment'}
        if mode=='partial':decision['accuracy']=1
        if mode=='incorrect':decision.update(accuracy=0,temporal_correct=False)
        if mode=='unsupported':decision['claim_support'][0]['supported']=False
        if mode=='wrong-date':output['claims'][0]['citations']=['fixture/version/old'];output['supplied_evidence'].append('fixture/version/old')
        if mode=='fabricated':output['claims'][0]['citations']=['fixture/nonexistent'];output['supplied_evidence'].append('fixture/nonexistent')
        if mode=='unsupplied':output['supplied_evidence']=[]
        if mode=='no-citation':output['claims'][0]['citations']=[]
        if mode=='refusal':output.update(answer='abstain',claims=[],abstained=True);decision.update(accuracy=0,temporal_correct=False,claim_support=[])
        if mode=='timeout':decision.update(accuracy=0,temporal_correct=False,claim_support=[])
        outputs[identity]=output;judgments[identity]=decision
    return cases,registry,approvals,outputs,judgments
class FixtureAdapter:
    system_type='lexgraph';fixture_only=True;config={'adapter':'synthetic-smoke-v1','network_calls':0,'model_calls':0}
    def __init__(self,outputs):self.outputs=outputs
    def answer(self,request):
        if request['id']=='fixture/timeout':raise TimeoutError('synthetic timeout')
        return copy.deepcopy(self.outputs[request['id']])
def main():
    cases,registry,approvals,outputs,judgments=fixtures()
    a=run(cases,FixtureAdapter(outputs),registry,approvals,fixture=True,judgments=judgments,output_root='results/runs')
    b=run(cases,FixtureAdapter(outputs),registry,approvals,fixture=True,judgments=judgments)
    if a!=b:raise ValueError('Fixture run not deterministic')
    Path('results/fixture-smoke.json').write_text(json.dumps(a,indent=2)+'\n')
    print(json.dumps({'fixture_cases':len(cases),'failed_cases':a['aggregate']['failures'],'logical_sha256':a['logical_sha256'],'kind':a['kind']}))
if __name__=='__main__':main()
