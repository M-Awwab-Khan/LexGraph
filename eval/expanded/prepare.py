"""Prepare primary-source review candidates; never promote them to verified law."""
from collections import defaultdict
import json
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET
from src.ingest.sources import SourceCatalog,SourceError
from src.ingest.reconcile import PRIMARY
from src.ingest.review import digest,normalized_json

VERSION='expanded-candidates-v1'
DAY='2025-11-21';UNTIL='2025-11-22'
# Diverse additions chosen by topic before any expanded retrieval scores.
ARTICLES=('8','9','9A','10','10A','11','12','13','14','15','16','17','18','19','19A','20','21','22','23','24','25','25A','26','27','28',
          '50','51','53','54','55','59','62','63','64','65','66','67','68','69','70','73','74','75','76','77','78','79','80','81','82','83','84','85','86','87','88','89',
          '97','98','99','100','141','142','143','144','148','149','153','154','155','156','157','158','160','161','162','166','167','168','169','170','171')
NS={'x':'http://www.w3.org/1999/xhtml'}


def primary_blocks(xml, *, first_page=29):
    root=ET.fromstring(xml);articles={};current=None
    for page_no,page in enumerate(root.findall('.//x:page',NS),first_page):
        if (float(page.attrib['width']),float(page.attrib['height']))!=(612.,792.):raise SourceError('Primary PDF layout changed')
        lines=sorted(page.findall('.//x:line',NS),key=lambda l:(float(l.attrib['yMin']),float(l.attrib['xMin'])))
        for line in lines:
            allwords=line.findall('x:word',NS);raw=' '.join(w.text or '' for w in allwords)
            if 'CONSTITUTION OF PAKISTAN' in raw:continue
            # This frozen PDF's body fonts have measured bbox height ~30.3;
            # margin titles ~23.5, notes ~22.1, superscripts ~15.2. This is
            # a source-specific extraction, not a universal PDF parser.
            words=[w for w in allwords if 29<=float(w.attrib['yMax'])-float(w.attrib['yMin'])<=32]
            text=' '.join(w.text or '' for w in words)
            if not text or (text.isdigit() and float(line.attrib['yMin'])<100):continue
            if re.match(r'^(PART|CHAPTER)\b',text):continue
            m=re.match(r'^\[?(\d+[A-Z]*)\.\s*(.*)',text)
            if m:
                current=m[1]
                text=('[' if text.startswith('[') else '')+m[2]
                if current in articles:raise SourceError('Duplicate primary article start '+current)
                articles[current]=[]
            elif words and all(float(w.attrib['yMax'])-float(w.attrib['yMin'])>30.8 for w in words):continue
            if current:articles[current].append({'page':page_no,'text':text,'line_box':dict(line.attrib)})
    return articles


