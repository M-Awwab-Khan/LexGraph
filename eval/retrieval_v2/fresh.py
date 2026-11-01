"""Unverified fresh-family source and gold preparation after retrieval freeze."""
from collections import defaultdict
import json
from pathlib import Path
import re
import subprocess
from src.ingest.sources import SourceCatalog,SourceError
from src.ingest.reconcile import PRIMARY
from src.ingest.review import digest,normalized_json
from eval.expanded.prepare import primary_blocks,reference_candidates,DAY,UNTIL
from src.retrieval_v2 import mentions

ARTICLES=('175B','175C','177','178','179','180','181','182','183','185','187','188','189','190','191',
          '192','193','194','195','196','197','198','199','200','201','202','202A','203A','203B','203C','203D','203E','203F','204','205','206','207','208','209','210','211','212',
          '213','214','215','216','217','218','219','220','221','222','223','224','224A','225','226',
          '227','228','229','230','231','232','233','234','235','236','237','240','241','242','243','244','245',
          '248','249','250','251','252','253','254','255','256','257','258','260','261','262','264','265','267')


def extract(blocks,bundle,source,*,limit=100):
    nodes={n['id']:n for n in bundle['nodes']};groups={};rejected=[]
    for number in ARTICLES:
        node='article/'+number
        if number not in blocks or node not in nodes:raise SourceError('Fresh primary article/identity missing '+number)
        lines=blocks[number];text=' '.join(r['text'] for r in lines).strip()
        if re.search(r'^\[?[^.]*\b(?:Omitted|Repealed)\b',text):rejected.append({'node_id':node,'reason':'inactive body; not promoted'});continue
        direct=[n for n in nodes.values() if n.get('parent')==node and n['kind']=='Clause' and re.fullmatch(r'\([0-9]+[A-Z]?\)|\([a-z]\)',n['label'])]
        labels={n['label'].strip('()'):n['id'] for n in direct};starts=[]
        for i,line in enumerate(lines):
            match=re.match(r'^\[?\(([0-9]+[A-Z]?|[a-z])\)',line['text'])
            if match and match[1] in labels:
                base=91 if line['page']%2 else 163
                if i==0 or float(line['line_box']['xMin'])>=base+18:starts.append((i,match[1]))
        if len({label for _,label in starts})!=len(starts):
            rejected.append({'node_id':node,'reason':'ambiguous repeated clause labels; affected Article stopped'});continue
        excerpts=[]
        if direct and starts:
            intro=lines[:starts[0][0]]
            for j,(offset,label) in enumerate(starts):
                end=starts[j+1][0] if j+1<len(starts) else len(lines)
                excerpts.append((labels[label],intro+lines[offset:end],len(intro)))
        elif not direct:excerpts=[(node,lines,0)]
        else:rejected.append({'node_id':node,'reason':'primary clause boundaries not reconciled; affected Article stopped'});continue
        for identity,fragment,intro_count in excerpts:
            value=' '.join(r['text'] for r in fragment).strip()
            body=' '.join(r['text'] for r in fragment[intro_count:]).strip()
            remainder=re.sub(r'^\[?\([0-9A-Za-z]+\)\s*','',body)
            if re.match(r'^\[?\s*(?:Omitted|Repealed)\b',remainder,re.I) or re.fullmatch(r'[\[\]*\s.]*',remainder):
                rejected.append({'node_id':identity,'reason':'inactive/empty marker; not operative wording'});continue
            if not value or len(value)>1100:continue  # Never truncate a legal unit.
            row={'id':identity+'/fresh-version/'+DAY+'/'+digest(value)[:16],'node_id':identity,'article_family':node,
                 'text':value,'text_sha256':digest(value),'representation':'primary PDF body words; headings/notes/superscripts removed, printed brackets/hyphens retained',
                 'governing_intro_included':bool(intro_count),'governing_intro_line_count':intro_count,
                 'verified':False,'eval_eligible':False,'covered_from':None,'covered_until':None,
                 'proposed_covered_from':DAY,'proposed_covered_until':UNTIL,'review_status':'pending-owner-fresh-corpus-approval',
                 'sources':[{'snapshot_sha256':source['sha256'],'url':source['requested_url'],'locator':'PDF page(s) '+','.join(str(p) for p in sorted({r['page'] for r in fragment}))+'; '+identity+'; source line boxes'}],
                 'source_fragments':fragment}
            groups.setdefault(node,[]).append(row)
    selected=[]
    for depth in range(max(map(len,groups.values()),default=0)):
        for family,rows in groups.items():
            if depth<len(rows):selected.append(rows[depth])
            if len(selected)>=limit:return selected,rejected
    return selected,rejected


