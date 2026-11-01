#!/usr/bin/env python3
"""Concrete source/gold review packs, frozen split metadata; zero model calls."""
from collections import Counter
from datetime import datetime,timezone
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from eval.expanded.prepare import prepare,DAY,UNTIL,VERSION
from src.ingest.review import digest,normalized_json


def main():
    corpus,gold,families=prepare(ROOT);out=ROOT/'data/processed/evaluation/expanded'
    corpus_hash=digest(normalized_json(corpus));gold_hash=digest(normalized_json(gold))
    by_id={u['id']:u for u in corpus['units']};short={u['id']:f'unit/{i:03d}' for i,u in enumerate(corpus['units'],1)}
    lines=['# Expanded corpus review — pending owner approval','',
           'Review proposed wording, governing introductions, reference resolutions and the edition-point date. Every candidate remains unverified. This does not extend historical legal-force certification.',
           '',f'Corpus SHA-256: `{corpus_hash}`',f'Proposed coverage: [{DAY}, {UNTIL}); primary PDF page 5 preface.',
           'Source: '+corpus['primary_source']['requested_url'], 'Pinned SHA-256: '+corpus['primary_source']['sha256'],
           '', 'Extraction excludes the measured margin/footnote/superscript fonts; retains printed brackets and line-wrap hyphens. Source line boxes are in corpus-candidates.json. Please correct extraction mistakes rather than approve them as legal text.', '',
           'Excluded articles: '+json.dumps(corpus['exclusions']), '']
    for unit in corpus['units']:
        lines += ['## '+short[unit['id']]+' — '+unit['node_id'],
                  'Stable proposed version ID: `'+unit['id']+'`',
                  'Text hash: `'+unit['text_sha256']+'`; governing introduction included: '+str(unit['governing_intro_included']),
                  'Source: '+unit['sources'][0]['locator'],'',unit['text'],'']
    lines += ['# Proposed reference mappings','', 'These are sourced literal-reference candidates; target presence is not certification of its whole wording. Same-article clause resolutions require explicit confirmation.','']
    for i,link in enumerate(corpus['relations'],1):
        lines += [f'## reference/{i:03d}', 'ID: `'+link['id']+'`', 'From: '+link['from_node']+'; to: '+link['to_node'],
                  'Literal: '+link['literal_reference'], 'Resolution: '+link.get('reference_resolution','explicit article number'),
                  'Additional resolution review required: '+str(link.get('requires_reference_resolution_review',False)),
                  'Source unit: '+short[link['source_unit_id']], '']
    (out/'corpus-owner-review.md').write_text('\n'.join(lines)+'\n')
    lines=['# Expanded gold review — pending owner approval','',
           'Review questions, quoted gold, point dates, evidence requirements and reference targets. Corpus approval alone does not approve these new gold answers. No expanded system has been run.',
           '',f'Gold SHA-256: `{gold_hash}`','Counts: '+json.dumps(dict(Counter(q['split'] for q in gold))),
           'All legal text below is copied from the separately proposed corpus. Unsupported-date variants share one policy family; they are not ten independent legal facts.', '']
    for q in gold:
        lines += ['## '+q['id']+' — '+q['split']+' / '+q['primary_type'],
                  'As of: '+q['as_of']+'; families: '+', '.join(q['article_families']),
                  'Question: '+q['question'],'', 'Proposed gold:',q['gold_answer'],'',
                  'Evidence units: '+', '.join(short[i]+' (`'+i+'`)' for i in q['required_evidence']),
                  'Reference IDs: '+', '.join(q['gold_relations']),
                  'Reference resolution sign-off required: '+str(q['legal_judgment']),
                  'Case SHA-256: `'+digest(normalized_json(q))+'`','']
    (out/'gold-owner-review.md').write_text('\n'.join(lines)+'\n')
    expected_families={'dev':set(),'test':set()}
    for q in gold:expected_families[q['split']].update(q['article_families'])
    if expected_families['dev'] & expected_families['test']:raise ValueError('Cross-split article leakage')
    index={'version':VERSION,'status':'prepared, pending separate owner corpus/gold review; no expanded scores',
           'recorded_at':datetime.now(timezone.utc).isoformat(),'legacy_graph_sha256':corpus['legacy_graph_sha256'],
           'corpus_sha256':corpus_hash,'gold_sha256':gold_hash,'family_split_sha256':digest(normalized_json(families)),
           'units':len(corpus['units']),'articles':len(families),'proposed_reference_relations':len(corpus['relations']),
           'proposed_point_coverage':{'from':DAY,'until':UNTIL,'primary_preface_locator':'PDF page 5'},
           'question_counts':dict(Counter(q['split'] for q in gold)),'question_types':dict(Counter(q['primary_type'] for q in gold)),
           'article_family_counts':{s:len(fs) for s,fs in expected_families.items()},'reference_resolution_review_cases':[q['id'] for q in gold if q['legal_judgment']],
           'corpus_review_pack':str((out/'corpus-owner-review.md').relative_to(ROOT)), 'gold_review_pack':str((out/'gold-owner-review.md').relative_to(ROOT)),
           'review_pack_sha256':{p.name:digest(p.read_text()) for p in (out/'corpus-owner-review.md',out/'gold-owner-review.md')},
           'budgets':[4,8,16],'primary_budget':16,'model_calls':0,'source_exclusions':corpus['exclusions'],
           'cases':[{'id':q['id'],'split':q['split'],'type':q['primary_type'],'article_families':q['article_families'],'evidence_signature':q['evidence_signature'],'case_sha256':digest(normalized_json(q))} for q in gold],
           'limitations':['Candidate source texts/date/links/gold not yet approved','Template-driven retrieval tasks; broader semantic legal QA requires separate reviewed questions','Questions share corpus/families; report cluster/macro scores rather than treating all rows as independent','No independent new historical reconstruction; new scope is one primary-edition point','Source extraction is PDF-specific, not a universal legal parser','Legacy held-out cases already inspected; new set is versioned separately','Larger-index support and embedding/benchmark runs wait for approval; no guaranteed graph win']}
    (ROOT/'eval/expanded/review-index.json').write_text(json.dumps(index,indent=2)+'\n')
    (out/'approval-template.json').write_text(json.dumps({'corpus_sha256':corpus_hash,'gold_sha256':gold_hash,'corpus_approved':False,'gold_approved':False,'reviewer':None,'reviewed_at':None,'reference_resolution_cases':index['reference_resolution_review_cases'],'status':'pending actual owner review'},indent=2)+'\n')
    print(json.dumps({k:index[k] for k in ('status','units','articles','proposed_reference_relations','question_counts','article_family_counts','corpus_review_pack','gold_review_pack','model_calls')}))


if __name__=='__main__':main()
