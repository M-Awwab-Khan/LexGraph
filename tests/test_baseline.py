"""Baseline safeguards: no model/network/DB access in these unit tests."""
import copy,json
from pathlib import Path
import pytest
from src.baseline.corpus import build_corpus
from src.baseline.index import make_index,validate_index,reference_search,vectors_valid,PgVectorIndex
from src.baseline.adapters import FlatAdapter,NoRetrievalAdapter,validate_answer
from eval.harness.core import evidence_registry
from eval.harness.judge import prompt
from src.ingest.review import digest

class Embedding:
    config={'provider':'test','model':'synthetic'}
    events=[]
    def documents(self,texts):return [[1.,0.] for _ in texts]
    def query(self,text):return [1.,0.]

class Model:
    config={'provider':'test','model':'synthetic'}
    def __init__(self,reply):self.reply=reply;self.calls=[]
    def invoke(self,instructions,data):
        self.calls.append((instructions,json.loads(data)))
        return {'text':json.dumps(self.reply),'usage':{'input_tokens':3,'output_tokens':2}}

@pytest.fixture
def corpus():
    def version(identity,start,end,text,verified=True,state='present'):
        return {'id':identity,'node_id':'article/test','text':text,'verified':verified,'eval_eligible':verified,'covered_from':start,'covered_until':end,'state':state,'sources':[{'url':'https://example.org','snapshot_sha256':'a'*64,'locator':'test'}]}
    bundle={'bundle_sha256':'test','nodes':[{'id':'article/test','label':'Test provision'}],
            'versions':[version('old','2010-01-01','2011-01-01','Old wording.'),version('new','2011-01-01','2012-01-01','New wording.'),version('unknown','2012-01-01','2013-01-01','Unreviewed',False),version('absent','2013-01-01','2014-01-01','',state='absent')],'relations':[]}
    return bundle,build_corpus(bundle)

def test_chunk_provenance_determinism_and_unreviewed_exclusion(corpus):
    bundle,c=corpus
    assert c==build_corpus(bundle) and c['evidence_units']==['absent','new','old']
    assert c['excluded_unreviewed']==1
    absent=next(x for x in c['chunks'] if x['state']=='absent')
    assert 'metadata' in absent['text'] and absent['sources']
    long=copy.deepcopy(bundle);long['versions'][0]['text']='abcdefghijklmno'*200
    small=build_corpus(long,size=120,overlap=12)
    chunks=[x for x in small['chunks'] if x['evidence_units']==['old']]
    text=long['versions'][0]['text']
    assert chunks[0]['span_start']==0 and chunks[-1]['span_end']==len(text)
    for chunk in chunks:assert text[chunk['span_start']:chunk['span_end']]==chunk['text']
    with pytest.raises(ValueError):build_corpus(bundle,size=100,overlap=100)

def test_immutable_index_ties_dates_and_dimension_failures(corpus):
    _,c=corpus;i=make_index(c,Embedding());validate_index(i)
    assert reference_search(i,[1.,0.],'2010-12-31')[0]['evidence_units']==['old']
    assert reference_search(i,[1.,0.],'2011-01-01')[0]['evidence_units']==['new']
    assert reference_search(i,[1.,0.],'2026-10-11')==[]
    tie=copy.deepcopy(i)
    for chunk in tie['chunks']:chunk['covered_from']='2010-01-01';chunk['covered_until']='2014-01-01'
    # Create a separate valid fixture corpus with tied vectors/windows.
    bundle=copy.deepcopy(corpus[0])
    for v in bundle['versions']:v['covered_from']='2010-01-01';v['covered_until']='2014-01-01'
    tied=make_index(build_corpus(bundle),Embedding())
    found=reference_search(tied,[1.,0.],'2011-01-01')
    assert [x['id'] for x in found]==sorted(x['id'] for x in found)
    bad=copy.deepcopy(i);bad['vectors'][0][0]=.5
    with pytest.raises(ValueError,match='changed'):validate_index(bad)
    bad=copy.deepcopy(i);bad['chunks'][0]['text']='tampered'
    with pytest.raises(ValueError,match='changed'):validate_index(bad)
    for vectors in [[],[[0.,0.]],[[float('nan'),1]],[[True,1]],[[1,2],[1]],[[float('inf'),1]]]:
        with pytest.raises(ValueError):vectors_valid(vectors,len(vectors))
    with pytest.raises(ValueError):reference_search(i,[1.,2.,3.],'2011-01-01')