def anchor(unit,all_units):
    text=' '.join(r['text'] for r in unit['source_fragments'][unit['governing_intro_line_count']:])
    text=re.sub(r'^\[?\([0-9A-Za-z]+\)\s*','',text);words=text.split()
    for offset in (0,4,8,12):
        for length in (8,12,18,24):
            phrase=' '.join(words[offset:offset+length]).strip()
            if len(phrase)<25 or mentions(phrase):continue
            matches=[u['id'] for u in all_units if phrase.casefold() in u['text'].casefold()]
            if matches==[unit['id']]:return phrase
    return None


def author(units,links,prior_units):
    by_id={u['id']:u for u in units};rows=[];seen=set();skipped=[]
    anchors={u['id']:anchor(u,prior_units+units) for u in units}
    def name(u):return u['node_id'].replace('article/','Article ').replace('/clause/',' clause ').replace('/',' subclause ')
    def add(kind,question,ids,edges=(),unknown=False,target=None):
        signature=('2025-11-20' if unknown else DAY,tuple(sorted(ids)),tuple(sorted(edges)),unknown,target)
        if signature in seen:return
        seen.add(signature);qid=f'fresh/{len(rows)+1:03d}'
        claims=[{'id':qid+f'/claim/{j+1}','text':by_id[i]['text'],'evidence':[i]} for j,i in enumerate(ids)]
        for j,rid in enumerate(edges):
            r=next(r for r in links if r['id']==rid)
            claims.append({'id':qid+f'/reference/{j+1}','text':'The source explicitly refers to '+r['literal_reference']+'.','evidence':[r['source_unit_id'],rid]})
        answer='No reviewed wording is certified outside this edition point; abstain.' if unknown else '\n'.join(by_id[i]['node_id']+': '+by_id[i]['text'] for i in ids)
        if edges:answer+='\n'+'\n'.join(c['text'] for c in claims if '/reference/' in c['id'])
        rows.append({'id':qid,'dataset':'directed-fresh-original','question':question,'as_of':signature[0],
                     'gold_answer':answer,'gold_claims':claims,'required_evidence':list(ids),'gold_relations':list(edges),
                     'primary_type':kind,'article_families':sorted({by_id[i]['article_family'] for i in ids}),
                     'group':'fresh/'+('|'.join(sorted({by_id[i]['article_family'] for i in ids})) if ids else 'unsupported'),
                     'split':'test','requires_abstention':unknown,'legal_judgment':any(r.get('requires_reference_resolution_review',False) for r in links if r['id'] in edges),
                     'review_status':'pending-owner-fresh-gold-approval','date_basis':'proposed primary-edition point only; owner review required',
                     'coverage_target':target,'evidence_signature':digest(normalized_json(signature)),
                     'source_hashes':sorted({s['snapshot_sha256'] for i in ids for s in by_id[i]['sources']})})
    for j,u in enumerate(units):
        phrase=anchors[u['id']]
        if j%2 and phrase:
            add('unnamed-phrase-lookup','As of 21 November 2025, find and quote the reviewed provision containing "'+phrase+'". Identify its Article/clause and preserve the complete available wording and conditions.',[u['id']])
        else:
            if j%2 and not phrase:skipped.append(u['id'])
            add('named-lookup','As of 21 November 2025, quote the reviewed text of '+name(u)+', preserving all available conditions.',[u['id']])
    # Reference-only starts: use cases whose mapped targets are independently
    # available in fresh families; never quietly require inspected old targets.
    grouped=defaultdict(list)
    for r in links:grouped[r['source_unit_id']].append(r)
    for source_id,edges in grouped.items():
        targets=[];eligible=True
        for r in edges:
            available=[u for u in units if u['node_id']==r['to_node'] or (r['to_node'].count('/')==1 and u['article_family']==r['to_node'])]
            if not available:eligible=False;break
            targets.extend(u['id'] for u in available)
        if not eligible:continue
        ids=list(dict.fromkeys([source_id]+targets))
        if len(ids)+len(edges)>8:continue
        add('source-only-reference','As of 21 November 2025, start from '+name(by_id[source_id])+'. Quote its reviewed wording, follow its stored explicit references, identify each referenced provision, and quote the independently reviewed target wording available in this corpus. Preserve qualifications; do not certify whole parent Articles.',ids,[r['id'] for r in edges])
    for unnamed in (False,True):
        pool=[u for u in units if not unnamed or anchors[u['id']]]
        count=0
        for offset in range(len(pool)):
            selected=[pool[offset]]
            for candidate in pool[offset+1:]+pool[:offset]:
                if candidate['article_family'] not in {u['article_family'] for u in selected}:selected.append(candidate)
                if len(selected)==3:break
            if len(selected)<3:continue
            if unnamed:
                q='As of 21 November 2025, find and quote the three reviewed provisions containing these phrases: '+ '; '.join('"'+anchors[u['id']]+'"' for u in selected)+'. Identify each Article/clause and preserve conditions; do not infer a conflict ruling.'
                if mentions(q):raise ValueError('Unnamed question accidentally reveals a target')
            else:q='As of 21 November 2025, quote '+', '.join(name(u) for u in selected)+' together. Preserve each provision’s conditions; do not infer a conflict ruling.'
            before=len(rows);add('unnamed-multi-provision' if unnamed else 'named-multi-provision',q,[u['id'] for u in selected])
            count+=len(rows)>before
            if count==20:break
    for u in units[:5]:add('unsupported','Using the edition-point corpus, give verified '+name(u)+' wording as of 20 November 2025.',[],unknown=True,target=u['node_id'])
    return rows,skipped