def legal_units(blocks,bundle,source):
    nodes={n['id']:n for n in bundle['nodes']};groups={};rejected=[]
    for number in ARTICLES:
        node='article/'+number
        if number not in blocks:raise SourceError('Required primary article missing '+number)
        lines=blocks[number];text=' '.join(r['text'] for r in lines).strip()
        if re.search(r'^\[?[^.]*\b(?:Omitted|Repealed)\b',text):rejected.append({'node_id':node,'reason':'inactive body; outside proposed active scope'});continue
        direct=[n for n in nodes.values() if n.get('parent')==node and n['kind']=='Clause' and re.fullmatch(r'\([0-9]+[A-Z]?\)|\([a-z]\)',n['label'])]
        labels={n['label'].strip('()'):n['id'] for n in direct};starts=[]
        for i,line in enumerate(lines):
            match=re.match(r'^\[?\(([0-9]+[A-Z]?|[a-z])\)',line['text'])
            if match and match[1] in labels:
                # Wrapped references at the body left margin are not new clauses.
                # This edition's odd/even main columns start at x=91/163;
                # real paragraph labels are indented. Article's first row may
                # carry (1) next to its article number at the left margin.
                base=91 if line['page']%2 else 163
                if i==0 or float(line['line_box']['xMin'])>=base+18:
                    starts.append((i,match[1]))
        seen=[label for _,label in starts]
        if len(seen)!=len(set(seen)):
            rejected.append({'node_id':node,'reason':'ambiguous repeated top-level clause label; affected article not used'});continue
        excerpts=[]
        if direct and starts:
            intro=lines[:starts[0][0]]
            for j,(offset,label) in enumerate(starts):
                end=starts[j+1][0] if j+1<len(starts) else len(lines)
                excerpts.append((labels[label],intro+lines[offset:end],bool(intro)))
        elif not direct:excerpts=[(node,lines,False)]
        else:rejected.append({'node_id':node,'reason':'primary clause boundaries not reconciled'});continue
        for identity,fragment,prefixed in excerpts:
            value=' '.join(r['text'] for r in fragment).strip()
            if not value or len(value)>1100 or re.fullmatch(r'[\[\]*\s]+',value):continue
            row={'id':identity+'/expanded-version/'+DAY+'/'+digest(value)[:16],'node_id':identity,'article_family':node,'text':value,'text_sha256':digest(value),
                 'representation':'primary PDF body words; headings/notes/superscripts removed, brackets and printed hyphens retained',
                 'governing_intro_included':prefixed,'verified':False,'eval_eligible':False,'covered_from':None,'covered_until':None,
                 'proposed_covered_from':DAY,'proposed_covered_until':UNTIL,'review_status':'pending-owner-corpus-approval',
                 'sources':[{'snapshot_sha256':source['sha256'],'url':source['requested_url'],'locator':'PDF page(s) '+','.join(str(n) for n in sorted({r['page'] for r in fragment}))+'; '+identity+'; recorded body line boxes'}],
                 'source_fragments':fragment}
            groups.setdefault(node,[]).append(row)
    # Up to 120 short independent units, round robin by article. Avoid adding
    # a whole-article duplicate alongside its constituent clause texts.
    selected=[]
    for depth in range(max(map(len,groups.values()),default=0)):
        for family,rows in groups.items():
            if depth<len(rows):selected.append(rows[depth])
            if len(selected)==120:return selected,rejected
    return selected,rejected


def reference_candidates(units,bundle):
    nodes={n['id'] for n in bundle['nodes']};links=[]
    for unit in units:
        matches=list(re.finditer(r'\bArticle\s+(\d+[A-Z]*)(?:\s*\((\d+[A-Z]?)\))?',unit['text'],re.I))
        for match in matches:
            target='article/'+match[1].upper()
            if match[2]:target+='/clause/'+match[2].upper()
            if target not in nodes:continue
            identity='expanded-reference/'+digest(normalized_json([unit['id'],target,match.group()]))[:20]
            if any(r['id']==identity for r in links):continue
            links.append({'id':identity,'kind':'REFERS_TO','from_node':unit['node_id'],'to_node':target,'source_unit_id':unit['id'],
                          'literal_reference':match.group(),'verified':False,'proposed_covered_from':DAY,'proposed_covered_until':UNTIL,
                          'scope_note':'Literal reference only; no general constitutionality or legal-force inference','sources':unit['sources']})
    # Local clause references are proposed resolutions, explicitly flagged for
    # owner confirmation; trailing "of Article N" takes precedence over context.
    for unit in units:
        for match in re.finditer(r'\bclauses?\s*\((\d+[A-Z]?)\)(?:\s*(?:and|or|,)\s*\((\d+[A-Z]?)\))?',unit['text'],re.I):
            tail=unit['text'][match.end():match.end()+60]
            external=re.match(r'\s+of\s+Article\s+(\d+[A-Z]*)',tail,re.I)
            article='article/'+external[1].upper() if external else unit['article_family']
            for label in [x for x in match.groups() if x]:
                target=article+'/clause/'+label.upper()
                if target not in nodes or target==unit['node_id']:continue
                identity='expanded-reference/'+digest(normalized_json([unit['id'],target,match.group()]))[:20]
                if any(r['id']==identity for r in links):continue
                links.append({'id':identity,'kind':'REFERS_TO','from_node':unit['node_id'],'to_node':target,'source_unit_id':unit['id'],
                              'literal_reference':match.group(),'reference_resolution':'explicit other article' if external else 'proposed same-article clause context',
                              'requires_reference_resolution_review':not bool(external),'verified':False,'proposed_covered_from':DAY,'proposed_covered_until':UNTIL,
                              'scope_note':'Proposed literal-reference resolution, pending owner confirmation; no legal-force inference','sources':unit['sources']})
    return links


