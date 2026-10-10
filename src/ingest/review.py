"""Apply the owner's hash-pinned approval and tier exclusions to fixed candidates."""
import hashlib
import json
import re

REVIEW_ID="owner-2026-10-10-scope-v1"
EDITION_END="2025-11-22"  # exclusive coverage cutoff of the sourced Nov 21 edition

def digest(text):return hashlib.sha256(text.encode()).hexdigest()
def normalized_json(value):return json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(",",":"))

def validate_review(candidates,review,catalog):
    if review["review_id"]!=REVIEW_ID:raise ValueError("Unknown review policy")
    approved={v["candidate_id"]:v for v in review["reviewed_candidates"]}
    actual={v["candidate_id"]:v for v in candidates["versions"]}
    if len(actual)!=len(candidates["versions"]) or set(actual)!=set(approved):
        raise ValueError("Reviewed candidate set changed")
    for key,v in actual.items():
        expected=approved[key]
        if digest(v["text"])!=expected["text_sha256"] or v["text_change_date"]!=expected["text_change_date"]:
            raise ValueError(f"Review does not approve modified text/date: {key}")
        if sorted(set(s["sha256"] for s in v["sources"]))!=expected["source_hashes"]:
            raise ValueError(f"Reviewed provenance changed: {key}")
        for source in v["sources"]:catalog.require(source["sha256"],source["requested_url"])
    expected={e["event_date"]:e for e in review["reviewed_schedule_events"]}
    if len(candidates["schedule_events"])!=len(expected):raise ValueError("Schedule event set changed")
    for event in candidates["schedule_events"]:
        pin=expected.get(event["event_date"])
        if not pin or hashlib.sha256(json.dumps(event["entries"],ensure_ascii=False,sort_keys=True).encode()).hexdigest()!=pin["entries_sha256"]:
            raise ValueError("Reviewed schedule text/date changed")
        if sorted(set(s["sha256"] for s in event["sources"]))!=pin["source_hashes"]:raise ValueError("Schedule provenance changed")
        for source in event["sources"]:catalog.require(source["sha256"],source["requested_url"])
    return actual

def sources_of(candidate):
    return [{"snapshot_sha256":s["sha256"],"url":s["requested_url"],"locator":s["locator"],"encoding":None} for s in candidate["sources"]]

def clause_text(text,label,next_label):
    match=re.search(r"\("+re.escape(label)+r"\).*?(?= \("+re.escape(next_label)+r"\))",text)
    if not match:raise ValueError(f"Missing/ambiguous reviewed clause {label}")
    return match.group().strip()

