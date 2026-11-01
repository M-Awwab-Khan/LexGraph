"""Meaningful synthetic retrieval/date/cache tests; no live model required."""
from copy import deepcopy
import json
from pathlib import Path
import pytest
from tests.test_graph_queries import fixture_data, P, E, S
from src.graph import GraphSnapshot
from src.retrieval import resolve_date, expand, RetrievalConfig, GraphRetriever
from src.retrieval.cache import CachedEmbeddings
from src.retrieval.index import ReferenceIndex
from src.baseline.corpus import build_corpus
from src.baseline.index import make_index

ROOT = Path(__file__).resolve().parents[1]


class Embeddings:
    config = {'provider':'synthetic','model':'test-embedding','query_task':'RETRIEVAL_QUERY','auto_truncate':False}
    def __init__(self): self.calls=0; self.events=[]
    def documents(self,texts): return [[1.,0.] for _ in texts]
    def query(self,text): self.calls+=1; self.events.append({'input_tokens':None,'cost':None}); return [1.,0.]


@pytest.fixture
def setup():
    snapshot = GraphSnapshot(fixture_data())
    bundle = {'bundle_sha256':snapshot.bundle_sha256,'nodes':list(snapshot.nodes.values()),'versions':list(snapshot.versions.values()),'relations':list(snapshot.relations.values())}
    embedder = Embeddings(); index = make_index(build_corpus(bundle),embedder)
    return snapshot, ReferenceIndex(index), embedder


@pytest.mark.parametrize('question,expected', [('as of 2017-01-07','2017-01-07'),('on 7 January 2017','2017-01-07'),('on January 7, 2017','2017-01-07'),('before the 21st Amendment','2015-01-06'),('after the 23rd Amendment','2017-01-07'),('before the twenty-third Amendment','2017-01-06'),("after the 23rd Amendment's assent",'2017-03-30')])
def test_sourced_dates(setup,question,expected):
    snapshot,_,_=setup
    result=resolve_date(question,snapshot.instruments,today='2026-10-13')
    assert result['as_of']==expected and result['assumed_date'] is False
    if '23' in question and 'assent' not in question: assert result['warnings']


@pytest.mark.parametrize('question,resolution', [('in 2015','ambiguous-today'),('between 2015 and 2017','ambiguous-today'),('2015-01-07 and 2019-01-07','ambiguous-today'),('before the 99th Amendment','unsupported-today'),('yesterday','unsupported-today'),('What is the wording?','default-today'),('currently','current')])
def test_ambiguity_and_defaults(setup,question,resolution):
    snapshot,_,_=setup
    result=resolve_date(question,snapshot.instruments,today='2026-10-13')
    assert result['resolution']==resolution and result['as_of']=='2026-10-13'
    assert result['assumed_date']==(resolution!='current')
    if resolution in ('ambiguous-today','unsupported-today'): assert result['warnings']


def test_explicit_date_wins_and_source_date_is_not_hardcoded(setup):
    snapshot,_,_=setup
    r=resolve_date('2019-01-07',snapshot.instruments,as_of='2017-01-07',today='2026-10-13')
    assert r['as_of']=='2017-01-07' and r['warnings'] and r['resolution']=='explicit'
    instruments=snapshot.instruments; instruments['23']['effective_on']='2020-01-02'
    assert resolve_date('before the 23rd Amendment',instruments)['as_of']=='2020-01-01'


@pytest.mark.parametrize('question', ['',None,'2017-02-30','on February 30, 2017','x'*20001])
def test_invalid_question_dates(setup,question):
    with pytest.raises(ValueError): resolve_date(question,setup[0].instruments)


