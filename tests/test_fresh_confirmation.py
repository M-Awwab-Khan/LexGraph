"""Fresh family/provenance/anchor integrity and independent review guards."""
import json
from pathlib import Path
import pytest
from eval.retrieval_v2.approval import check_fresh,approved_fresh
from eval.retrieval_v2.confirmation import inputs
from src.retrieval_v2 import mentions
from src.ingest.review import digest,normalized_json

ROOT=Path(__file__).resolve().parents[1]


def test_prior_or_template_approval_cannot_authorize_fresh_runs():
    corpus={'units':[]};gold=[];index={'corpus_sha256':digest(normalized_json(corpus)),
       'gold_sha256':digest(normalized_json(gold)),'reference_resolution_mapping_ids':['new-map'],
       'reference_resolution_review_cases':[],'review_pack_sha256':{}}
    with pytest.raises(ValueError):check_fresh(corpus,gold,index,None)
    old={'corpus_sha256':'old','gold_sha256':'old','reviewer':'fixture','reviewed_at':'fixture','corpus_approved':True,'gold_approved':True}
    with pytest.raises(ValueError):check_fresh(corpus,gold,index,old)
    partial={**index,'review_id':'synthetic','reviewer':'fixture','reviewed_at':'fixture','corpus_approved':True,'gold_approved':False}
    with pytest.raises(ValueError):check_fresh(corpus,gold,index,partial)
    bad_mapping={**partial,'gold_approved':True,'reference_resolution_mapping_ids':[]}
    with pytest.raises(ValueError,match='resolution'):check_fresh(corpus,gold,index,bad_mapping)


@pytest.mark.local_sources
def test_real_fresh_pack_integrity_and_unnamed_targets():
    folder=ROOT/'data/processed/evaluation/directed-fresh'
    corpus=json.loads((folder/'corpus-candidates.json').read_text());gold=json.loads((folder/'gold-candidates.json').read_text())
    index=json.loads((ROOT/'eval/retrieval_v2/fresh-review-index.json').read_text())
    prior=json.loads((ROOT/'data/processed/evaluation/expanded/corpus-candidates.json').read_text())
    old_families={u['article_family'] for u in prior['units']}|{'article/6','article/8','article/90','article/175'}
    fresh_families={u['article_family'] for u in corpus['units']}
    assert not old_families&fresh_families and len(fresh_families)>=40 and len(corpus['units'])>=60
    assert len(gold)>=100 and all(q['split']=='test' for q in gold)
    assert digest(normalized_json(corpus))==index['corpus_sha256'] and digest(normalized_json(gold))==index['gold_sha256']
    units={u['id']:u for u in corpus['units']};links={r['id']:r for r in corpus['relations']}
    assert all(not u['verified'] and not u['eval_eligible'] and u['covered_from'] is None and u['covered_until'] is None for u in units.values())
    assert all(u['text_sha256']==digest(u['text']) and len(u['text'])<=1100 and u['sources'] and u['source_fragments'] for u in units.values())
    assert all(not r['verified'] and r['source_unit_id'] in units for r in links.values())
    assert len({q['question'] for q in gold})==len(gold) and len({q['evidence_signature'] for q in gold})==len(gold)
    for q in gold:
        assert set(q['required_evidence'])<=set(units) and set(q['gold_relations'])<=set(links)
        assert set(q['article_families'])<=fresh_families and q['review_status']=='pending-owner-fresh-gold-approval'
        for c in q['gold_claims']:
            if '/claim/' in c['id']:assert c['text']==units[c['evidence'][0]]['text']
        if q['primary_type'].startswith('unnamed-'):
            assert not mentions(q['question'])
            import re
            phrases=re.findall(r'"([^"\n]+)"',q['question'])
            assert phrases
            found=set()
            for phrase in phrases:
                matches=[u['id'] for u in prior['units']+list(units.values()) if phrase.casefold() in u['text'].casefold()]
                assert len(matches)==1;found.update(matches)
            assert found==set(q['required_evidence'])
        if q['requires_abstention']:assert not q['gold_claims'] and not q['required_evidence'] and q['as_of']=='2025-11-20'
    for name,sha in index['review_pack_sha256'].items():assert digest((folder/name).read_text())==sha
    if not (ROOT/'docs/reviews/directed-fresh-owner.json').exists():
        with pytest.raises(ValueError,match='New owner approval'):approved_fresh()


@pytest.mark.local_sources
def test_joint_projection_preserves_both_actual_approval_origins():
    if not (ROOT/'docs/reviews/directed-fresh-owner.json').exists():pytest.skip('Fresh owner review pending')
    fresh,gold,index,ledger,bundle,snapshot,corpus=inputs()
    assert len(bundle['versions'])==220 and len(bundle['relations'])==39 and len(corpus['chunks'])==259
    prior_ids={u['id'] for u in json.loads((ROOT/'data/processed/evaluation/expanded/corpus-candidates.json').read_text())['units']}
    assert set(v['source_review_id'] for v in bundle['versions'])=={'owner-2026-10-14-expanded-v1',ledger['review_id']}
    assert all(v['source_review_id']=='owner-2026-10-14-expanded-v1' for v in bundle['versions'] if v['id'] in prior_ids)
    assert all(v['verified'] and v['covered_from']=='2025-11-21' and v['covered_until']=='2025-11-22' and v['supersedes'] is None for v in bundle['versions'])
    assert all(not u['verified'] for u in fresh['units'])
