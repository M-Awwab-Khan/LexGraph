"""Judge follow-up must preserve generated answers and successful decisions."""
from copy import deepcopy
from scripts import followup_generation_judgments as module


def test_shared_failed_judge_gets_one_call_and_original_answer_is_immutable(monkeypatch):
    original={'sha256':'original','output':{'status':'ok','claims':[]},
              'judgment':{'decision':None,'error':{'exception_type':'TimeoutError'}},
              'candidate_judgment':{'decision':None,'error':{'exception_type':'TimeoutError'},'reused_released_judgment':True}}
    before=deepcopy(original);calls=[]
    def judge(*args):
        calls.append(args)
        return {'decision':{'fixture_only':True},'error':None}
    monkeypatch.setattr(module,'judge_answer',judge)
    monkeypatch.setattr(module,'score',lambda q,o,r,s,d:{'decision':d})
    actual=module.followup({'id':'synthetic/1'},original,object(),{},'flat_rag')
    assert len(calls)==1 and original==before
    assert actual['output']==original['output']
    assert actual['judgment']['decision']==actual['candidate_judgment']['decision']
    assert actual['followup_original_sha256']=='original'


def test_successful_judgment_is_not_replaced_when_candidate_failed(monkeypatch):
    passed={'decision':{'fixture_only':'keep'},'error':None}
    original={'sha256':'original','output':{'status':'error','claims':[],'candidate_claims':[],
              'raw_generation':None,'verification_status':'pipeline-error'},
              'judgment':passed,'candidate_judgment':{'decision':None,'error':{'exception_type':'TimeoutError'}}}
    monkeypatch.setattr(module,'judge_answer',lambda *args:{'decision':None,'error':{'exception_type':'TimeoutError'}})
    monkeypatch.setattr(module,'score',lambda q,o,r,s,d:{'decision':d})
    actual=module.followup({'id':'synthetic/2'},original,object(),{},'flat_rag')
    assert actual['judgment']==passed
    assert actual['candidate_judgment']['decision'] is None
    assert actual['output']==original['output']
