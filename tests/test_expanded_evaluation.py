"""Source/split/review integrity for the new, still-unapproved evaluation pack."""
from pathlib import Path
import json
import pytest
from eval.expanded.prepare import primary_blocks,questions,require_approval,DAY,UNTIL
from src.ingest.review import digest,normalized_json

ROOT=Path(__file__).resolve().parents[1]


def xml_line(text,height=30.3,x=128,y=120):
    return '<line xMin="'+str(x)+'" yMin="'+str(y)+'"><word xMin="'+str(x)+'" yMin="'+str(y)+'" yMax="'+str(y+height)+'">'+text+'</word></line>'


def test_primary_parser_body_not_margin_notes_or_superscripts():
    body=xml_line('9. SYNTHETIC_BODY',x=91)+xml_line('MARGIN_TITLE',23.5,x=490)+xml_line('FOOTNOTE',22.1,y=600)+xml_line('1',15.2)+xml_line('CONTINUATION',x=91,y=150)
    xml='<html xmlns="http://www.w3.org/1999/xhtml"><page width="612" height="792">'+body+'</page></html>'
    result=primary_blocks(xml)
    text=' '.join(r['text'] for r in result['9'])
    assert text=='SYNTHETIC_BODY CONTINUATION'
    assert result['9'][0]['page']==29
    with pytest.raises(ValueError,match='layout'):primary_blocks(xml.replace('width="612"','width="500"'))
    duplicate=xml.replace('</page>',xml_line('9. DUPLICATE',y=170)+'</page>')
    with pytest.raises(ValueError,match='Duplicate'):primary_blocks(duplicate)


def test_pending_review_does_not_authorize_a_run():
    corpus={'units':[{'verified':False}]};gold=[{'review_status':'pending'}]
    with pytest.raises(ValueError,match='approval'):require_approval(corpus,gold,None)
    partial={'corpus_sha256':digest(normalized_json(corpus)),'gold_sha256':digest(normalized_json(gold)), 'corpus_approved':True,'gold_approved':False,'reviewer':'synthetic','reviewed_at':'fixture'}
    with pytest.raises(ValueError,match='owner review'):require_approval(corpus,gold,partial)
    changed={**partial,'gold_approved':True,'gold_sha256':'changed'}
    with pytest.raises(ValueError,match='approval'):require_approval(corpus,gold,changed)


def test_unsupported_questions_have_no_fabricated_law():
    rows,_=questions([],[],)
    assert len(rows)==10 and all(q['requires_abstention'] for q in rows)
    assert all(not q['gold_claims'] and not q['required_evidence'] and q['as_of']=='2025-11-20' for q in rows)
    assert all(q['group']=='expanded/unsupported' for q in rows)


@pytest.mark.local_sources
def test_real_candidate_manifest_and_family_integrity():
    index=json.loads((ROOT/'eval/expanded/review-index.json').read_text())
    folder=ROOT/'data/processed/evaluation/expanded'
    corpus=json.loads((folder/'corpus-candidates.json').read_text());gold=json.loads((folder/'gold-candidates.json').read_text())
    families=json.loads((folder/'family-split.json').read_text())
    assert digest(normalized_json(corpus))==index['corpus_sha256']
    assert digest(normalized_json(gold))==index['gold_sha256']
    assert digest(normalized_json(families))==index['family_split_sha256']
    assert len(corpus['units'])>=60 and len(families)>=25 and index['question_counts']['test']>=120
    assert all(not u['verified'] and not u['eval_eligible'] and u['covered_from'] is None and u['covered_until'] is None for u in corpus['units'])
    assert all(digest(u['text'])==u['text_sha256'] and u['source_fragments'] and u['sources'] and len(u['text'])<=1100 for u in corpus['units'])
    by_id={u['id']:u for u in corpus['units']};links={r['id']:r for r in corpus['relations']}
    assert all(not r['verified'] for r in links.values())
    assert len({q['question'] for q in gold})==len(gold)
    assert len({q['evidence_signature'] for q in gold})==len(gold)
    seen={'dev':set(),'test':set()}
    for q in gold:
        seen[q['split']].update(q['article_families'])
        assert set(q['required_evidence'])<=set(by_id) and set(q['gold_relations'])<=set(links)
        assert q['review_status']=='pending-owner-gold-approval'
        if not q['requires_abstention']:
            assert q['as_of']==DAY and q['required_evidence']
            assert all(c['text']==by_id[c['evidence'][0]]['text'] for c in q['gold_claims'] if '/claim/' in c['id'])
        else:assert not q['required_evidence'] and not q['gold_claims']
    assert not seen['dev'] & seen['test']
    for path in (folder/'corpus-owner-review.md',folder/'gold-owner-review.md'):
        assert digest(path.read_text())==index['review_pack_sha256'][path.name]
    with pytest.raises(ValueError):require_approval(corpus,gold,None)
