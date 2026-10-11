"""Independent primary-edition identity reconciliation; never legal verification."""
import re
import subprocess
from .parser import provenance
PRIMARY="https://www.na.gov.pk/uploads/documents/6926e060076ed_467.pdf"
def roman(value):
    values={"I":1,"V":5,"X":10,"L":50,"C":100}
    result=0;previous=0
    for letter in reversed(value):
        current=values[letter];result+=-current if current<previous else current;previous=max(previous,current)
    return result

def primary_inventory(row):
    text=subprocess.run(["pdftotext","-layout",str(row["path"]),"-"],capture_output=True,text=True,check=True).stdout
    part=None;chapter=None;articles={}
    for page,body in enumerate(text.split("\f"),1):
        if not re.search(r"^\s*ARTICLES\s+PAGES",body,re.M):continue
        for line in body.splitlines():
            pm=re.search(r"\bPART ([IVX]+)\b",line)
            cm=re.search(r"\bCHAPTER (\d+[A-Z]*)",line)
            if pm:part=str(roman(pm.group(1)));chapter=None
            if cm:chapter=cm.group(1)
            am=re.match(r"^\s*(\d+[A-Z]*)\.\s+(.+)",line)
            if not am:continue
            number,title=am.groups()
            if number in articles:raise ValueError("Duplicate primary contents identity")
            if part is None:raise ValueError("Missing primary parent")
            parent=f"part/{part}"+(f"/chapter/{chapter}" if chapter else "")
            articles[number]={"id":number,"title":title.strip(),"parent":parent,"inactive_display":bool(re.search(r"omitted|repealed|cease to",title,re.I)),"source":provenance(row,f"PDF page {page}, contents Article {number}",None)}
    if not articles:raise ValueError("Primary contents extraction empty")
    return articles,text

def reconcile(nodes,primary_row,original_ids):
    primary,text=primary_inventory(primary_row)
    html={n["id"].split("/")[1]:n for n in nodes.values() if n["kind"]=="Article"}
    if set(html)-set(primary):raise ValueError("Publisher-only article requires reconciliation")
    additions=[];records=[]
    for number,item in primary.items():
        publisher=html.get(number)
        if publisher and publisher["parent"]!=item["parent"]:raise ValueError(f"Primary parent conflict: {number}")
        if publisher:
            classification="present-in-both"
            if number not in original_ids:classification="multi-letter-discovery-gap"
        else:
            if not item["inactive_display"]:raise ValueError(f"Missing active primary provision: {number}")
            classification="primary-inactive-not-displayed-in-HTML"
            additions.append({"id":"article/"+number,"kind":"Article","label":item["title"],"parent":item["parent"],"status":"inactive-primary-display","sources":[item["source"]]})
        records.append({"article":number,"classification":classification,"primary_source":item["source"],"publisher_sources":publisher["sources"] if publisher else [],"primary_inactive_display":item["inactive_display"],"wording_verified":False,"resolution":"identity reconciliation only; current wording remains unverified"})
    return additions,{"primary_article_count":len(primary),"publisher_article_count":len(html),"original_discovery_count":len(original_ids),"articles":records,"schedule_status":{"1-5":"displayed in primary edition","6-7":"omitted; primary printed page 229, section 102 of 18th Amendment"},"verification":"structural identity reconciliation; not full legal wording certification"}

def classify_sources(rows,catalog,enacted):
    result=[]
    for row in rows:
        url=row["requested_url"];kind="reference";status="not-applicable"
        if "/amendments/" in url:
            kind="amendment-document";status="unknown"
            number=re.search(r"/(\d+)amendment\.html$",url)
            if number and number.group(1) in enacted:status="enacted-in-approved-scope"
            if number and number.group(1) in {"9","11","15"}:status="proposal-unverified-context"
        elif "/orders/" in url:kind="order-document";status="unknown-outside-approved-history"
        elif url==PRIMARY:kind="primary-consolidation"
        elif "/uploads/" in url:kind="primary-instrument";status="source-evidence-only"
        elif re.search(r"/(part|schedule|preamble|annex)",url):kind="constitutional-display"
        result.append({"url":url,"snapshot_sha256":row["sha256"],"kind":kind,"status":status,"creates_dated_amendment":False,"locator":"document identity; dated AMENDS restricted to separately sourced approved instruments"})
    return result