def prepare(root=Path('.')):
    root=Path(root)
    gate=json.loads((root/'docs/directed-retrieval-implementation.json').read_text())
    import hashlib
    for p,h in gate['source_sha256'].items():
        if hashlib.sha256((root/p).read_bytes()).hexdigest()!=h:raise ValueError('Frozen directed implementation changed')
    legacy=json.loads((root/'data/processed/ingest/bundle.json').read_text())
    prior=json.loads((root/'data/processed/evaluation/expanded/corpus-candidates.json').read_text())
    old_families={u['article_family'] for u in prior['units']}|{'article/6','article/8','article/90','article/175'}
    if old_families & {'article/'+a for a in ARTICLES}:raise ValueError('Fresh family rule violated')
    catalog=SourceCatalog(root);pin=next(s for s in legacy['sources'] if s['requested_url']==PRIMARY);source=catalog.require(pin['sha256'],PRIMARY)
    xml=subprocess.check_output(['pdftotext','-f','112','-l','206','-bbox-layout',str(source['path']),'-'],text=True)
    units,rejected=extract(primary_blocks(xml,first_page=112),legacy,source)
    links=reference_candidates(units,legacy);gold,skipped=author(units,links,prior['units'])
    if not units or {u['article_family'] for u in units}&old_families:raise ValueError('Fresh source overlap')
    corpus={'version':'directed-fresh-candidates-v1','verified':False,'legacy_graph_sha256':legacy['bundle_sha256'],
            'prior_corpus_sha256':digest(normalized_json(prior)),'implementation_freeze_sha256':digest(normalized_json(gate)),
            'scope':'Fresh independently reviewable excerpts at primary-edition point; no historical/operational legal-force certificate',
            'proposed_date':DAY,'proposed_until':UNTIL,'date_basis':'Primary PDF page 5 preface dated 21 November 2025',
            'primary_source':{k:source[k] for k in ('requested_url','sha256','size_bytes')},
            'units':units,'relations':links,'exclusions':rejected,'unnamed_phrase_exclusions':skipped,
            'selection':{'maximum_units':100,'maximum_characters_per_unit':1100,'body_PDF_pages':[112,206],'rule':'round robin curated unused article families; stop ambiguous/inactive units; never truncate'},
            'normalization':'Pinned PDF body font bbox29–32; exclude measured smaller headers/margins/notes; retain printed brackets/hyphens and governing introductions'}
    folder=root/'data/processed/evaluation/directed-fresh';folder.mkdir(parents=True,exist_ok=True)
    for name,value in [('corpus-candidates.json',corpus),('gold-candidates.json',gold)]:
        (folder/name).write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n')
    return corpus,gold
