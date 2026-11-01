#!/usr/bin/env python3
"""Spec 006 sequential dev/test runner with hash-bound human calibration gate."""
import argparse
from dataclasses import fields
import importlib.metadata
import json
from pathlib import Path
import sys
import uuid
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from eval.generation.inputs import panel_inputs,calibration_cases,runtime
from eval.generation.experiment import execute_case,summarize,review_pack
from src.generation.service import AnswerService,VERSION,INSTRUCTIONS
from src.generation.retrieval import EvidenceRetriever
from src.generation.cache import CachedModel,immutable_json
from src.verify.claims import VERSION as SUPPORT_VERSION,INSTRUCTIONS as SUPPORT_INSTRUCTIONS
from eval.harness.judge import VERSION as JUDGE_VERSION,INSTRUCTIONS as JUDGE_INSTRUCTIONS
from src.baseline.provider import chat_model,sanitized_failure
from src.retrieval_v2.core import Config
from src.ingest.review import digest,normalized_json


def code_hashes():
    paths=sorted([*ROOT.glob('src/generation/*.py'),*ROOT.glob('src/verify/*.py'),*ROOT.glob('eval/generation/*.py'),ROOT/'scripts/run_generation_evaluation.py'])
    return {str(p.relative_to(ROOT)):digest(p.read_text()) for p in paths}


