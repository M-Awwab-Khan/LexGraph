"""Author review candidates from accepted A/B evidence; never self-approve gold."""
from src.ingest.review import digest,normalized_json
P='article/175/clause/3/proviso'
C='article/175/clause/1'
E='schedule/1/part/I/subpart/III/entry/'
def candidates(bundle):
    rows=[]
    def add(kind,day,question,answer,nodes,group='temporary-chain',abstain=False):
        evidence=[];sources=set()
        for node in nodes:
            vs=[v for v in bundle['versions'] if v['node_id']==node and v['verified'] and v['covered_from']<=day<v['covered_until']]
            if len(vs)!=1:raise ValueError('Missing approved evidence: '+node+' '+day)
            evidence.append(vs[0]['id']);sources.update(s['snapshot_sha256'] for s in vs[0]['sources'])
        identity=f'original/{len(rows)+1:03d}'
        relations=[r['id'] for r in bundle['relations'] if ('exempt' in question.lower() or 'article 8' in question.lower()) and r['kind']=='EXEMPTS' and r['from_node'] in nodes and r['covered_from']<=day<r['covered_until']]
        rows.append({'id':identity,'dataset':'original','source_row_id':None,'question':question,'gold_answer':answer,'context':None,'original_fields':None,'primary_type':kind,'secondary_tags':['temporal','boundary'] if kind=='temporal' else ['temporal','qualified-exemption'],'as_of':day,'date_basis':'proposed query date within reviewed amended-text scope' if not abstain else 'explicit out-of-approved-coverage abstention test','gold_claims':[] if abstain else [{'id':identity+'/claim/1','text':answer,'evidence':evidence+relations}],'required_evidence':evidence,'gold_relations':relations,'review_status':'pending-owner-gold-approval','legal_judgment':False,'requires_abstention':abstain,'coverage_requirement':'abstention' if abstain else 'approved amended-text evidence only','source_hashes':sorted(sources),'split':None,'group':'original/'+group,'rationale':'Test a sourced textual fact or explicit qualified relation; no general constitutionality or operational-force judgment.'})
    add('temporal','2010-04-18','Does the reviewed Article 6 text include collaboration on 18 April 2010?','No; the pre-change wording does not include collaboration.',['article/6'],'article6')
    add('temporal','2010-04-19','Does the reviewed Article 6 text include collaboration on 19 April 2010?','Yes; collaboration is included in the post-change text.',['article/6'],'article6')
    add('temporal','2010-04-18','Under the reviewed Article 90 text on 18 April 2010, in whom is federal executive authority vested?','It is vested in the President under the reviewed predecessor text.',['article/90'],'article90')
    add('temporal','2010-04-19','Under the reviewed Article 90 text on 19 April 2010, through whom is federal executive authority exercised?','It is exercised in the name of the President by the Federal Government, consisting of the Prime Minister and Federal Ministers.',['article/90'],'article90')
    add('temporal','2015-01-06','Is the temporary Article 175(3) proviso present in the reviewed text on 6 January 2015?','No; the reviewed scoped proviso state is absent.',['article/175/clause/3/proviso'])
    add('temporal','2015-01-07','Which First Schedule entry numbers does the newly inserted Article 175(3) proviso refer to on 7 January 2015?','It refers to entries 6, 7, 8 and 9 of sub-part III of Part I of the First Schedule.',[P])
    add('temporal','2017-01-06','Which entry numbers does the reviewed Article 175(3) proviso refer to on 6 January 2017?','It refers to entries 6, 7, 8 and 9.',[P])
    add('temporal','2017-01-07','Which entry numbers does the retroactively re-enacted Article 175(3) proviso refer to as of 7 January 2017?','The reviewed 2017 wording refers to entries 6 and 7, rather than entries 6 through 9.',[P])
    add('temporal','2019-01-06','Is the reviewed temporary Article 175(3) proviso still present on 6 January 2019?','Yes; this is the last covered day of the temporary 2017 wording.',[P])
    add('temporal','2019-01-07','Is the reviewed temporary Article 175(3) proviso present on 7 January 2019?','No; the temporary proviso is absent after the reviewed sunset boundary.',[P])
    add('temporal','2017-01-06','What is temporary First Schedule entry 8 on 6 January 2017?','It identifies the Pakistan Navy Ordinance, 1961.',[E+'8'])
    add('temporal','2017-01-07','Does temporary First Schedule entry 8 remain present in the reviewed subset on 7 January 2017?','No; entry 8 expires and is not one of the re-enacted 2017 entries.',[E+'8'])
    add('temporal','2010-12-31','Does Article 175(1)’s reviewed explanation on 31 December 2010 use the context qualification introduced in 2011?','No; the 2010 explanation includes the High Court for the Islamabad Capital Territory without that context qualification.',[C],'article1751')
    add('temporal','2011-01-01','What context qualification appears in the reviewed Article 175(1) explanation on 1 January 2011?','The explanation applies unless the context otherwise requires, and includes Islamabad High Court.',[C],'article1751')
    add('temporal','2025-11-12','Does the reviewed Article 175(1) text name a Federal Constitutional Court on 12 November 2025?','No; that court name has not yet been inserted in this reviewed text.',[C],'article1751')
    add('temporal','2025-11-13','Does the reviewed Article 175(1) text name a Federal Constitutional Court on 13 November 2025?','Yes; the Federal Constitutional Court is named in the reviewed clause.',[C],'article1751')
    for day,q,group in [('1973-08-14','Give a verified Article 6 answer for 14 August 1973.','article6'),('1985-03-02','Give a verified Article 90 answer for 2 March 1985.','article90'),('2010-04-19','Give a verified answer based on Article 8’s complete wording on 19 April 2010.','article8'),('2026-10-11','Give the currently verified Article 175(1) wording as of 11 October 2026.','article1751')]:
        add('temporal',day,q,'The requested verified wording is outside the approved coverage; abstain rather than extrapolate.',[],group,True)
    # Fifteen multi-hop candidates couple proviso, entries and independent clause.
    combos=[
    ('2015-01-07','Which four temporary entries are connected to the Article 175 proviso, and what person qualification limits that proviso?','Entries 6–9 are connected. The proviso concerns persons who claim or are known to belong to a terrorist group or organization using the name of religion or a sect.',[P,E+'6',E+'7',E+'8',E+'9']),
    ('2016-06-01','How do 2016 entry 7 and the contemporary Article 175 proviso connect?','Entry 7 identifies the Pakistan Air Force Act, 1953; the proviso refers to that entry subject to its stated person and trial qualifications.',[P,E+'7']),
    ('2017-01-07','How do 2017 entry 7 and the contemporary Article 175 proviso connect?','Entry 7 identifies a qualified Anti-Terrorism Act reference; the proviso refers to entry 7 subject to the stated person and trial qualifications.',[P,E+'7']),
    ('2018-06-01','Which law in entry 6 is linked by the Article 175 proviso in 2018?','The linked entry 6 identifies the Pakistan Army Act, 1952.',[P,E+'6']),
    ('2019-01-07','Do either the temporary proviso or temporary entries 6 and 7 remain present in the reviewed text after the 2019 sunset?','No; the proviso and both temporary entries are absent.',[P,E+'6',E+'7']),
    ('2017-01-07','Does the 2017 proviso refer to expired entries 8 and 9?','No; its references are entries 6 and 7, while entries 8 and 9 are absent.',[P,E+'8',E+'9']),
    ('2016-01-07','Which law is entry 8, and does the contemporary proviso include that entry?','Entry 8 identifies the Pakistan Navy Ordinance, 1961; the contemporary proviso includes entry 8.',[P,E+'8']),
    ('2016-01-07','Which law is entry 9, and does the contemporary proviso include that entry?','Entry 9 identifies the Protection of Pakistan Act, 2014; the contemporary proviso includes entry 9.',[P,E+'9']),
    ('2015-01-07','Does the temporary proviso replace the reviewed clause 1 list of courts?','No; the clause 1 court-list text and clause 3 proviso are independently modeled. Clause 1 includes the High Court for the Islamabad Capital Territory.',[P,C]),
    ('2017-01-07','Does the re-enacted proviso insert the Federal Constitutional Court into the reviewed clause 1 court list?','No; the reviewed clause 1 text at this date does not name that court, while the proviso is present separately.',[P,C]),
    ('2025-11-13','Can the Federal Constitutional Court insertion be shown together with the absence of the temporary proviso?','Yes; the reviewed clause 1 names the court and the scoped proviso state is absent.',[P,C]),
    ('2018-01-07','Does every trial under the law in entry 6 automatically satisfy the proviso’s stated person qualification?','The entry reference alone is insufficient: the proviso also states the person and trial qualifications. This answer describes the textual qualification, not a judgment on any trial.',[P,E+'6']),
    ('2015-01-07','Which target clauses do the reviewed exemption links for temporary entries 6 and 7 identify?','Both reviewed exemption links target Article 8(1) and Article 8(2), with each entry’s own wording preserved.',[E+'6',E+'7']),
    ('2017-01-07','How does the 2017 proviso’s sect explanation limit its group reference?','The explanation treats sect as a sect of religion and excludes the stated regulated religious or political parties; the entries alone do not state this proviso qualification.',[P,E+'7']),
    ('2019-01-07','Can the reviewed 2017 temporary exemption links still be used after the sunset?','No; the entries are absent and their reviewed temporary exemption links have ended.',[E+'6',E+'7'])]
    for day,q,a,nodes in combos:add('multi-hop',day,q,a,nodes)
    schedules=[
    ('2015-01-07','Which law does temporary entry 6 identify in 2015?','The Pakistan Army Act, 1952.',[E+'6']),
    ('2017-01-07','Which law does temporary entry 6 identify in 2017?','The Pakistan Army Act, 1952.',[E+'6']),
    ('2015-01-07','Which law does temporary entry 7 identify in 2015?','The Pakistan Air Force Act, 1953.',[E+'7']),
    ('2017-01-07','Which law does temporary entry 7 identify in 2017?','The Anti-Terrorism Act, 1997, with the qualification stated in the entry.',[E+'7']),
    ('2015-01-07','Which law does temporary entry 8 identify in 2015?','The Pakistan Navy Ordinance, 1961.',[E+'8']),
    ('2017-01-07','Is temporary entry 8 present in 2017?','No; its reviewed state is absent.',[E+'8']),
    ('2015-01-07','Which law does temporary entry 9 identify in 2015?','The Protection of Pakistan Act, 2014.',[E+'9']),
    ('2017-01-07','Is temporary entry 9 present in 2017?','No; its reviewed state is absent.',[E+'9']),
    ('2017-01-07','What limits the Anti-Terrorism Act reference in temporary entry 7?','The entry limits the reference to sub-clause (iv) of clause (d) of sub-section (1) of section 2 of the Pakistan Army Act, as added by the stated 2017 Army amendment.',[E+'7']),
    ('2019-01-07','Is temporary entry 6 present after the 2019 sunset?','No; its reviewed state is absent.',[E+'6']),
    ('2019-01-07','Is temporary entry 7 present after the 2019 sunset?','No; its reviewed state is absent.',[E+'7']),
    ('2015-01-07','Which Article 8 clauses do the temporary entry 6 exemption links target?','The reviewed links target clauses 1 and 2 of Article 8.',[E+'6']),
    ('2017-01-07','Is temporary entry 7 a blanket reviewed exemption for every provision of the Anti-Terrorism Act?','No; its reviewed link preserves the entry’s explicit qualification rather than treating the whole Act as exempt.',[E+'7']),
    ('2017-01-07','Were entries 8 and 9 reinserted alongside entry 6 in the reviewed 2017 subset?','No; entry 6 is present but entries 8 and 9 are absent.',[E+'6',E+'8',E+'9']),
    ('2016-06-01','How many temporary entries numbered 6–9 are present in the reviewed 2016 subset?','Four temporary entries are present.',[E+'6',E+'7',E+'8',E+'9'])]
    for day,q,a,nodes in schedules:add('schedule-exemption',day,q,a,nodes)
    if len(rows)!=50:raise ValueError('Original stratum count changed')
    return rows
