#!/usr/bin/env python3
"""Live synthetic support probe, separate from reviewed legal benchmark metrics."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from tests.test_graph_queries import fixture_data,P
from src.graph import GraphSnapshot
from src.retrieval.expand import expand
from src.verify import ClaimVerifier,project_evidence
from src.baseline.provider import chat_model,sanitized_failure
from src.generation.cache import CachedModel,immutable_json
from src.ingest.review import digest,normalized_json


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--batch',type=Path,required=True);args=parser.parse_args()
    try:
        batch=args.batch.resolve()
        if not batch.is_relative_to((ROOT/'results/runs').resolve()):raise ValueError('Probe must stay under local ignored runs')
        path=batch/'synthetic-support-probe.json'
        if path.exists():raise ValueError('Preserve existing synthetic probe')
        freeze=json.loads((ROOT/'docs/generation-implementation.json').read_text());base=chat_model()
        if base.config!=freeze['model']:raise ValueError('Frozen model configuration changed')
        snapshot=GraphSnapshot(fixture_data());day='2017-01-07';identity=P+'/version/'+day
        passages=project_evidence(expand(snapshot,[identity],day),snapshot)
        text=next(p['text'] for p in passages if p['id']==identity)
        claims=[{'text':'The supplied synthetic passage reads: '+text,'citations':[identity]},
                {'text':"The supplied synthetic passage contains the literal phrase 'SYNTHETIC UNSEEN PHRASE'.",'citations':[identity]}]
        model=CachedModel(base,batch/'model-cache')
        audit=ClaimVerifier(snapshot,model).verify(claims,passages,day)
        result={'kind':'Synthetic semantic support probe; NOT constitutional text, gold or benchmark scores',
                'selected_after_initial_dev_outputs':True,'claims':claims,'passages':passages,
                'expected_accepted_indices':[0],'audit':audit,
                'passed':audit['accepted_indices']==[0] and not audit['error'],
                'model_provider_attempts':model.provider_attempts}
        result['sha256']=digest(normalized_json(result));immutable_json(path,result)
        pack=batch/'owner-review.md'
        lines=['\n## Separate synthetic live support probe\n',
               'These are explicitly synthetic strings, not legal text or benchmark questions. This probe was added after initial dev outputs; it is not a blind score. Review whether the quotation was accepted and the unrelated literal phrase rejected.',
               '\nClaims: '+json.dumps(claims), '\nSupport decisions: '+json.dumps(audit['checks']),
               '\nFlags: '+json.dumps(audit['flags']), '\nExpected accepted indices: [0]. Measured: '+json.dumps(audit['accepted_indices']),
               '\nPassed: '+str(result['passed'])+'; probe hash: '+result['sha256']+'\n']
        for p in passages:lines.append('\nSupplied synthetic passage '+p['id']+': '+p['text'])
        pack.write_text(pack.read_text()+'\n'.join(lines)+'\n')
        template=batch/'review-template.json';gate=json.loads(template.read_text())
        gate.update(review_pack_sha256=digest(pack.read_text()),synthetic_support_probe_sha256=result['sha256'])
        template.write_text(json.dumps(gate,indent=2)+'\n')
        metadata={k:result[k] for k in ('kind','selected_after_initial_dev_outputs','expected_accepted_indices','passed','model_provider_attempts','sha256')}
        metadata.update(measured_accepted_indices=audit['accepted_indices'],report_path=str(path.relative_to(ROOT)),
                        error=audit['error'],human_review_completed=False)
        target=ROOT/'results/generation-support-probe.json'
        if target.exists():raise ValueError('Preserve existing probe metadata')
        target.write_text(json.dumps(metadata,indent=2)+'\n');print(json.dumps(metadata));return 0 if result['passed'] else 1
    except Exception as exc:
        print(json.dumps({'failure':sanitized_failure(exc)}));return 1


if __name__=='__main__':raise SystemExit(main())