class ReferenceStore:
    def __init__(self,index):self.index=index
    def search(self,query,day,limit):return reference_search(self.index,query,day,limit)

def test_adapter_only_sees_retrieved_evidence_and_flags_citations(corpus):
    bundle,c=corpus;i=make_index(c,Embedding());chunk=reference_search(i,[1.,0.],'2011-01-01')[0]
    model=Model({'answer':'New wording.','abstained':False,'claims':[{'text':'New wording.','citations':[chunk['id']]}]})
    adapter=FlatAdapter(ReferenceStore(i),Embedding(),model,evidence_registry(bundle))
    output=adapter.answer({'id':'q','question':'What is the wording?','as_of':'2011-01-01','evidence_budget':16})
    assert output['status']=='ok' and output['verifier_flags']==[]
    seen=model.calls[0][1]
    assert set(seen)=={'question','as_of','passages'} and len(seen['passages'])==1
    assert output['chunk_mapping'][chunk['id']]==['new']
    model.reply['claims'][0]['citations']=['fabricated']
    bad=adapter.answer({'question':'test','as_of':'2011-01-01'})
    assert bad['status']=='ok' and not bad['verifier_flags'][0]['resolved']
    model.reply['claims'][0]['citations']=['old']
    bad=adapter.answer({'question':'test','as_of':'2011-01-01'})
    assert not bad['verifier_flags'][0]['date_valid'] and not bad['verifier_flags'][0]['supplied']
    model.reply['claims'][0]['citations']=[]
    assert adapter.answer({'question':'test','as_of':'2011-01-01'})['verifier_flags'][0]['kind']=='missing-citation'
    count=len(model.calls)
    class OfflineEmbedding(Embedding):
        def query(self,text):raise AssertionError('No remote call for an uncovered date')
    adapter.embedder=OfflineEmbedding()
    empty=adapter.answer({'question':'test','as_of':'2026-10-11'})
    assert empty['abstained'] and empty['claims']==[] and len(model.calls)==count

def test_adapter_preserves_malformed_output_and_control_isolation(corpus):
    bundle,c=corpus;i=make_index(c,Embedding());model=Model({'answer':'bad'})
    adapter=FlatAdapter(ReferenceStore(i),Embedding(),model,evidence_registry(bundle))
    output=adapter.answer({'question':'test','as_of':'2011-01-01'})
    assert output['status']=='error' and output['raw_generation']['text'] and output['retrieved_evidence']
    model.reply={'answer':'Closed book.','abstained':False,'claims':[{'text':'Closed book.','citations':[]}]}
    control=NoRetrievalAdapter(model);answer=control.answer({'question':'test','as_of':'2011-01-01'})
    assert answer['status']=='ok' and answer['supplied_evidence']==answer['retrieved_evidence']==[]
    assert set(model.calls[-1][1])=={'question','as_of'}
    model.reply['claims'][0]['citations']=['invented']
    assert control.answer({'question':'test','as_of':'2011-01-01'})['status']=='error'
    with pytest.raises(ValueError):validate_answer({'answer':'x','abstained':True,'claims':[{'text':'x','citations':[]}]})

def test_judge_receives_actual_supplied_text(corpus):
    bundle,c=corpus
    q={'question':'q','as_of':'2011-01-01','gold_answer':'New wording.','gold_claims':[],'required_evidence':['new']}
    answer={'answer':'New wording.','claims':[],'supplied_context':[{'id':'chunk/x','text':'Unrelated fragment.'}]}
    request=prompt(q,answer,evidence_registry(bundle));body=json.loads(request['data'])
    assert body['supplied_passages'][0]['text']=='Unrelated fragment.'
    assert 'gold text alone' in request['instructions'] and request['version']=='LexGraphPK-judge-v2'

@pytest.mark.local_sources
def test_actual_accepted_corpus_has_no_unreviewed_units():
    from src.baseline.corpus import accepted_corpus
    c=accepted_corpus(Path(__file__).resolve().parents[1])
    assert len(c['evidence_units'])==len(c['chunks'])==37
    assert all(x['verified'] and x['sources'] for x in c['chunks'])
