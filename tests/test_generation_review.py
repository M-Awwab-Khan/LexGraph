"""Metadata-only preparation preserves scores and exposes unknown failed usage."""
import json
import sys
from pathlib import Path
from src.ingest.review import digest,normalized_json


def test_heldout_review_keeps_records_and_marks_disagreement_and_unknown_usage(tmp_path,monkeypatch):
    from scripts import prepare_generation_review as module
    root=tmp_path;batch=root/'results/runs/synthetic-test';folder=batch/'historical/graph_v1'
    (folder/'attempts').mkdir(parents=True)
    (batch/'batch.json').write_text(json.dumps({'split':'test'}))
    (batch/'execution-summary.json').write_text(json.dumps({'systems':{'historical/graph_v1':{}}}))
    report={'kind':'SYNTHETIC metadata test'};report['logical_sha256']=digest(normalized_json(report))
    report_path=folder/'report.json';report_path.write_text(json.dumps(report));report_bytes=report_path.read_bytes()
    record={'id':'synthetic/001','output':{'status':'error','verification_status':'support-error','raw_generation':None,
              'generation_model_calls':1,'support_model_calls':1,'support_audit':{'error':None,'raw_support':None,
              'checks':[{'claim_index':0,'integrity_passed':True,'supported':False}]}},
            'judgment':{'error':None},'candidate_judgment':{'error':None,'decision':{'claim_support':[{'claim_index':0,'supported':True}]}}}
    record['sha256']=digest(normalized_json(record));attempt=folder/'attempts/fixture.json';attempt.write_text(json.dumps(record));attempt_bytes=attempt.read_bytes()
    pack=batch/'owner-review.md';pack.write_text('# Spec 006 development calibration review\nThese are development cases, not held-out results.\n')
    (batch/'review-template.json').write_text(json.dumps({'status':'pending owner review'}))
    monkeypatch.setattr(module,'ROOT',root);monkeypatch.setattr(sys,'argv',['prepare','--batch',str(batch)])
    module.main()
    result=json.loads((root/'results/generation-heldout-review-audit.json').read_text())
    assert report_path.read_bytes()==report_bytes and attempt.read_bytes()==attempt_bytes
    assert 'held-out judgment review' in pack.read_text() and len(result['disagreements'])==1
    assert result['usage_audit']['unknown_failed_generation_usage']==1
    assert result['usage_audit']['unknown_failed_support_usage']==1
    assert 'actual charged totals unknown' in result['usage_audit']['kind']
    gate=json.loads((batch/'review-template.json').read_text())
    assert gate['status']=='pending owner review' and gate['review_pack_sha256']==digest(pack.read_text())
