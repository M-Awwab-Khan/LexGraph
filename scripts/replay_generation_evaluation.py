#!/usr/bin/env python3
"""Re-execute successful answer pipelines using only original prompt/vector caches."""
import argparse
import json
from pathlib import Path
import sys
import uuid
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_generation_evaluation import code_hashes
from eval.generation.inputs import panel_inputs,runtime
from eval.generation.experiment import execute_case,summarize
from src.generation.service import AnswerService
from src.generation.retrieval import EvidenceRetriever
from src.generation.cache import CachedModel,immutable_json
from src.baseline.provider import chat_model,sanitized_failure
from src.ingest.review import digest,normalized_json


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--batch',required=True,type=Path)
    parser.add_argument('--output',type=Path,default=ROOT/'results/generation-pipeline-replay.json');args=parser.parse_args()
    try:
        target=args.output.resolve()
        if not target.is_relative_to((ROOT/'results').resolve()) or target.exists():raise ValueError('Use a new metadata output path under results/')
        batch=args.batch.resolve()
        if not batch.is_relative_to((ROOT/'results/runs').resolve()):raise ValueError('Replay batch outside local runs')
        freeze=json.loads((ROOT/'docs/generation-implementation.json').read_text())
        if code_hashes()!=freeze['source_sha256']:raise ValueError('Frozen generation code changed')
        manifest=json.loads((batch/'batch.json').read_text())
        if manifest['configuration_sha256']!=freeze['configuration_sha256']:raise ValueError('Frozen configuration changed')
        base=chat_model()
        if base.config!=freeze['model']:raise ValueError('Model replay configuration changed')
        model=CachedModel(base,batch/'model-cache',cache_only=True)
        replay=ROOT/'results/runs'/('generation-pipeline-replay-'+uuid.uuid4().hex[:8]);replay.mkdir()
        rows=[];embedding_attempts=0;failure_ids=[]
        for report_path in sorted(batch.glob('*/*/report.json')):
            panel_name,mode=report_path.parent.relative_to(batch).parts
            panel=panel_inputs(panel_name);by_id={q['id']:q for q in panel['gold']}
            expected=json.loads(report_path.read_text());store,embeddings=runtime(panel,cache_only=True)
            adapter=AnswerService(EvidenceRetriever(panel['snapshot'],store,embeddings,mode=mode,selected=freeze['selected_retrieval']),
                                  panel['snapshot'],model,model,system_type=expected['system_type'])
            records=[];cases=[];count=0
            for identity in expected['case_ids']:
                q=by_id[identity];cases.append(q)
                original=json.loads((report_path.parent/'attempts'/(digest(identity)+'.json')).read_text())
                if original['output']['status']!='ok':
                    # Network failures cannot be reproduced without a network call.
                    # Preserve them explicitly rather than claim successful replay.
                    records.append(original);failure_ids.append(panel_name+'/'+mode+'/'+identity);continue
                actual=execute_case(q,adapter,model,panel['registry'],replay/panel_name/mode/'attempts'/(digest(identity)+'.json'),freeze['configuration_sha256'])
                if actual!=original:raise ValueError('Pipeline replay differs from original immutable attempt')
                records.append(actual);count+=1
            report=summarize(records,cases,adapter,expected['manifests'])
            if report!=expected:raise ValueError('Recomputed scores/report differ')
            rows.append({'panel':panel_name,'mode':mode,'reexecuted_successful_attempts':count,
                         'logical_sha256':report['logical_sha256'],'exact_match':True})
            embedding_attempts+=embeddings.provider_attempts
            print(json.dumps(rows[-1]),flush=True)
        if not rows:raise ValueError('No completed generation reports to replay')
        result={'kind':'Independent cached generation/support/judge pipeline replay',
                'original_batch':str(batch.relative_to(ROOT)),'replay_batch':str(replay.relative_to(ROOT)),
                'configuration_sha256':freeze['configuration_sha256'],'systems':rows,
                'model_provider_attempts':model.provider_attempts,'embedding_provider_attempts':embedding_attempts,
                'preserved_unreplayed_failure_ids':failure_ids,'all_report_hashes_match':True}
        if model.provider_attempts or embedding_attempts:raise ValueError('Replay made a provider call')
        result['logical_sha256']=digest(normalized_json(result));immutable_json(replay/'report.json',result)
        target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result));return 0
    except Exception as exc:
        print(json.dumps({'failure':sanitized_failure(exc)}));return 1


if __name__=='__main__':raise SystemExit(main())
