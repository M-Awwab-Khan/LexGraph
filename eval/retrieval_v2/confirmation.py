"""Separately approved combined snapshot; no changes to prior datasets/stores."""
from copy import deepcopy
import json
from pathlib import Path
from eval.expanded.experiment import approved_inputs,project
from eval.retrieval_v2.approval import approved_fresh
from src.graph import GraphSnapshot
from src.baseline.corpus import build_corpus
from src.ingest.review import digest,normalized_json

ROOT=Path(__file__).resolve().parents[2]
DATABASE='lexgraph_pk_directed_v2'


def inputs(root=ROOT):
    prior,_,prior_ledger,_,_,_=approved_inputs(root)
    fresh,gold,index,ledger=approved_fresh(root)
    if fresh['prior_corpus_sha256']!=digest(normalized_json(prior)):
        raise ValueError('Previously approved context changed')
    if {u['article_family'] for u in prior['units']}&{u['article_family'] for u in fresh['units']}:
        raise ValueError('Fresh family overlap')
    legacy=json.loads((root/'data/processed/ingest/bundle.json').read_text())
    combined={**fresh,'units':deepcopy(prior['units']+fresh['units']),
              'relations':deepcopy(prior['relations']+fresh['relations']),
              'scope':'Approved expanded context plus independently approved fresh edition-point excerpts; no historical/operational-force certification'}
    joint_review={**ledger,'review_id':ledger['review_id']+'-combined',
                  'source_review_records':[prior_ledger['review_id'],ledger['review_id']]}
    bundle=project(combined,joint_review,legacy)
    bundle.pop('bundle_sha256')
    bundle['source_approval_sha256']=[digest(normalized_json(prior_ledger)),digest(normalized_json(ledger))]
    # Retain each unit's actual approval origin alongside the validated joint view.
    prior_ids={u['id'] for u in prior['units']}|{r['id'] for r in prior['relations']}
    for unit in bundle['versions']+bundle['relations']:
        unit['source_review_id']=prior_ledger['review_id'] if unit['id'] in prior_ids else ledger['review_id']
    bundle['bundle_sha256']=digest(normalized_json(bundle))
    snapshot=GraphSnapshot.from_bundle(bundle)
    return fresh,gold,index,ledger,bundle,snapshot,build_corpus(bundle)