def check_calibration(gate,configuration_sha256,root=ROOT):
    if (gate.get('configuration_sha256')!=configuration_sha256 or not gate.get('reviewer')
            or not gate.get('reviewed_at') or gate.get('status')!='approved'
            or not gate.get('approval_text') or not gate.get('report_sha256')):
        raise ValueError('Owner development calibration required for this exact configuration')
    batch=(root/gate.get('calibration_batch','')).resolve()
    if not batch.is_relative_to((root/'results/runs').resolve()) or not (batch/'owner-review.md').exists():
        raise ValueError('Concrete calibration review pack required')
    if gate.get('review_pack_sha256')!=digest((batch/'owner-review.md').read_text()):
        raise ValueError('Reviewed calibration pack changed')
    expected={str((batch/p/m/'report.json').relative_to(root)) for p,modes in
              [('historical',['graph_v1','plain_flat']),('expanded',['directed','routed_flat','plain_flat'])] for m in modes}
    if set(gate['report_sha256'])!=expected: raise ValueError('All five calibration systems require review')
    for name,sha in gate['report_sha256'].items():
        path=(root/name).resolve()
        if not path.is_relative_to((root/'results/runs').resolve()): raise ValueError('Calibration report path outside local runs')
        report=json.loads(path.read_text())
        if report['logical_sha256']!=sha or report['manifests']['configuration_sha256']!=configuration_sha256 or report['manifests']['split']!='dev':
            raise ValueError('Reviewed calibration report changed')
        if report['logical_sha256']!=digest(normalized_json({k:v for k,v in report.items() if k!='logical_sha256'})):
            raise ValueError('Calibration report checksum changed')
    return True


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--split',choices=('dev','test'),default='dev')
    parser.add_argument('--batch',type=Path);parser.add_argument('--cache-only',action='store_true');parser.add_argument('--freeze',action='store_true')
    args=parser.parse_args()
    try:
        for gate_name in ('docs/retrieval-implementation.json','docs/expanded-implementation.json','docs/directed-retrieval-implementation.json','docs/directed-confirmation-implementation.json'):
            gate=json.loads((ROOT/gate_name).read_text())
            for name,sha in gate['source_sha256'].items():
                if digest((ROOT/name).read_text())!=sha: raise ValueError('Frozen prior retrieval source changed')
        data={p:panel_inputs(p) for p in ('historical','expanded','fresh')}
        chosen=json.loads((ROOT/'eval/retrieval_v2/selected.json').read_text())['config']
        selected={k:v for k,v in chosen.items() if k in {f.name for f in fields(Config)} and k!='evidence_budget'}
        base_model=chat_model()
        configurations={'historical':['graph_v1','plain_flat'],'expanded':['directed','routed_flat','plain_flat'], 'fresh':['directed','routed_flat','plain_flat']}
        dev_cases={p:calibration_cases(data[p]) for p in ('historical','expanded')}
        dependencies=('langchain-google-genai','google-genai','langchain-core','google-auth','python-dotenv')
        freeze={'version':'generation-eval-v1','source_sha256':code_hashes(),
                'generation_prompt':{'version':VERSION,'instructions':INSTRUCTIONS},
                'support_prompt':{'version':SUPPORT_VERSION,'instructions':SUPPORT_INSTRUCTIONS},
                'judge_prompt':{'version':JUDGE_VERSION,'instructions':JUDGE_INSTRUCTIONS},
                'model':base_model.config,'package_versions':{p:importlib.metadata.version(p) for p in dependencies},
                'budget':16,'selected_retrieval':selected,'systems':configurations,
                'inputs':{p:{'bundle_sha256':v['snapshot'].bundle_sha256,'corpus_sha256':v['corpus']['corpus_sha256'],
                             'index_id':v['index']['manifest']['index_id'],'gold_sha256':digest(normalized_json(v['gold'])),
                             'assignments_sha256':digest(normalized_json(v['assignments']))} for p,v in data.items()},
                'calibration_case_ids':{p:[q['id'] for q in qs] for p,qs in dev_cases.items()},
                'provider_budget_approved':True,'retry_policy':'one attempt; immutable failures; no hidden retries'}
        freeze['configuration_sha256']=digest(normalized_json(freeze))
        freeze_path=ROOT/'docs/generation-implementation.json'
        if args.freeze:
            if freeze_path.exists():
                if json.loads(freeze_path.read_text())!=freeze: raise ValueError('Existing generation freeze differs')
            else:freeze_path.write_text(json.dumps(freeze,indent=2)+'\n')
            print(json.dumps({'frozen_configuration':freeze['configuration_sha256'],'calibration_case_ids':freeze['calibration_case_ids']}));return 0
        if not freeze_path.exists() or json.loads(freeze_path.read_text())!=freeze: raise ValueError('Freeze implementation/configuration before generation')
        if args.split=='test':
            path=ROOT/'docs/reviews/generation-calibration-owner.json'
            if not path.exists():raise ValueError('Owner development calibration pending; no held-out calls allowed')
            check_calibration(json.loads(path.read_text()),freeze['configuration_sha256'])
        batch=args.batch or ROOT/'results/runs'/('generation-'+args.split+'-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:8])
        batch=batch.resolve()
        if not batch.is_relative_to((ROOT/'results/runs').resolve()):raise ValueError('Batch must stay under ignored results/runs')
        batch.mkdir(parents=True,exist_ok=True)
        batch_manifest={'configuration_sha256':freeze['configuration_sha256'],'split':args.split}
        manifest_path=batch/'batch.json'
        if manifest_path.exists():
            if json.loads(manifest_path.read_text())!=batch_manifest: raise ValueError('Batch configuration changed')
        else:immutable_json(manifest_path,batch_manifest)
        from eval.graph.evaluate import database_fingerprint
        fingerprints_before={v['database']:database_fingerprint(database=v['database']) for v in data.values()}
        model=CachedModel(base_model,batch/'model-cache',cache_only=args.cache_only)
        reports={};records_by_system={};cases_by_panel={};summaries={};embedding_attempts=0
        panels=('historical','expanded') if args.split=='dev' else ('historical','fresh')
        for p in panels:
            panel=data[p];cases=dev_cases[p] if args.split=='dev' else sorted([q for q in panel['gold'] if panel['assignments'][q['id']]=='test'],key=lambda q:q['id'])
            cases_by_panel[p]=cases;store,embedding=runtime(panel,cache_only=args.cache_only)
            for mode in configurations[p]:
                name=p+'/'+mode;system_type='lexgraph' if mode in ('directed','graph_v1') else 'flat_rag'
                retriever=EvidenceRetriever(panel['snapshot'],store,embedding,mode=mode,selected=selected)
                adapter=AnswerService(retriever,panel['snapshot'],model,model,system_type=system_type)
                records=[];directory=batch/p/mode
                for number,q in enumerate(cases):
                    path=directory/'attempts'/(digest(q['id'])+'.json')
                    record=execute_case(q,adapter,model,panel['registry'],path,freeze['configuration_sha256'])
                    records.append(record)
                    print(json.dumps({'panel':p,'system':mode,'case':q['id'],'completed':number+1,'total':len(cases),
                                      'status':record['output']['status'],'model_provider_attempts':model.provider_attempts}),flush=True)
                report=summarize(records,cases,adapter,{**batch_manifest,'panel':p,'budget':16})
                report_path=directory/'report.json'
                if report_path.exists():
                    if json.loads(report_path.read_text())!=report: raise ValueError('Immutable report differs on replay')
                else:immutable_json(report_path,report)
                reports[name]=report;records_by_system[name]=records
                summaries[name]={k:v for k,v in report.items() if k not in ('config','manifests','case_ids','records_sha256')}
                summaries[name]['report_directory']=str(directory.relative_to(ROOT))
            embedding_attempts+=embedding.provider_attempts
        fingerprints_after={v['database']:database_fingerprint(database=v['database']) for v in data.values()}
        if fingerprints_before!=fingerprints_after: raise ValueError('Graph/vector tables changed during generation')
        review_pack(batch,reports,records_by_system,cases_by_panel)
        template={**batch_manifest,'calibration_batch':str(batch.relative_to(ROOT)),'status':'pending owner review','reviewer':None,'reviewed_at':None,'approval_text':None,
                  'review_pack_sha256':digest((batch/'owner-review.md').read_text()),
                  'report_sha256':{str((batch/name/'report.json').relative_to(ROOT)):r['logical_sha256'] for name,r in reports.items()}}
        (batch/'review-template.json').write_text(json.dumps(template,indent=2)+'\n')
        summary={'kind':'Spec 006 '+args.split+' evaluation; human review pending','batch':str(batch.relative_to(ROOT)),
                 'configuration_sha256':freeze['configuration_sha256'],'systems':summaries,
                 'this_execution_model_attempts':model.provider_attempts,'this_execution_embedding_attempts':embedding_attempts,
                 'owner_review_pack':str((batch/'owner-review.md').relative_to(ROOT)),
                 'tables_unchanged':fingerprints_before==fingerprints_after,
                 'table_fingerprints_before':fingerprints_before,'table_fingerprints_after':fingerprints_after}
        (batch/'execution-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
        target=ROOT/'results'/('generation-'+args.split+('-replay' if args.cache_only else '')+'.json')
        if target.exists() and not args.cache_only:
            previous=json.loads(target.read_text())
            if previous['batch']!=summary['batch']: raise ValueError('Preserve existing generation summary; use a separate output version')
        target.write_text(json.dumps(summary,indent=2)+'\n')
        print(json.dumps({'batch':summary['batch'],'review_pack':summary['owner_review_pack'],
                          'live_model_attempts':model.provider_attempts,'live_embedding_attempts':embedding_attempts,'human_review':'pending'}),flush=True)
        return 0
    except Exception as exc:
        print(json.dumps({'failure':sanitized_failure(exc)}),flush=True);return 1


if __name__=='__main__':raise SystemExit(main())
