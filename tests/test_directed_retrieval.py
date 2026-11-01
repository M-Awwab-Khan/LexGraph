"""Synthetic safety and coverage tests for the directed retrieval follow-up."""
import json
import pytest
from src.graph import GraphSnapshot
from src.retrieval_v2 import Config, retrieve, mentions
from src.ingest.review import digest
from tests.test_graph_queries import fixture_data, P, E, S
from src.retrieval_v2 import DirectedRetriever
from src.baseline.corpus import build_corpus
from src.baseline.index import make_index
from src.retrieval.index import ReferenceIndex
from tests.test_retrieval import Embeddings


def setup():
    data = fixture_data()
    for number in ('10','90'):
        node = 'article/' + number; identity = node + '/version/2017-01-07'
        data['nodes'].append({'id':node,'kind':'Article','label':'Synthetic '+number,'parent':None,'sources':[S]})
        text = 'SYNTHETIC DISCONNECTED ' + number
        data['versions'].append({'id':identity,'node_id':node,'text':text,'text_sha256':digest(text),'state':'present','representation':'synthetic','tier':'A','verified':True,'eval_eligible':True,'review_id':'synthetic-review','covered_from':'2017-01-07','covered_until':'2019-01-07','supersedes':None,'sources':[S]})
        data['change_events'].append({'id':'change/'+identity,'version_id':identity,'on':'2017-01-07','kind':'coverage-baseline','instrument':None,'review_id':'synthetic-review','sources':[S]})
    snapshot = GraphSnapshot(data)
    ranked = [{'evidence_units':[i]} for i in [P+'/version/2017-01-07',E+'/version/2017-01-07','EXEMPTS/2017-01-07','REFERS_TO/2017-01-07','article/90/version/2017-01-07','article/10/version/2017-01-07']]
    return snapshot, ranked


@pytest.mark.parametrize('text,expected',[
    ('Article 10(1) and Article 90', ['article/10/clause/1','article/90']),
    ('Article 10A clause a', ['article/10A/clause/a']),
    ('Article 175 clause 3 proviso', [P]),
    ('article/175/clause/3/proviso and Article 175(3) proviso', [P]),
    ('Article 10 is distinct from Article 100', ['article/10','article/100']),
    ('A general question without named provisions',[]),
])
def test_explicit_parser(text,expected): assert mentions(text) == expected


def test_disconnected_targets_override_bad_vector_entry_and_share_flat_control():
    snapshot,ranked=setup();question='Quote Article 10 and Article 90 together.'
    for graph in (True,False):
        out=retrieve(snapshot,ranked,question,'2017-01-07',config=Config(evidence_budget=2),graph=graph)
        assert out['evidence_ids']==['article/10/version/2017-01-07','article/90/version/2017-01-07']
        assert out['explicit_coverage_complete']
    assert retrieve(snapshot,ranked,question,'2017-01-07',config=Config(evidence_budget=2)) == retrieve(snapshot,ranked,question,'2017-01-07',config=Config(evidence_budget=2))


@pytest.mark.parametrize('budget',[1,2,3,4,8,16])
def test_graph_relations_are_atomic_reviewed_and_qualified(budget):
    snapshot,ranked=setup();out=retrieve(snapshot,ranked,'Follow the exemptions and references for Article 8.','2017-01-07',config=Config(evidence_budget=budget))
    assert len(out['evidence_ids'])<=budget and len(set(out['evidence_ids']))==len(out['evidence_ids'])
    assert 'POISON_UNREVIEWED_WORDING' not in json.dumps(out)
    for item in out['items']:
        row=item.get('version') or item['relation']
        assert row['verified'] and row['covered_from']<='2017-01-07'<row['covered_until']
        if item['kind']=='relation':assert set(item['supporting_version_ids'])<=set(out['evidence_ids'])
    if budget>=2:
        r=next(i['relation'] for i in out['items'] if i['id']=='EXEMPTS/2017-01-07')
        assert r['from_node']==E and r['to_node']=='article/8' and r['scope']['qualification']=='SYNTHETIC CONDITIONAL SCOPE'


def test_unknown_explicit_wording_never_substitutes_unrelated_evidence():
    snapshot,ranked=setup()
    for q in ('Quote Article 8','Quote Article 999','Follow references in Article 999'):
        out=retrieve(snapshot,ranked,q,'2017-01-07')
        assert out['status']=='unknown' and not out['evidence_ids'] and out['coverage_gaps']
    mixed=retrieve(snapshot,ranked,'Quote Article 10 and Article 999','2017-01-07')
    assert 'article/10/version/2017-01-07' in mixed['evidence_ids'] and not mixed['explicit_coverage_complete']


def test_partial_article_and_absent_version_remain_scoped():
    snapshot,ranked=setup();out=retrieve(snapshot,ranked,'Quote Article 175','2017-01-07')
    assert P+'/version/2017-01-07' in out['evidence_ids']
    assert not out['explicit_coverage_complete'] and 'whole Article not certified' in out['coverage_gaps'][0]['reason']
    absent=retrieve(snapshot,[],'Quote Article 175(3) proviso','2019-01-07')
    assert absent['items'][0]['version']['state']=='absent' and absent['items'][0]['version']['text']==''


def test_expiry_malformed_ranking_and_limits():
    snapshot,ranked=setup()
    with pytest.raises(ValueError,match='wrong-date'):retrieve(snapshot,ranked,'General question','2019-01-07')
    with pytest.raises(ValueError):retrieve(snapshot,[{'evidence_units':['unknown']}],'General question','2017-01-07')
    with pytest.raises(ValueError):retrieve(snapshot,ranked,'x'*10001,'2017-01-07')
    with pytest.raises(ValueError):mentions(' '.join('Article '+str(n) for n in range(1,18)))
    with pytest.raises(ValueError):Config(evidence_budget=True)
    with pytest.raises(ValueError):Config(reference_first='yes')


def test_service_blocks_unknown_and_outside_date_without_provider():
    snapshot,_=setup();embedder=Embeddings()
    bundle={'bundle_sha256':snapshot.bundle_sha256,'nodes':list(snapshot.nodes.values()),'versions':list(snapshot.versions.values()),'relations':list(snapshot.relations.values())}
    store=ReferenceIndex(make_index(build_corpus(bundle),embedder))
    service=DirectedRetriever(snapshot,store,embedder)
    assert service.retrieve('Quote Article 999','2017-01-07')['status']=='unknown'
    assert service.retrieve('General question','2026-10-14')['status']=='unknown'
    assert service.retrieve('before the 99th Amendment')['status']=='needs_clarification'
    assert embedder.calls==0
    out=service.retrieve('Quote Article 10 and Article 90','2017-01-07')
    assert out['status']=='ok' and embedder.calls==1
    assert out['requested_version_ids']==['article/10/version/2017-01-07','article/90/version/2017-01-07']
