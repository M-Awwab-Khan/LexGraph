"""Pinned bilingual import; edition uncertainty never defaults to today."""
import csv
import io
import json
from collections import Counter,defaultdict
from pathlib import Path
import pyarrow.parquet as pq
from src.ingest.sources import SourceCatalog
from src.ingest.review import digest,normalized_json
REVISION="80b563b0b837d8337ea8eb9700de6caca18bbc09"
REPO_REVISION="66467028fd51b2bd7fe3a763c6ab83ce301042d7"
BASE="https://huggingface.co/datasets/nlp-anonymous-researcher/LEGAL-UQA/resolve/"+REVISION+"/"
FIELDS=("question_eng","answer_eng","context_eng","question_urdu","answer_urdu","context_urdu","context_index","__index_level_0__")
def import_dataset(root=Path('.')):
    c=SourceCatalog(root);cases=[];sources=[];counts={};groups=defaultdict(set)
    for split in ('train','validation'):
        url=BASE+f"data/{split}-00000-of-00001.parquet";row=c.by_url[url];sources.append({k:row[k] for k in ('requested_url','resolved_url','sha256','size_bytes','retrieved_at')})
        records=pq.read_table(row['path']).to_pylist();counts[split]=len(records)
        for offset,record in enumerate(records):
            if any(k not in record or record[k] is None or isinstance(record[k],str) and not record[k].strip() for k in FIELDS):raise ValueError('Missing source field')
            index=record['__index_level_0__'];groups[record['context_index']].add(digest(record['context_eng']))
            cases.append({'id':f'legal-uqa/{REVISION}/{index}','dataset':'LEGAL-UQA','source_row_id':index,'source_split':split,'source_offset':offset,'question':record['question_eng'],'gold_answer':record['answer_eng'],'context':record['context_eng'],'original_fields':record,'primary_type':'benchmark','secondary_tags':[],'as_of':None,'date_basis':'unreviewed source edition; no current-date substitution','gold_claims':[],'required_evidence':[],'gold_relations':[],'review_status':'quarantined','legal_judgment':False,'coverage_requirement':'benchmark edition mapping requires review','source_hashes':[row['sha256']],'split':None,'group':f'benchmark/context/{record["context_index"]}','quarantine_reasons':['date-unreviewed','gold-evidence-unmapped']})
    ids=[r['source_row_id'] for r in cases]
    questions=Counter(r['question'].strip().casefold() for r in cases)
    if len(ids)!=len(set(ids)):raise ValueError('Duplicate source IDs')
    if len(cases)!=619 or counts!={'train':495,'validation':124}:raise ValueError('Unexplained benchmark count deviation')
    duplicates=[q for q,n in questions.items() if n>1]
    if duplicates:raise ValueError('Duplicate English questions require review')
    csv_url='https://raw.githubusercontent.com/nlp-anonymous-researcher/LEGAL-UQA/'+REPO_REVISION+'/data/document_chunks/article_wise_chunks_eng_urdu_processed.csv'
    context_source=c.by_url[csv_url];context_rows=list(csv.DictReader(io.StringIO(context_source['path'].read_text())))
    qa_url='https://raw.githubusercontent.com/nlp-anonymous-researcher/LEGAL-UQA/'+REPO_REVISION+'/data/augmented_datasets/qa_dataset_eng_v1.csv'
    qa_rows=list(csv.DictReader(io.StringIO(c.by_url[qa_url]['path'].read_text())))
    qa_questions=Counter(q['Question'] for q in qa_rows)
    context_index={int(r['Context_Index']):r['English_Context_Chunks'] for r in context_rows}
    aligned=sum(context_index.get(q['original_fields']['context_index'])==q['context'] for q in cases)
    if aligned!=619 or set(qa_questions)!={q['question'] for q in cases}:raise ValueError('Author artifact alignment mismatch')
    auxiliary=[]
    for url,row in c.by_url.items():
        if any(x in url for x in ('2410.13013v1','api/datasets/nlp-anonymous-researcher/LEGAL-UQA','66467028fd51b2bd7fe3a763c6ab83ce301042d7','63ea176f52421_610.pdf')):
            auxiliary.append({k:row[k] for k in ('requested_url','sha256','size_bytes')})
    manifest={'auxiliary_sources':sorted(auxiliary,key=lambda r:r['requested_url']),'author_csv_qa_rows':len(qa_rows),'author_csv_repeated_question_texts':{q:n for q,n in qa_questions.items() if n>1},'author_context_exact_matches':aligned,'artifact_reconciliation':'621 author CSV rows include two repeated question texts; HF has the same 619 unique question texts. All HF English contexts match author context IDs exactly. Answers in duplicate CSV rows are not silently merged.','dataset':'LEGAL-UQA','author_association':'paper 2410.13013v1 footnote 2 links this distribution','revision':REVISION,'author_repository_revision':REPO_REVISION,'sources':sources,'count':len(cases),'split_counts':counts,'duplicate_row_ids':0,'duplicate_english_questions':len(duplicates),'missing_required_fields':0,'context_indices':len(groups),'context_ids_with_multiple_english_texts':[k for k,v in groups.items() if len(v)>1],'author_context_csv_rows':len(context_rows),'unused_context_indices':sorted(set(range(312))-set(groups)),'date_policy':{'paper_bibliography_year':2023,'linked_PDF_edition_cutoff':'2018-05-31','linked_PDF_preface_date':'2022-04-28','as_of':None,'status':'unreviewed; row-level text alignment required'},'license':{'author_repository':'MIT; saved LICENSE at pinned repository revision','huggingface_distribution':'no explicit license declaration in dataset card/API','redistribution':'pending; author code license not silently assigned to HF dataset'},'quarantined':len(cases),'temporal_scoring_eligible':0,'normalization':'preserve all original fields and row IDs, retain upstream split separately','cases_sha256':digest(normalized_json(cases))}
    return cases,manifest

def grouped_split(cases,seed='LexGraphPK-002-v1'):
    groups=sorted({q['group'] for q in cases},key=lambda g:digest(seed+g))
    # Whole groups stay together. Tiny original scope intentionally keeps the
    # connected temporary-chain family held out, preventing boundary leakage.
    test={g for g in groups if digest(seed+g)[:8]<'33333333'}
    if 'original/temporary-chain' in groups:test.add('original/temporary-chain')
    if len(test)==len(groups):test.remove(groups[0])
    assignments={q['id']:('test' if q['group'] in test else 'dev') for q in cases}
    return {'algorithm':'sha256 whole-group threshold 20%; temporary-chain family held out','seed':seed,'group_assignments':{g:('test' if g in test else 'dev') for g in groups},'assignments':assignments,'case_hashes':{q['id']:digest(normalized_json(q)) for q in cases},'status':'candidate split frozen before comparative runs; gold approval still required','counts':dict(Counter(assignments.values()))}
