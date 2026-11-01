"""JSON answering CLI; review flags are available to future API/UI callers."""
import argparse
import json
from pathlib import Path
from dataclasses import fields
from eval.generation.inputs import panel_inputs,runtime,ROOT
from src.baseline.provider import chat_model,sanitized_failure
from src.generation.cache import CachedModel
from src.generation.retrieval import EvidenceRetriever
from src.generation.service import AnswerService
from src.retrieval_v2.core import Config


def main():
    parser=argparse.ArgumentParser();parser.add_argument('question');parser.add_argument('--as-of')
    parser.add_argument('--panel',choices=('historical','expanded','fresh'),default='fresh')
    parser.add_argument('--mode',choices=EvidenceRetriever.MODES,default='directed')
    parser.add_argument('--budget',type=int,default=16);parser.add_argument('--cache-only',action='store_true')
    args=parser.parse_args()
    try:
        panel=panel_inputs(args.panel);store,embeddings=runtime(panel,cache_only=args.cache_only)
        chosen=json.loads((ROOT/'eval/retrieval_v2/selected.json').read_text())['config']
        selected={k:v for k,v in chosen.items() if k in {f.name for f in fields(Config)} and k!='evidence_budget'}
        model=CachedModel(chat_model(),ROOT/'results/runs/generation-cli/model-cache',cache_only=args.cache_only)
        retriever=EvidenceRetriever(panel['snapshot'],store,embeddings,mode=args.mode,budget=args.budget,selected=selected)
        result=AnswerService(retriever,panel['snapshot'],model,model,budget=args.budget).answer({'question':args.question,'as_of':args.as_of})
        print(json.dumps(result,indent=2));return int(result['status']=='error')
    except Exception as exc:
        print(json.dumps({'status':'error','error':sanitized_failure(exc)}));return 1


if __name__=='__main__': raise SystemExit(main())
