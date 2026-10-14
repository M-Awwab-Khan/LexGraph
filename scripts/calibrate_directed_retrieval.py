#!/usr/bin/env python3
"""Zero-provider development-only calibration; never reads test cache vectors."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from eval.expanded.experiment import approved_inputs, check_corpus, retrieve as v1, summarize
from eval.harness.core import evidence_registry
from eval.retrieval.metrics import score
from src.baseline.index import reference_search
from src.retrieval_v2 import Config, retrieve
from src.retrieval.cache import CachedEmbeddings
from src.ingest.review import digest,normalized_json


def main():
    _,all_gold,ledger,bundle,snapshot,corpus=approved_inputs()
    dev=[q for q in all_gold if q['split']=='dev'];del all_gold
    if len(dev)!=41:raise ValueError('Approved development split changed')
    folder=ROOT/'data/processed/evaluation/expanded';index=json.loads((folder/'index.json').read_text());check_corpus(index,corpus)
    class Disabled:
        config=index['manifest']['embedding_config']
        def query(self,text):raise ValueError('Development cache missing; provider calls disabled')
    cache=CachedEmbeddings(Disabled(),folder/'query-vectors',index['manifest']['dimension'])
    registry=evidence_registry(bundle);systems={};records=[]
    for q in dev:
        vector=cache.query(q['question']);ranked=reference_search(index,vector,q['as_of'],len(index['chunks']))
        outputs={}
        for budget in (4,8,16):
            old,flat=v1(snapshot,ranked,q['as_of'],budget);outputs[f'v1_{budget}']=old;outputs[f'flat_{budget}']=flat
            for priority in (True,False):
                name='reference_first' if priority else 'vector_first'
                config=Config(evidence_budget=budget,reference_first=priority)
                outputs[f'{name}_{budget}']=retrieve(snapshot,ranked,q['question'],q['as_of'],config=config)
            outputs[f'routed_flat_{budget}']=retrieve(snapshot,ranked,q['question'],q['as_of'],config=Config(evidence_budget=budget),graph=False)
        scores={name:score(q,out,registry,graph=name.startswith(('v1','reference_first','vector_first'))) for name,out in outputs.items()}
        for name,s in scores.items():systems.setdefault(name,[]).append(s)
        records.append({'id':q['id'],'split':'dev','scores':scores,'outputs':{name:{'ids':out['evidence_ids'],'hash':out.get('logical_sha256'),'gaps':out.get('coverage_gaps',[])} for name,out in outputs.items()}})
    aggregates={name:summarize(rows,dev) for name,rows in systems.items()}
    # Predefined selection: maximize dev family-macro all-required at primary16;
    # then macro recall; tied candidates prefer reviewed references first.
    def objective(name):
        panel=aggregates[name+'_16']['splits']['dev']
        return (panel['family_macro_all_required'],panel['family_macro_gold_recall'],name=='reference_first')
    chosen=max(('reference_first','vector_first'),key=objective)
    report={'kind':'Development-only directed retrieval calibration; zero live model calls','gold_sha256':digest(normalized_json(dev)),'approved_parent_gold_sha256':ledger['gold_sha256'],'case_count':len(dev),'heldout_cases':0,'provider_attempts':cache.provider_attempts,'systems':aggregates,'cases':records,'selected':{'reference_first':chosen=='reference_first','entry_k':3,'max_hops':2,'node_limit':64,'primary_budget':16},'selection_rule':'Dev family-macro all-required at16, then dev family-macro recall, then reference-first tie break','limitations':['Exact-quote named-provision dev templates; direct routing gains must be separated from graph links','Fresh article families and unnamed phrase cases need owner corpus/gold review before confirmation','Inspected old held-out cases are not rerun or used for parameter selection']}
    report['logical_sha256']=digest(normalized_json(report))
    (ROOT/'results/directed-retrieval-dev.json').write_text(json.dumps(report,indent=2)+'\n')
    (ROOT/'eval/retrieval_v2/selected.json').write_text(json.dumps({'status':'selected on approved dev only; fresh confirmation requires owner corpus/gold review','config':report['selected'],'dev_logical_sha256':report['logical_sha256']},indent=2)+'\n')
    print(json.dumps({'selected':report['selected'],'dev_cases':len(dev),'heldout_cases':0,'provider_attempts':cache.provider_attempts,'primary_dev':{name:aggregates[name]['splits']['dev'] for name in (chosen+'_16','v1_16','flat_16','routed_flat_16')}}))


if __name__=='__main__':main()
