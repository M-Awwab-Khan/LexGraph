#!/usr/bin/env python3
"""Concrete fresh corpus/gold review packs; no retrieval or provider calls."""
from collections import Counter
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from eval.retrieval_v2.fresh import prepare
from src.ingest.review import digest,normalized_json


def main():
    corpus,gold=prepare(ROOT);folder=ROOT/'data/processed/evaluation/directed-fresh'
    ch=digest(normalized_json(corpus));gh=digest(normalized_json(gold))
    by_id={u['id']:u for u in corpus['units']};short={u['id']:f'fresh-unit/{j:03d}' for j,u in enumerate(corpus['units'],1)}
    lines=['# Fresh corpus review — pending new owner approval','',
           'Review each proposed excerpt, governing introduction, date point and reference mapping against the pinned primary PDF. No candidate has been promoted, embedded or scored.',
           '',f'Corpus SHA-256: `{ch}`','Proposed coverage: [2025-11-21, 2025-11-22); PDF page 5 preface. No legal commencement, earlier history or operational-force certification.',
           'Primary source: '+corpus['primary_source']['requested_url'],'Pinned source SHA-256: `'+corpus['primary_source']['sha256']+'`',
           'Extraction: '+corpus['normalization'],'Excluded ambiguous/inactive sources: '+json.dumps(corpus['exclusions']),
           'The retrieval implementation/configuration was frozen before this new-family gold was authored. Prior corpus remains separately approved and unchanged.','']
    for u in corpus['units']:
        lines+=['## '+short[u['id']]+' — '+u['node_id'],'ID: `'+u['id']+'`','Text SHA-256: `'+u['text_sha256']+'`',
                'Source: '+u['sources'][0]['locator'],'Governing introduction included: '+str(u['governing_intro_included']),'',u['text'],'']
    lines+=['# Proposed reference mappings','', 'Local clause resolutions need explicit confirmation; literal target presence does not certify its entire wording.','']
    for j,r in enumerate(corpus['relations'],1):
        lines += [f'## fresh-reference/{j:03d}','ID: `'+r['id']+'`','Source unit: '+short[r['source_unit_id']],
                  'From: '+r['from_node']+'; to: '+r['to_node'],'Literal: '+r['literal_reference'],
                  'Resolution: '+r.get('reference_resolution','explicit article number'),
                  'Additional resolution sign-off required: '+str(r.get('requires_reference_resolution_review',False)),'']
    (folder/'corpus-owner-review.md').write_text('\n'.join(lines)+'\n')
    lines=['# Fresh gold review — pending new owner approval','',
           'Review all questions, gold quotes, dates, supporting units and reference resolutions. Corpus approval alone does not approve new gold. No fresh system outputs exist.',
           f'Gold SHA-256: `{gh}`','', 'These are exact-quote/phrase retrieval tasks, not measured answer accuracy. Unnamed phrase cues are copied from the source and checked unique against the prior and proposed corpus. Question types can share provisions; report family macro scores and dependency, not independent-sample significance.','']
    for q in gold:
        lines+=['## '+q['id']+' — '+q['primary_type'],'As of: '+q['as_of'],'Question: '+q['question'],'',
                'Proposed gold:',q['gold_answer'],'', 'Evidence units: '+', '.join(short[i]+' (`'+i+'`)' for i in q['required_evidence']),
                'Reference IDs: '+', '.join(q['gold_relations']), 'Reference-resolution review required: '+str(q['legal_judgment']),
                'Case SHA-256: `'+digest(normalized_json(q))+'`','']
    (folder/'gold-owner-review.md').write_text('\n'.join(lines)+'\n')
    index={'status':'fresh candidates prepared; separate corpus/gold approval pending; zero fresh scores/model calls',
           'corpus_sha256':ch,'gold_sha256':gh,'implementation_freeze_sha256':corpus['implementation_freeze_sha256'],
           'text_units':len(corpus['units']),'article_families':len({u['article_family'] for u in corpus['units']}),
           'reference_mappings':len(corpus['relations']),'flagged_reference_mappings':sum(bool(r.get('requires_reference_resolution_review')) for r in corpus['relations']),
           'reference_resolution_mapping_ids':[r['id'] for r in corpus['relations'] if r.get('requires_reference_resolution_review')],
           'question_count':len(gold),'question_types':dict(Counter(q['primary_type'] for q in gold)),
           'reference_resolution_review_cases':[q['id'] for q in gold if q['legal_judgment']],
           'corpus_review_pack':str((folder/'corpus-owner-review.md').relative_to(ROOT)),
           'gold_review_pack':str((folder/'gold-owner-review.md').relative_to(ROOT)),
           'review_pack_sha256':{p.name:digest(p.read_text()) for p in (folder/'corpus-owner-review.md',folder/'gold-owner-review.md')},
           'all_cases_split':'test','budgets':[4,8,16],'primary_budget':16,
           'controls':['plain-flat','routed-flat with identical target parsing','frozen v1 graph','directed v2'],
           'source_exclusions':corpus['exclusions'],'phrase_anchor_exclusions':corpus['unnamed_phrase_exclusions'],
           'cases':[{'id':q['id'],'type':q['primary_type'],'article_families':q['article_families'],'evidence_signature':q['evidence_signature'],'case_sha256':digest(normalized_json(q))} for q in gold],
           'limitations':['Fresh source facts and article families; same pre-reviewed edition point','Unnamed exact phrase cues, not broad semantic legal QA','Shared source units and family dependencies','Five unsupported variants share one coverage policy','New corpus/gold approval required before combined projection/index/benchmark; no fresh scores yet']}
    (ROOT/'eval/retrieval_v2/fresh-review-index.json').write_text(json.dumps(index,indent=2)+'\n')
    (folder/'approval-template.json').write_text(json.dumps({'review_id':None,'reviewer':None,'reviewed_at':None,'corpus_sha256':ch,'gold_sha256':gh,'corpus_approved':False,'gold_approved':False,'reference_resolution_cases':index['reference_resolution_review_cases'],'reference_resolution_mapping_ids':index['reference_resolution_mapping_ids'],'review_pack_sha256':index['review_pack_sha256']},indent=2)+'\n')
    print(json.dumps({k:index[k] for k in ('status','text_units','article_families','reference_mappings','flagged_reference_mappings','question_count','question_types','reference_resolution_review_cases')}))


if __name__=='__main__':main()
