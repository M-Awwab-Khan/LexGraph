#!/usr/bin/env python3
"""Prepare local dataset and concrete gold review pack; no gold self-approval."""
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from eval.harness.data import import_dataset,grouped_split
from eval.questions.build_originals import candidates
from src.ingest.review import normalized_json,digest
from eval.harness.core import evidence_registry,validate_gold

def main():
    b=json.loads((ROOT/'data/processed/ingest/bundle.json').read_text())
    metadata=json.loads((ROOT/'docs/ingestion-acceptance.json').read_text())
    if b['bundle_sha256']!=metadata['bundle_sha256']:raise ValueError('Graph acceptance mismatch')
    benchmark,manifest=import_dataset(ROOT);original=candidates(b);split=grouped_split(benchmark+original)
    out=ROOT/'data/processed/evaluation';out.mkdir(parents=True,exist_ok=True)
    for name,value in [('benchmark.json',benchmark),('originals.json',original),('split.json',split)]:
        (out/name).write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n')
    (ROOT/'docs/legal-uqa-manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
    index={'graph_bundle_sha256':b['bundle_sha256'],'count':len(original),'approved':0,'strata':{t:sum(q['primary_type']==t for q in original) for t in ('temporal','multi-hop','schedule-exemption')},'originals_sha256':digest(normalized_json(original)),'split_sha256':digest(normalized_json(split)),'cases':[{'id':q['id'],'question':q['question'],'as_of':q['as_of'],'group':q['group'],'stratum':q['primary_type'],'case_sha256':digest(normalized_json(q)),'split':split['assignments'][q['id']],'review_status':q['review_status']} for q in original]}
    review_file=ROOT/'docs/reviews/gold-owner-2026-10-11.json'
    if review_file.exists():
        review=json.loads(review_file.read_text())
        if review['approved_pack_sha256']!=index['originals_sha256'] or review['graph_bundle_sha256']!=b['bundle_sha256']:
            raise ValueError('Owner-approved pack or graph changed')
        evidence=evidence_registry(b)
        for q in original:validate_gold(q,evidence,review['approvals'])
        index['approved']=len(original)
        index['approval_ledger']=str(review_file.relative_to(ROOT))
        index['approval_sha256']=digest(normalized_json(review))
        for row in index['cases']:row['effective_review_status']='owner-approved'
    (ROOT/'eval/questions/review-index.json').write_text(json.dumps(index,indent=2,ensure_ascii=False)+'\n')
    registry={v['id']:v for v in b['versions']};lines=['# Spec 002 — 50 original gold candidates','',f'Graph bundle: `{b["bundle_sha256"]}`',f'Original set hash: `{index["originals_sha256"]}`','', 'All questions, answers, dates and claims await your gold review. Existing historical text approval does not approve these new questions.','']
    for q in original:
        lines += [f'## {q["id"]} — {q["primary_type"]}',f'As of: {q["as_of"]}; split: {split["assignments"][q["id"]]}',f'Question: {q["question"]}',f'Proposed gold: {q["gold_answer"]}',f'Case hash: `{digest(normalized_json(q))}`',f'Required abstention: {q["requires_abstention"]}', 'Evidence:']
        for identity in q['required_evidence']:
            v=registry[identity];lines += [f'- `{identity}`; state {v["state"]}; reviewed range [{v["covered_from"]}, {v["covered_until"]})',f'  {v["text"] or "Reviewed absent state; no operative insertion text."}']
            lines += [f'  {s["url"]} — {s["locator"]}; SHA-256 {s["snapshot_sha256"]}' for s in v['sources']]
        if q['gold_relations']:lines += ['Qualified exemption relations: '+', '.join(q['gold_relations'])]
        lines += ['']
    (out/'owner-review.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps({'benchmark_rows':len(benchmark),'benchmark_quarantined':manifest['quarantined'],'original_candidates':len(original),'owner_approved':index['approved'],'split_counts':split['counts'],'review_pack':str(out/'owner-review.md')}))
if __name__=='__main__':main()
