"""Deterministic flat documents from accepted, reviewed evidence only."""
import json
from datetime import date
from pathlib import Path
from eval.harness.core import evidence_registry
from src.ingest.review import digest,normalized_json
from src.ingest.pipeline import validate_bundle
from src.ingest.sources import SourceCatalog

VERSION='flat-corpus-v1'

def build_corpus(bundle,*,size=1200,overlap=120):
    if not isinstance(size,int) or not isinstance(overlap,int) or not 0<=overlap<size:
        raise ValueError('Invalid chunk configuration')
    nodes={n['id']:n for n in bundle['nodes']}
    registry=evidence_registry(bundle);chunks=[];included=[]
    for identity,unit in sorted(registry.items()):
        if not unit.get('verified') or not unit.get('eval_eligible'):continue
        start=unit['covered_from'];until=unit['covered_until']
        if date.fromisoformat(start)>=date.fromisoformat(until):raise ValueError('Invalid reviewed interval')
        if not unit.get('sources'):raise ValueError('Missing source provenance')
        if unit.get('kind')=='relation':
            label=f"Reviewed {unit['kind']} assertion: {unit['from_node']} -> {unit['to_node']}"
            body=normalized_json(unit['scope'])
        else:
            label=nodes.get(unit['node_id'],{}).get('label',unit['node_id'])
            label=unit['node_id']+' — '+label
            body=unit['text'] if unit['state']=='present' else '[Reviewed metadata: this scoped provision is absent. No operative constitutional wording is supplied.]'
        included.append(identity)
        # Fixed exact character spans. Context header is metadata, not legal text.
        offset=0
        while offset<len(body):
            end=min(len(body),offset+size);text=body[offset:end]
            row={'evidence_units':[identity],'covered_from':start,'covered_until':until,
                 'label':label,'state':unit.get('state','relation'),'text':text,
                 'span_start':offset,'span_end':end,'parent_text_sha256':digest(body),
                 'text_sha256':digest(text),'sources':unit['sources'],'verified':True}
            row['id']='chunk/'+digest(normalized_json(row))
            chunks.append(row)
            if end==len(body):break
            offset=end-overlap
    value={'version':VERSION,'graph_bundle_sha256':bundle['bundle_sha256'],
           'chunk_config':{'size_characters':size,'overlap_characters':overlap,'boundary':'exact characters'},
           'evidence_units':included,'chunks':chunks,'excluded_unreviewed':len(registry)-len(included)}
    value['corpus_sha256']=digest(normalized_json(value))
    return value

def accepted_corpus(root=Path('.')):
    root=Path(root);bundle=json.loads((root/'data/processed/ingest/bundle.json').read_text())
    accepted=json.loads((root/'docs/ingestion-acceptance.json').read_text())
    if bundle['bundle_sha256']!=accepted['bundle_sha256']:raise ValueError('Accepted graph mismatch')
    validate_bundle(bundle)
    catalog=SourceCatalog(root)
    for unit in evidence_registry(bundle).values():
        if unit.get('verified'):
            for source in unit['sources']:catalog.require(source['snapshot_sha256'],source['url'])
    return build_corpus(bundle)
