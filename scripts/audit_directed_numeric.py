#!/usr/bin/env python3
"""Supplemental zero-call precision audit; never overwrites frozen first scores."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from eval.retrieval_v2.confirmation import inputs,DATABASE
from eval.expanded.experiment import ExpandedPgIndex,retrieve as v1,summarize
from eval.harness.core import evidence_registry
from eval.retrieval.metrics import score
from src.baseline.index import reference_search
from src.retrieval.cache import CachedEmbeddings
from src.retrieval_v2 import Config,retrieve
from src.ingest.review import digest,normalized_json


def main():
    first=json.loads((ROOT/'results/directed-fresh.json').read_text())
    _,gold,_,_,bundle,snapshot,_=inputs();questions={q['id']:q for q in gold}
    folder=ROOT/'data/processed/evaluation/directed-fresh';index=json.loads((folder/'index.json').read_text())
    class Disabled:
        config=index['manifest']['embedding_config']
        def query(self,text):raise ValueError('Audit uses saved vectors only')
    cache=CachedEmbeddings(Disabled(),folder/'query-vectors',index['manifest']['dimension'])
    store=ExpandedPgIndex(index,database=DATABASE);registry=evidence_registry(bundle)
    selected=first['manifest']['selected_config'];audits=[];conditional={}
    for row in first['cases']:
        if not row['error']:continue
        ra=row['rank_audit']
        if not ra or ra['maximum_distance_error'] is None or ra['maximum_distance_error']>ra['distance_tolerance']:
            continue  # Do not excuse provider errors or material index differences.
        q=questions[row['id']];vector=cache.query(q['question'])
        native=store.search(vector,q['as_of'],len(index['chunks']));reference=reference_search(index,vector,q['as_of'],len(index['chunks']))
        sides={};outputs={}
        for side,ranked in [('postgres',native),('reference',reference)]:
            outs={}
            for b in (4,8,16):
                cfg=Config(evidence_budget=b,reference_first=selected['reference_first'],entry_k=selected['entry_k'],max_hops=selected['max_hops'],node_limit=selected['node_limit'])
                old,flat=v1(snapshot,ranked,q['as_of'],b)
                outs.update({f'directed{b}':retrieve(snapshot,ranked,q['question'],q['as_of'],config=cfg),
                             f'routed_flat{b}':retrieve(snapshot,ranked,q['question'],q['as_of'],config=cfg,graph=False),
                             f'plain_flat{b}':flat,f'v1_graph{b}':old})
            sides[side]={s:score(q,out,registry,graph=s.startswith(('directed','v1_graph'))) for s,out in outs.items()}
            outputs[side]={s:out['evidence_ids'] for s,out in outs.items()}
        mismatches=[{'position':n+1,'postgres_id':a['id'],'reference_id':b['id'],'postgres_distance':a['distance'],'reference_distance':b['distance']} for n,(a,b) in enumerate(zip(native,reference)) if a['id']!=b['id']]
        metrics_equal=sides['postgres']==sides['reference']
        unit_sets_equal=all(set(outputs['postgres'][s])==set(outputs['reference'][s]) for s in outputs['postgres'])
        audits.append({'id':q['id'],'first_run_error':row['error'],'maximum_distance_error':ra['maximum_distance_error'],
                       'rank_mismatches':mismatches,'metric_agreement_all_systems_budgets':metrics_equal,
                       'selected_unit_sets_equal_all_systems_budgets':unit_sets_equal,'scores':sides,'evidence_ids':outputs})
        if metrics_equal and unit_sets_equal:conditional[q['id']]=sides['postgres']
    aggregates={}
    for system in first['systems']:
        rows=[conditional.get(r['id'],{}).get(system,r['scores'][system]) for r in first['cases']]
        aggregates[system]=summarize(rows,gold)
    audit={'kind':'Supplemental native/reference numeric audit; first frozen report remains primary and unchanged',
           'first_logical_sha256':first['logical_sha256'],'settings_changed':False,'retrieval_code_changed':False,
           'provider_attempts':cache.provider_attempts,'cases':audits,'conditionally_resolved_cases':sorted(conditional),
           'conditional_aggregates':aggregates,'limitations':['Post-held-out validation diagnosis, not a new blind benchmark',
              'Conditional aggregate only replaces local guard failures with matching actual/reference evidence and deterministic scores',
              'No provider failure, material index error or gold correction is excused; original failures stay in the first report']}
    audit['logical_sha256']=digest(normalized_json(audit))
    (ROOT/'results/directed-numeric-audit.json').write_text(json.dumps(audit,indent=2)+'\n')
    print(json.dumps({'audited':len(audits),'resolved':sorted(conditional),'zero_provider_calls':cache.provider_attempts==0,
      'metric_agreement':[a['metric_agreement_all_systems_budgets'] for a in audits],
      'selected_sets_equal':[a['selected_unit_sets_equal_all_systems_budgets'] for a in audits]}))


if __name__=='__main__':main()