@pytest.mark.parametrize('budget',[1,2,3,4,8,16])
def test_atomic_budget_temporal_scope_and_no_leakage(setup,budget):
    snapshot,_,_=setup
    result=expand(snapshot,[P+'/version/2017-01-07'],'2017-01-07',config=RetrievalConfig(entry_k=1,evidence_budget=budget))
    assert len(result['evidence_ids'])<=budget and len(result['evidence_ids'])==len(set(result['evidence_ids']))
    assert result['seed_version_ids'][0] in result['evidence_ids']
    for item in result['items']:
        row=item['version'] if item['kind']=='version' else item['relation']
        assert row['verified'] and row['covered_from']<='2017-01-07'<row['covered_until']
        if item['kind']=='relation': assert set(item['supporting_version_ids'])<=set(result['evidence_ids'])
    assert 'POISON_UNREVIEWED_WORDING' not in json.dumps(result)
    assert 'SYNTHETIC UNREVIEWED OPERATION' not in json.dumps(result)
    assert all(not i['citation_eligible'] for i in result['structural_context']+result['amendment_context'])
    if budget==1: assert result['truncated'] and not any(i['kind']=='relation' for i in result['items'])


def test_reverse_navigation_preserves_legal_direction_and_expiry(setup):
    snapshot,_,_=setup
    result=expand(snapshot,[E+'/version/2017-01-07'],'2017-01-07',config=RetrievalConfig(entry_k=1))
    ref=next(i for i in result['items'] if i['kind']=='relation' and i['relation']['kind']=='REFERS_TO')
    assert ref['relation']['from_node']==P and ref['relation']['to_node']==E
    assert any('reverse' in r.get('navigation_direction','') for r in ref['reasons'])
    expired=expand(snapshot,[P+'/version/2019-01-07'],'2019-01-07',config=RetrievalConfig(entry_k=1))
    assert [i['kind'] for i in expired['items']]==['version']
    assert expired['items'][0]['version']['state']=='absent'


def test_node_and_hop_limits_determinism_and_copies(setup):
    snapshot,_,_=setup
    seed=[P+'/version/2017-01-07']
    config=RetrievalConfig(entry_k=1,max_hops=0)
    assert expand(snapshot,seed,'2017-01-07',config=config)['evidence_ids']==seed
    limited=expand(snapshot,seed,'2017-01-07',config=RetrievalConfig(entry_k=1,node_limit=1))
    assert limited['node_limit_reached'] and limited['visited_nodes']==1
    first=expand(snapshot,seed,'2017-01-07'); second=expand(snapshot,seed,'2017-01-07')
    assert first==second
    first['items'][0]['version']['text']='caller mutation'
    assert expand(snapshot,seed,'2017-01-07')==second


@pytest.mark.parametrize('kwargs',[{'entry_k':True},{'max_hops':-1},{'evidence_budget':0},{'node_limit':0},{'entry_k':4,'evidence_budget':3}])
def test_invalid_config(kwargs):
    with pytest.raises(ValueError): RetrievalConfig(**kwargs)


def test_bad_seed_or_date_rejected(setup):
    snapshot,_,_=setup
    for seeds in [['article/175/context'],[P+'/version/2015-01-07'],['missing'],[P+'/version/2017-01-07']*2]:
        with pytest.raises(ValueError): expand(snapshot,seeds,'2017-01-07')


def test_vector_entries_exclude_relation_docs_and_errors_visible(setup):
    snapshot,index,embedder=setup
    retriever=GraphRetriever(snapshot,index,embedder,today='2026-10-13')
    result=retriever.retrieve('SYNTHETIC query',as_of='2017-01-07')
    assert result['status']=='ok' and embedder.calls==1
    assert all(seed['version_id'] in snapshot.versions for seed in result['seeds'])
    assert all(seed['version_id'] not in snapshot.relations for seed in result['seeds'])
    assert any(i['kind']=='relation' for i in result['items'])
    class Broken(Embeddings):
        def query(self,text): raise RuntimeError('PRIVATE SECRET BODY')
    failed=GraphRetriever(snapshot,index,Broken()).retrieve('test','2017-01-07')
    assert failed['status']=='error' and 'PRIVATE SECRET' not in json.dumps(failed)
    wrong=Embeddings();wrong.config={**wrong.config,'model':'wrong'}
    with pytest.raises(ValueError,match='differs'): GraphRetriever(snapshot,index,wrong)


def test_unknown_or_unsupported_date_skips_provider(setup):
    snapshot,index,embedder=setup
    retriever=GraphRetriever(snapshot,index,embedder,today='2017-01-07')
    assert retriever.retrieve('test','2026-10-13')['status']=='unknown'
    assert retriever.retrieve('before the 99th Amendment')['status']=='needs_clarification'
    assert embedder.calls==0