def reviewed_versions(candidates,review,catalog):
    by_id=validate_review(candidates,review,catalog)
    versions=[];relations=[]
    def candidate(article,date):return by_id[f"spike:article:{article}:{date}"]
    def add(node_id,date,end,text,tier,evidence,state="present",operation=None,details=None):
        if tier not in ("A","B"):raise ValueError("Tier C cannot be promoted")
        refs=sources_of(evidence)
        previous=next((v["id"] for v in reversed(versions) if v["node_id"]==node_id),None)
        identity=f"{node_id}/version/{date}/{digest(text+state)[:16]}/{tier}"
        version={"id":identity,"node_id":node_id,"text":text,"text_sha256":digest(text),
                 "representation":"owner-reviewed-derived-scope","tier":tier,
                 "verified":True,"eval_eligible":True,"review_id":review["review_id"],
                 "covered_from":date,"covered_until":end,"state":state,
                 "supersedes":previous,"sources":refs,
                 "operation":operation or evidence.get("operation"),
                 "details":{"timeline_kind":"amended-text; not operational legal-force certification",**(details or {})}}
        versions.append(version)
        return version
    # Around 2010 is a deliberately bounded before/on-amendment demonstration.
    # These are coverage limits, not invented legal commencement dates.
    for number in ("6","90"):
        prior=candidate(number,"1985-03-02" if number=="6" else "1985-11-09")
        after=candidate(number,"2010-04-19")
        add(f"article/{number}","2010-04-18","2010-04-19",prior["text"],"A",prior,
            operation="reviewed text immediately before 18th Amendment",
            details={"boundary_basis":"coverage limit, not 1985 operational certification","historical_candidate":prior["candidate_id"]})
        add(f"article/{number}","2010-04-19","2010-04-20",after["text"],"A",after,
            details={"boundary_basis":"18th Amendment start; demo coverage ends after amendment day"})
    dates=["2010-04-19","2011-01-01","2025-11-13"]
    for index,date in enumerate(dates):
        v=candidate("175",date)
        add("article/175/clause/1",date,dates[index+1] if index+1<len(dates) else EDITION_END,
            clause_text(v["text"],"1","2"),"A",v,
            details={"includes":"clause 1 and attached explanation","coverage_end_basis":"next sourced change or edition cutoff"})
    # Model only the proviso/explanation, not an approval of the 1985 base clause.
    proviso="article/175/clause/3/proviso"
    baseline=candidate("175","2011-01-01")
    add(proviso,"2015-01-06","2015-01-07","","B",baseline,"absent","pre-insertion scoped absence")
    for date,end in [("2015-01-07","2017-01-07"),("2017-01-07","2019-01-07")]:
        v=candidate("175",date)
        if "Provided that" not in v["text"]:raise ValueError("Reviewed proviso missing")
        text="Provided that"+v["text"].split("Provided that",1)[1]
        add(proviso,date,end,text,"B",v,details={"effective_date_basis":"23rd deemed effect" if date=="2017-01-07" else "21st commencement","sunset_boundary":"exclusive next day after final in-force day"})
    add(proviso,"2019-01-07",EDITION_END,"","B",candidate("175","2019-01-07"),"absent","sunset removes temporary proviso",{"coverage_end_basis":"official edition cutoff"})
    events=candidates["schedule_events"]
    event21,event23,expiry=events
    prefix="schedule/1/part/I/subpart/III/entry/"
    for number in range(6,10):
        node=prefix+str(number)
        add(node,"2015-01-06","2015-01-07","","B",event21,"absent","before new temporary insertion")
        first=add(node,"2015-01-07","2017-01-07",event21["entries"][number-6],"B",event21,operation=event21["operation"])
        if number in (6,7):
            second=add(node,"2017-01-07","2019-01-07",event23["entries"][number-6],"B",event23,operation=event23["operation"],details={"assent_on":"2017-03-30","deemed_effect_on":"2017-01-07"})
            add(node,"2019-01-07",EDITION_END,"","B",expiry,"absent",expiry["operation"])
            present=[first,second]
        else:
            add(node,"2017-01-07",EDITION_END,"","B",event23,"absent","21st entry expires; not reinserted by 23rd")
            present=[first]
        for v in present:
            relations.append({"id":f"exempts/{v['id']}","kind":"EXEMPTS","from_node":node,"to_node":"article/8",
                              "covered_from":v["covered_from"],"covered_until":v["covered_until"],
                              "version_id":v["id"],"verified":True,"review_id":review["review_id"],"tier":"B",
                              "scope":{"target_clauses":["1","2"],"via":"8(3)(b)","qualification":v["text"],"is_general_constitutionality_reasoning":False},"sources":v["sources"]})
            relations.append({"id":f"refers-to/{v['id']}","kind":"REFERS_TO","from_node":proviso,"to_node":node,
                              "covered_from":v["covered_from"],"covered_until":v["covered_until"],"version_id":v["id"],
                              "verified":True,"review_id":review["review_id"],"tier":"B",
                              "scope":{"qualifier":"only persons and trials described in the contemporaneous Article 175(3) proviso","evidence_version_id":next(p["id"] for p in versions if p["node_id"]==proviso and p["covered_from"]==v["covered_from"])},"sources":v["sources"]})
    return versions,relations
