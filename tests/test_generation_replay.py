"""A missing judge response must not turn an offline replay into a new judgment."""
from copy import deepcopy
import pytest
from scripts.replay_generation_evaluation import replay_successful_output,recorded_clock
from src.retrieval.dates import resolve_date


def test_pending_judgment_replays_output_without_replacing_failure():
    question={'id':'fixture/1','question':'Synthetic question','as_of':'2025-01-01'}
    original={'sha256':'original-checksum','output':{'status':'ok','claims':[]},
              'judgment':{'decision':None,'error':{'exception_type':'TimeoutError'}}}
    before=deepcopy(original)
    calls=[]

    class Adapter:
        def answer(self, request):
            calls.append(request)
            return deepcopy(original['output'])

    audit=replay_successful_output(question,original,Adapter())
    assert audit['generation_support_exact_match'] is True
    assert audit['judgments_replayed'] is False
    assert original==before
    assert calls==[{'question':'Synthetic question','as_of':'2025-01-01','evidence_budget':16}]


def test_output_drift_is_not_accepted_as_a_partial_replay():
    class Adapter:
        def answer(self, request):
            return {'status':'ok','claims':[{'text':'Changed output'}]}

    with pytest.raises(ValueError,match='differs'):
        replay_successful_output({'id':'fixture/1','question':'Synthetic','as_of':'2025-01-01'},
                                 {'sha256':'original','output':{'status':'ok','claims':[]}},Adapter())


def test_replay_uses_recorded_clock_without_changing_explicit_query_date():
    original=resolve_date('What is current at 2010-04-19?',{},as_of='2010-04-19',today='2026-10-14')
    later=resolve_date('What is current at 2010-04-19?',{},as_of='2010-04-19',today='2026-10-15')
    assert later!=original
    clock=recorded_clock({'date_resolution':original})
    assert clock=='2026-10-14'
    assert resolve_date('What is current at 2010-04-19?',{},as_of='2010-04-19',today=clock)==original
    assert original['as_of']=='2010-04-19'
