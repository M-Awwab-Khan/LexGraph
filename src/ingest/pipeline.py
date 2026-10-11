"""Build a deterministic, provenance-bearing ingestion bundle; no model calls."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from .sources import SourceCatalog,SourceError
from .parser import ARTICLE_PAGE,parse_article_page,parse_schedule,parse_document,display_text,provenance
from .review import reviewed_versions,sources_of,digest,normalized_json

PIPELINE_VERSION="001.2"

def validate_bundle(bundle,approved=None):
    nodes={n["id"]:n for n in bundle["nodes"]}
    if len(nodes)!=len(bundle["nodes"]):raise ValueError("Duplicate node identity")
    versions={v["id"]:v for v in bundle["versions"]}
    if len(versions)!=len(bundle["versions"]):raise ValueError("Duplicate version identity")
    for node in nodes.values():
        if node["kind"]=="CaseLaw":raise ValueError("Case law is out of scope")
        seen={node["id"]};parent=node.get("parent")
        while parent:
            if parent not in nodes:raise ValueError(f"Dangling parent {parent}")
            if parent in seen:raise ValueError("Hierarchy cycle")
            seen.add(parent);parent=nodes[parent].get("parent")
    groups={}
    from datetime import date
    hashes={s["sha256"] for s in bundle["sources"]}
    for v in versions.values():
        if v["node_id"] not in nodes:raise ValueError("Version references absent node")
        if digest(v["text"])!=v["text_sha256"]:raise ValueError("Text hash mismatch")
        if not v["sources"] or any(s["snapshot_sha256"] not in hashes or not s.get("locator") for s in v["sources"]):raise ValueError("Missing version provenance")
        if v["tier"]=="C" and (v["verified"] or v["eval_eligible"]):raise ValueError("Tier C cannot be verified/evaluated")
        if v["eval_eligible"] and not v["verified"]:raise ValueError("Unverified eval evidence")
        if v["verified"]:
            if v["review_id"]!=bundle["review"]["review_id"] or v["tier"] not in ("A","B"):raise ValueError("Unreviewed promotion")
            start=date.fromisoformat(v["covered_from"]);end=date.fromisoformat(v["covered_until"])
            if start>=end:raise ValueError("Invalid coverage range")
            groups.setdefault(v["node_id"],[]).append(v)
        elif v["covered_from"] or v["covered_until"]:raise ValueError("Unreviewed temporal coverage")
        previous=v.get("supersedes")
        if previous:
            if previous not in versions or versions[previous]["node_id"]!=v["node_id"]:raise ValueError("Invalid predecessor")
            seen={v["id"]}
            while previous:
                if previous in seen:raise ValueError("Version predecessor cycle")
                seen.add(previous);previous=versions[previous].get("supersedes")
    for node,items in groups.items():
        items.sort(key=lambda v:v["covered_from"])
        for previous,current in zip(items,items[1:]):
            if previous["covered_until"]>current["covered_from"]:raise ValueError("Overlapping approved windows")
            if current["supersedes"]!=previous["id"]:raise ValueError("Missing chronological predecessor")
    for relation in bundle["relations"]:
        if relation["from_node"] not in nodes or relation["to_node"] not in nodes:raise ValueError("Dangling relation endpoint")
        if relation["version_id"] not in versions:raise ValueError("Dangling relation evidence")
        v=versions[relation["version_id"]]
        if relation["verified"] and not v["verified"]:raise ValueError("Unverified relation evidence")
        if relation["covered_from"]!=v["covered_from"] or relation["covered_until"]!=v["covered_until"]:raise ValueError("Relation coverage mismatch")
        if relation["kind"]=="EXEMPTS" and relation["scope"]["target_clauses"]!=["1","2"]:raise ValueError("Exemption scope changed")
    instruments={i["id"]:i for i in bundle["instruments"]}
    for i in instruments.values():
        if i["kind"]!="enacted-amendment" or not i["effective_on"]:raise ValueError("Undated or proposed instrument")
        date.fromisoformat(i["effective_on"])
        if any(s["snapshot_sha256"] not in hashes for s in i["sources"]):raise ValueError("Missing instrument source")
    for op in bundle["operations"]:
        if op["instrument"] not in instruments or op["effective_on"]!=instruments[op["instrument"]]["effective_on"]:raise ValueError("Undated amendment operation")
        if any(target not in nodes for target in op["target_nodes"]):raise ValueError("Missing amendment target")
        if not op["amending_text"] or not op["sources"]:raise ValueError("Missing amending text/provenance")
    events={e["version_id"]:e for e in bundle["change_events"]}
    if len(events)!=len(bundle["change_events"]) or set(events)!={v["id"] for v in versions.values() if v["verified"]}:raise ValueError("Incomplete change event coverage")
    for identity,event in events.items():
        v=versions[identity]
        if event["on"]!=v["covered_from"] or event["review_id"]!=v["review_id"]:raise ValueError("Change boundary/review mismatch")
        if event["kind"]!="coverage-baseline":
            instrument=instruments.get(event["instrument"])
            field="sunset_exclusive" if event["kind"]=="expiry" else "effective_on"
            if not instrument or instrument[field]!=event["on"]:raise ValueError("Unsourced change event date")
        elif v["supersedes"]:raise ValueError("Non-earliest baseline")
    acquisitions={(s["sha256"],s["requested_url"]) for s in bundle["sources"]}
    for collection in (bundle["nodes"],bundle["versions"],bundle["relations"],bundle["operations"],bundle["instruments"],bundle["change_events"]):
        for record in collection:
            if not record.get("sources"):raise ValueError("Missing record provenance")
            for source in record["sources"]:
                if (source["snapshot_sha256"],source["url"]) not in acquisitions or not source.get("locator"):
                    raise ValueError("Source URL/hash/locator mismatch")
    if approved is None:
        root=Path(__file__).resolve().parents[2]
        candidates=json.loads((root/"data/processed/spike/candidates.json").read_text())
        review=json.loads((root/"docs/reviews/owner-2026-10-10.json").read_text())
        if bundle["review"]!=review:raise ValueError("Local signed review differs")
        approved,_=reviewed_versions(candidates,review,SourceCatalog(root))
    actual={v["id"]:v for v in bundle["versions"] if v["verified"]}
    if actual!={v["id"]:v for v in approved}:raise ValueError("Verified scope differs from approved derivation")
    return True

def build(root=Path(".")):
    root=Path(root)
    inventory=json.loads((root/"docs/source-inventory.json").read_text())
    review=json.loads((root/"docs/reviews/owner-2026-10-10.json").read_text())
    candidates=json.loads((root/"data/processed/spike/candidates.json").read_text())
    catalog=SourceCatalog(root);frozen=catalog.frozen(inventory)
    reviewed,relations=reviewed_versions(candidates,review,catalog)
    from .replay import replay
    replay_report=replay(candidates,catalog,frozen)
    nodes={};displays=[];identifiers=[];discrepancies=[]
    def merge(node):
        existing=nodes.get(node["id"])
        if existing:
            if existing["parent"]!=node["parent"] or existing["kind"]!=node["kind"]:raise ValueError(f"Conflicting hierarchy {node['id']}")
            existing["sources"]+=node["sources"]
            if existing["label"]!=node["label"]:discrepancies.append({"type":"heading-variant","node_id":node["id"],"labels":[existing["label"],node["label"]]})
        else:nodes[node["id"]]=node
    for row in frozen:
        url=row["requested_url"]
        if ARTICLE_PAGE.search(url):
            soup,encoding=catalog.soup(row)
            parsed,texts,ids=parse_article_page(soup,row,encoding)
            for node in parsed:merge(node)
            displays+=texts;identifiers+=ids
        elif re.search(r"/(preamble|annex(?:_objres)?)\.html$",url):
            soup,encoding=catalog.soup(row)
            parsed,texts=parse_document(soup,row,encoding)
            for node in parsed:merge(node)
            for d in texts:
                existing=next((x for x in displays if x["node_id"]==d["node_id"] and x["text"]==d["text"]),None)
                if existing:existing["sources"]+=d["sources"]
                else:displays.append(d)
        elif re.search(r"/schedules/schedule[1-7](?:_18amendment_delete)?\.html$",url):
            soup,encoding=catalog.soup(row)
            parsed,texts=parse_schedule(soup,row,encoding)
            for node in parsed:merge(node)
            displays+=texts
            h2=soup.find("h2");markup=str(soup);start=markup.index(str(h2))
            tail=markup[start:];stop=re.search(r"<h3>Notes</h3>",tail)
            if stop:tail=tail[:stop.start()]
            from bs4 import BeautifulSoup
            displays.append({"node_id":parsed[0]["id"],"text":display_text(BeautifulSoup(tail,"html.parser")),"representation":"publisher-display","state":parsed[0].get("status","displayed"),"sources":[provenance(row,"schedule main body before Notes",encoding)]})
    expected={i for page in inventory["article_inventory"] for i in page["display_identifiers"]}
    if not expected.issubset(identifiers) or len(identifiers)!=len(set(identifiers)):raise ValueError("Current article inventory mismatch")
    from .reconcile import reconcile,PRIMARY,classify_sources
    primary=next(r for r in frozen if r["requested_url"]==PRIMARY)
    additions,reconciliation=reconcile(nodes,primary,expected)
    for node in additions:
        merge(node)
        displays.append({"node_id":node["id"],"text":node["label"],"representation":"primary-contents-status-display","state":node["status"],"sources":node["sources"]})
    discrepancies.extend({"type":r["classification"],"node_id":"article/"+r["article"],"resolution":r["resolution"]} for r in reconciliation["articles"] if r["classification"]!="present-in-both")
    for v in reviewed:
        if v["node_id"] not in nodes:
            parent=v["node_id"].rsplit("/",2)[0] if "/entry/" in v["node_id"] else "article/175/clause/3"
            if parent not in nodes:raise ValueError(f"Missing reviewed parent {parent}")
            merge({"id":v["node_id"],"kind":"ScheduleEntry" if "/entry/" in v["node_id"] else "Clause","label":v["node_id"].rsplit("/",1)[1],"parent":parent,"sources":v["sources"]})
    versions=[]
    for d in displays:
        versions.append({**d,"id":f"{d['node_id']}/display/{digest(d['text'])[:16]}","text_sha256":digest(d["text"]),"tier":"U","verified":False,"eval_eligible":False,"review_id":None,"covered_from":None,"covered_until":None,"supersedes":None,"operation":None,"details":{"validity":"unknown; acquisition is not legal-currentness verification"}})
    # Preserve original historical candidates, explicitly quarantined even after
    # owner approval; only independently derived A/B scope becomes evidence.
    previous={}
    for c in candidates["versions"]:
        node_id="article/"+c["article"]
        identity=node_id+"/context/"+c["text_change_date"]+"/"+digest(c["text"])[:16]
        versions.append({"id":identity,"node_id":node_id,"text":c["text"],"text_sha256":digest(c["text"]),"representation":c["representation"],"state":"context","tier":"C","verified":False,"eval_eligible":False,"review_id":None,"covered_from":None,"covered_until":None,"supersedes":previous.get(node_id),"sources":sources_of(c),"operation":c["operation"],"details":{"text_change_date":c["text_change_date"],"limitations":c["limitations"],"owner_policy":"context only; no temporal extrapolation"}})
        previous[node_id]=identity
    versions+=reviewed
    discrepancies += [{"type":"clause-extraction-stopped","node_id":n["id"],"error":n["clause_parse_error"]} for n in nodes.values() if n.get("clause_parse_error")]
    discrepancies += [{"type":"schedule-entry-quarantined","node_id":n["id"],"ambiguous_paths":n["entry_parse_errors"],"resolution":"retain whole unverified Schedule display; no invented renumbering"} for n in nodes.values() if n.get("entry_parse_errors")]
    discrepancies+=inventory["failures"]
    discrepancies.extend([{"type":"currency-unverified","scope":"all publisher displays","resolution":"retain without dated validity or eval eligibility"},
                          {"type":"source-conflicts","scope":"spike discrepancies","resolution":"owner approved pinned wording/dates for scoped A/B; C remains context"},
                          {"type":"incomplete-coverage","scope":"operational legal force, whole Schedule history, full current primary text","resolution":"excluded; do not extrapolate"}])
    # Exact amending excerpts from acquired HTML sections, plus explicitly reviewed
    # scan transcriptions for temporary provisions. No new law is generated.
    operations=[]
    for suffix,sections in [("18amendment.html",[4,28,66]),("19amendment.html",[3])]:
        row=next(r for r in frozen if r["requested_url"].endswith("/"+suffix))
        soup,encoding=catalog.soup(row)
        for number in sections:
            b=next((b for b in soup.find_all("b") if b.get_text(strip=True)==str(number)+"."),None)
            if b is None:raise SourceError(f"Required amendment section missing: {suffix} #{number}")
            operations.append({"id":f"amendment/{suffix.split('amendment')[0]}/section/{number}","instrument":suffix.split("amendment")[0],"section":str(number),"amending_text":display_text(b.find_parent("tr")),"sources":[provenance(row,f"section {number}",encoding)]})
    for v in reviewed:
        if v["tier"]=="B" and v["state"]=="present":
            operations.append({"id":"operation/"+v["id"],"instrument":"21" if v["covered_from"]=="2015-01-07" else "23","section":"2" if "/proviso" in v["node_id"] else "3","amending_text":v["text"],"representation":"owner-reviewed insertion text; source scan transcription","sources":v["sources"]})
    import subprocess
    row27=next(r for r in frozen if r["requested_url"]=="https://www.na.gov.pk/uploads/documents/691ec19a6a212_270.pdf")
    pdf_text=subprocess.run(["pdftotext","-layout",str(row27["path"]),"-"],capture_output=True,text=True,check=True).stdout
    m=re.search(r"19\. Amendment of Article 175.*?(?=\n\s*20\.)",pdf_text,re.S)
    if not m:raise SourceError("Required 27th Amendment section 19 missing")
    operations.append({"id":"amendment/27/section/19","instrument":"27","section":"19","amending_text":m.group().strip(),"representation":"source PDF text extraction; OCR retained; not approved legal transcription","sources":[provenance(row27,"section 19, source PDF page 3",None)]})
    # Dates are sourced assertions, never copied from acquisition timestamps.
    instruments=[]
    for number,assent,effective,publication,sunset,url in [
        ("18","2010-04-19","2010-04-19",None,None,"https://www.pakistani.org/pakistan/constitution/amendments/18amendment.html"),
        ("19","2011-01-01","2011-01-01",None,None,"https://www.pakistani.org/pakistan/constitution/amendments/19amendment.html"),
        ("21","2015-01-07","2015-01-07","2015-01-08","2017-01-07","https://www.na.gov.pk/uploads/documents/1420800195_264.pdf"),
        ("23","2017-03-30","2017-01-07","2017-04-03","2019-01-07","https://www.na.gov.pk/uploads/documents/1491460727_515.pdf"),
        ("27","2025-11-13","2025-11-13","2025-11-13",None,"https://www.na.gov.pk/uploads/documents/691ec19a6a212_270.pdf")]:
        source=next(r for r in frozen if r["requested_url"]==url)
        instruments.append({"id":number,"kind":"enacted-amendment","assent_on":assent,"effective_on":effective,"published_on":publication,"sunset_exclusive":sunset,"sources":[provenance(source,"assent heading/Gazette header; section 1 commencement; expiry corroborated by approved reconstruction and official consolidation",None)],"date_semantics":{"effective_on":"deemed retrospective effect" if number=="23" else "at-once commencement","sunset_exclusive":"first day outside final in-force day; not assent plus two years" if sunset else None},"review_id":review["review_id"]})
    # The graph uses foreign keys for CONTAINS/HAS_VERSION/SUPERSEDES and explicit
    # target links for AMENDS. These assertions are separate from text versions.
    target_map={"amendment/18/section/4":["article/6"],"amendment/18/section/28":["article/90"],"amendment/18/section/66":["article/175/clause/1"],"amendment/19/section/3":["article/175/clause/1"],"amendment/27/section/19":["article/175/clause/1"]}
    for operation in operations:
        operation["target_nodes"]=target_map.get(operation["id"],[operation["id"].removeprefix("operation/").split("/version/")[0]])
        operation["effective_on"]=next(i["effective_on"] for i in instruments if i["id"]==operation["instrument"])
    changes=[]
    for v in reviewed:
        day=v["covered_from"];instrument=None;kind="coverage-baseline"
        if v["tier"]=="A" and day!="2010-04-18":
            instrument={"2010-04-19":"18","2011-01-01":"19","2025-11-13":"27"}[day];kind="amendment"
        elif v["tier"]=="B" and day!="2015-01-06":
            if day=="2015-01-07":instrument="21";kind="amendment"
            elif day=="2017-01-07":instrument="21" if v["state"]=="absent" else "23";kind="expiry" if v["state"]=="absent" else "amendment"
            elif day=="2019-01-07":instrument="23";kind="expiry"
        changes.append({"id":"change/"+v["id"],"version_id":v["id"],"on":day,"kind":kind,"instrument":instrument,"sources":v["sources"],"review_id":v["review_id"],"meaning":"reviewed amended-text boundary; coverage-baseline is not a legal commencement"})
    source_rows=[]
    for row in frozen:
        source_rows.append({k:row.get(k) for k in ["requested_url","resolved_url","retrieved_at","sha256","size_bytes","content_type","status"]})
    bundle={"pipeline_version":PIPELINE_VERSION,"review":review,"sources":source_rows,
            "nodes":sorted(nodes.values(),key=lambda n:n["id"]),"versions":sorted(versions,key=lambda v:v["id"]),
            "relations":sorted(relations,key=lambda r:r["id"]),"operations":operations,"instruments":instruments,
            "coverage":{"timeline_kind":"amended text only","A_article_6_90":{"from":"2010-04-18","until":"2010-04-20","boundary_basis":"demonstration coverage limits, not legal commencement"},"A_article_175_1":{"from":"2010-04-19","until":"2025-11-22"},"B_temporary_chain":{"from":"2015-01-06","until":"2025-11-22"},"C":{"verified":False,"eval_eligible":False},"current_displays":{"verified":False,"eval_eligible":False}},
            "change_events":changes,"operation_replay":replay_report,"source_classification":classify_sources(frozen,catalog,{i["id"] for i in instruments}),"reconciliation":reconciliation,"discrepancies":discrepancies,"article_count":reconciliation["primary_article_count"]}
    validate_bundle(bundle,reviewed)
    bundle["bundle_sha256"]=digest(normalized_json(bundle))
    return bundle

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--root",type=Path,default=Path("."));ap.add_argument("--output",type=Path,default=Path("data/processed/ingest/bundle.json"));args=ap.parse_args()
    bundle=build(args.root);args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(bundle,indent=2,ensure_ascii=False)+"\n")
    print(json.dumps({"bundle_sha256":bundle["bundle_sha256"],"articles":bundle["article_count"],"nodes":len(bundle["nodes"]),"versions":len(bundle["versions"]),"approved_versions":sum(v["verified"] for v in bundle["versions"]),"relations":len(bundle["relations"]),"discrepancies":len(bundle["discrepancies"])}))

if __name__=="__main__":main()
