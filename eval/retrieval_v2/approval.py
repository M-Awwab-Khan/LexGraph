"""Separate fresh owner approval; older reviews cannot authorize new sources/gold."""
import json
from pathlib import Path
from eval.expanded.prepare import require_approval
from src.ingest.review import digest, normalized_json

ROOT=Path(__file__).resolve().parents[2]


def check_fresh(corpus,gold,index,ledger):
    require_approval(corpus,gold,ledger)
    if not ledger.get('review_id'):raise ValueError('Actual fresh owner review identity required')
    if ledger.get('reference_resolution_mapping_ids')!=index['reference_resolution_mapping_ids'] or ledger.get('reference_resolution_cases')!=index['reference_resolution_review_cases']:
        raise ValueError('Fresh reference-resolution sign-off required')
    if ledger.get('review_pack_sha256')!=index['review_pack_sha256']:
        raise ValueError('Fresh reviewed packs changed')
    if digest(normalized_json(corpus))!=index['corpus_sha256'] or digest(normalized_json(gold))!=index['gold_sha256']:
        raise ValueError('Frozen fresh source/gold changed')
    return True


def approved_fresh(root=ROOT):
    folder=root/'data/processed/evaluation/directed-fresh'
    corpus=json.loads((folder/'corpus-candidates.json').read_text())
    gold=json.loads((folder/'gold-candidates.json').read_text())
    index=json.loads((root/'eval/retrieval_v2/fresh-review-index.json').read_text())
    path=root/'docs/reviews/directed-fresh-owner.json'
    if not path.exists():raise ValueError('New owner approval required for fresh corpus and gold; no loading or model calls allowed')
    ledger=json.loads(path.read_text());check_fresh(corpus,gold,index,ledger)
    for name,sha in ledger['review_pack_sha256'].items():
        if digest((folder/name).read_text())!=sha:raise ValueError('Fresh owner pack changed')
    return corpus,gold,index,ledger