def questions(units,links):
    by_id={u['id']:u for u in units};families=sorted({u['article_family'] for u in units})
    # Whole article families, deterministic hash split fixed before any scores.
    ordered=sorted(families,key=lambda f:digest('expanded-family-v1'+f));dev=set(ordered[:max(5,len(ordered)//5)])
    assignments={f:'dev' if f in dev else 'test' for f in families};rows=[];seen=set()
    def add(kind,question,ids,link_ids=(),unknown=False,day=DAY,coverage_target=None):
        fs=sorted({by_id[i]['article_family'] for i in ids});split='dev' if fs and all(f in dev for f in fs) else 'test'
        if fs and any(f in dev for f in fs) and any(f not in dev for f in fs):return
        signature=(day,tuple(sorted(ids)),tuple(sorted(link_ids)),unknown,coverage_target)
        if signature in seen:return
        seen.add(signature);identity=f'expanded/{len(rows)+1:03d}'
        claims=[{'id':identity+f'/claim/{j+1}','text':by_id[i]['text'],'evidence':[i]} for j,i in enumerate(ids)]
        for j,lid in enumerate(link_ids):
            link=next(l for l in links if l['id']==lid);claims.append({'id':identity+f'/reference/{j+1}','text':'The source explicitly refers to '+link['literal_reference']+'.','evidence':[link['source_unit_id'],lid]})
        answer='No reviewed wording is certified outside the proposed edition-point coverage; abstain.' if unknown else '\n'.join(by_id[i]['node_id']+': '+by_id[i]['text'] for i in ids)
        if link_ids:answer+='\n'+'\n'.join(c['text'] for c in claims if '/reference/' in c['id'])
        rows.append({'id':identity,'dataset':'expanded-original','question':question,'as_of':day,'date_basis':'proposed primary-edition point; pending corpus/date review',
                     'gold_answer':answer,'gold_claims':claims,'required_evidence':list(ids),'gold_relations':list(link_ids),'primary_type':kind,
                     'secondary_tags':['edition-point','new-article-family'],'review_status':'pending-owner-gold-approval','legal_judgment':any(l.get('requires_reference_resolution_review',False) for l in links if l['id'] in link_ids),
                     'requires_abstention':unknown,'coverage_requirement':'new corpus must be separately approved','source_hashes':sorted({s['snapshot_sha256'] for i in ids for s in by_id[i]['sources']}),
                     'group':'expanded/'+('|'.join(fs) if fs else 'unsupported'),'article_families':fs,'coverage_target':coverage_target,'split':split,'evidence_signature':digest(normalized_json(signature))})
    def name(u):return u['node_id'].replace('article/','Article ').replace('/clause/',' clause ').replace('/',' subclause ')
    for u in units:add('lookup','As of 21 November 2025, quote the reviewed text of '+name(u)+', retaining its stated qualifications.',[u['id']])
    for link in links:
        source=by_id[link['source_unit_id']]
        targets=[u for u in units if u['node_id']==link['to_node'] or (link['to_node'].count('/')==1 and u['article_family']==link['to_node'])]
        for target in targets[:2]:
            if target['id']==source['id']:continue
            add('explicit-reference','Starting from '+name(source)+', follow its express '+link['literal_reference']+' reference and quote the available reviewed '+name(target)+' wording. Include the referring source wording and retain all qualifications.',[source['id'],target['id']],[link['id']])
    # Broad/disconnected questions deliberately need not fit a two-hop traversal.
    # All chosen excerpts are requested; no semantically unnecessary gold padding.
    for cohort in ('dev','test'):
        pool=[u for u in units if assignments[u['article_family']]==cohort]
        count=0
        for offset in range(len(pool)):
            selected=[pool[offset]]
            for candidate in pool[offset+1:]+pool[:offset]:
                if candidate['article_family'] not in {s['article_family'] for s in selected}:selected.append(candidate)
                if len(selected)==3:break
            if len(selected)<3:continue
            add('multi-provision','Quote the reviewed provisions '+', '.join(name(u) for u in selected)+' together as of 21 November 2025. Preserve each provision’s conditions and identify them separately; do not infer a conflict ruling.',[u['id'] for u in selected])
            count+=1
            if count >= (50 if cohort=='test' else 12):break
    # Out-of-coverage statements are corpus-policy gold, not fabricated old law.
    for number in ('9','10A','14','19A','25A','73','141','154','160','168'):
        add('unsupported','Give verified '+('Article '+number)+' wording as of 20 November 2025 using this edition-point corpus.',[],unknown=True,day='2025-11-20',coverage_target='article/'+number)
    return rows,assignments


def require_approval(corpus,gold,ledger):
    if not ledger or ledger.get('corpus_sha256')!=digest(normalized_json(corpus)) or ledger.get('gold_sha256')!=digest(normalized_json(gold)):
        raise ValueError('Separate owner corpus and gold approval required')
    if not ledger.get('reviewer') or not ledger.get('reviewed_at') or not ledger.get('corpus_approved') or not ledger.get('gold_approved'):
        raise ValueError('Actual owner review required; candidates remain unverified')
    return True


def prepare(root=Path('.')):
    bundle=json.loads((root/'data/processed/ingest/bundle.json').read_text());catalog=SourceCatalog(root)
    primary=catalog.by_url[PRIMARY]
    # Bind the exact primary bytes already accepted as provenance, never silently
    # select a newer download by URL.
    pinned=next(s for s in bundle['sources'] if s['requested_url']==PRIMARY)
    primary=catalog.require(pinned['sha256'],PRIMARY)
    xml=subprocess.check_output(['pdftotext','-f','29','-l','111','-bbox-layout',str(primary['path']),'-'],text=True)
    blocks=primary_blocks(xml);units,rejected=legal_units(blocks,bundle,primary);links=reference_candidates(units,bundle);gold,families=questions(units,links)
    corpus={'version':VERSION,'legacy_graph_sha256':bundle['bundle_sha256'],'proposed_date':DAY,'proposed_until':UNTIL,'verified':False,
            'scope':'new primary-edition-point excerpts; no earlier historical/current operational-force certification',
            'date_basis':{'locator':'PDF page 5, preface dated 21 November 2025; cover identifies coverage through 27th Amendment','meaning':'proposed demonstration-day text coverage, not legal commencement or operational-force certification'},
            'selection':{'maximum_units':120,'maximum_characters_per_unit':1100,'round_robin':'one source excerpt per article per round; no whole/constituent duplication'},
            'units':units,'relations':links,'exclusions':rejected,'primary_source':{k:primary[k] for k in ('requested_url','sha256','size_bytes')},
            'normalization':'frozen PDF body font bbox height 29–32; exclude smaller margins/footnotes/superscripts and headings; retain brackets and printed hyphens; preserve governing introductions where needed'}
    out=root/'data/processed/evaluation/expanded';out.mkdir(parents=True,exist_ok=True)
    for name,value in [('corpus-candidates.json',corpus),('gold-candidates.json',gold),('family-split.json',families)]:
        (out/name).write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n')
    return corpus,gold,families