def test_cache_actual_vector_integrity_and_provider_task(tmp_path):
    embedder=Embeddings(); cache=CachedEmbeddings(embedder,tmp_path,2)
    assert cache.query('same')==cache.query('same')==[1.,0.]
    assert embedder.calls==1 and [e['cache_hit'] for e in cache.events]==[False,True]
    path=next(tmp_path.glob('*.json'));record=json.loads(path.read_text()); record['vector'][0]=.3;path.write_text(json.dumps(record))
    with pytest.raises(ValueError,match='changed'):cache.query('same')
    different=Embeddings(); different.config={**different.config,'model':'different'}
    CachedEmbeddings(different,tmp_path,2).query('same'); assert different.calls==1


@pytest.mark.local_sources
def test_frozen_date_closure_and_index_real_graph():
    from src.baseline.index import validate_index
    snapshot=GraphSnapshot.accepted();pack=json.loads((ROOT/'eval/retrieval/cases.json').read_text())
    for case in pack['date_cases']:
        result=resolve_date(case['question'],snapshot.instruments,as_of=case['as_of'],today=case['today'])
        assert {k:result[k] for k in case['expected']}==case['expected']
    for case in pack['closure_cases']:
        result=expand(snapshot,case['seed_version_ids'],case['as_of'])
        assert sorted(result['evidence_ids'])==case['expected_evidence_ids']
    metadata=json.loads((ROOT/'docs/flat-index-manifest.json').read_text());index=json.loads((ROOT/metadata['cache_directory']/'index.json').read_text());validate_index(index)
    class ConfigOnly:
        config=index['manifest']['embedding_config']
    retriever=GraphRetriever(snapshot,ReferenceIndex(index),ConfigOnly())
    seed=next(i for i,c in enumerate(index['chunks']) if c['evidence_units']==pack['closure_cases'][1]['seed_version_ids'])
    result=retriever.retrieve_vector('test',index['vectors'][seed],as_of='2015-01-07')
    assert result['status']=='ok' and result['seeds'][0]['version_id']==pack['closure_cases'][1]['seed_version_ids'][0]


def test_retrieval_metrics_denominators_failures_and_closure(setup):
    from eval.retrieval.metrics import score,aggregate
    from eval.harness.core import evidence_registry
    snapshot,_,_=setup
    registry=evidence_registry({'versions':list(snapshot.versions.values()),'relations':list(snapshot.relations.values())})
    vid=P+'/version/2017-01-07'
    case={'id':'synthetic','as_of':'2017-01-07','primary_type':'multi-hop','required_evidence':[vid],'gold_relations':[]}
    correct=score(case,{'status':'ok','evidence_ids':[vid]},registry,graph=True)
    failed=score(case,{'status':'error','evidence_ids':[]},registry,graph=True)
    result=aggregate([correct,failed])
    assert result['gold_unit_recall']['value']==.5 and result['all_required_recall']['value']==.5 and result['failures']==1
    absent={**case,'required_evidence':[],'requires_abstention':True}
    neutral=aggregate([score(absent,{'status':'unknown','evidence_ids':[]},registry)])
    assert neutral['gold_unit_recall']['value'] is None and neutral['required_unknown']['value']==1
    relation=next(r['id'] for r in snapshot.relations.values() if r['kind']=='REFERS_TO' and r['covered_from']=='2017-01-07')
    assert score(case,{'status':'ok','evidence_ids':[relation]},registry,graph=True)['closed_relations'] is False


@pytest.mark.local_sources
def test_cli_unknown_date_no_credentials_needed():
    import os,subprocess,sys
    env={k:v for k,v in os.environ.items() if not k.startswith(('GOOGLE_','GEMINI_'))}
    response=subprocess.run([sys.executable,'-m','src.retrieval','What applies currently?'],capture_output=True,text=True,env=env)
    assert response.returncode==0
    result=json.loads(response.stdout)
    assert result['status']=='unknown' and result['evidence_ids']==[]
