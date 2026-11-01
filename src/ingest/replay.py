"""Replay the approved HTML-based reconstruction recipes from frozen raw bytes.
Scanned Gazette insertions stay pinned human-approved transcriptions, not OCR.
"""
import copy
import re
from .operations import apply_operations
from .review import digest,clause_text
BASE="https://www.pakistani.org/pakistan/constitution/"
def normalized(tag):
    node=copy.deepcopy(tag)
    for marker in node.select("sup"):marker.decompose()
    return " ".join(node.get_text(" ",strip=True).replace("[","").replace("]","").split())
def replay(candidates,catalog,rows):
    by={(c["article"],c["text_change_date"]):c for c in candidates["versions"]}
    audits=[]
    def source(path):
        row=next((r for r in rows if r["requested_url"]==(path if path.startswith("https:") else BASE+path)),None)
        if row is None:raise ValueError("Required replay source missing: "+path)
        return row,(None if path.endswith(".pdf") else catalog.soup(row)[0])
    def article(path,number):
        row,soup=source(path)
        labels=[b for b in soup.select("nobr b") if b.get_text(strip=True).rstrip(".")==number and not b.find_parent("div",class_="references")]
        if len(labels)!=1:raise ValueError("Ambiguous replay article")
        return normalized(labels[0].find_parent("tr"))
    def note(path,number):
        row,soup=source(path);tag=soup.find("div",id=str(number))
        if tag is None or tag.find("blockquote") is None:raise ValueError("Required historical note missing")
        return normalized(tag.find("blockquote"))
    def run(text,old,new,source_path,date,label):
        row,_=source(source_path)
        step={"kind":"substitute","old":old,"new":new,"effective_on":date,"sources":[{"snapshot_sha256":row["sha256"],"url":row["requested_url"],"locator":label}]}
        result=apply_operations(text,[step])
        audits.append({"recipe":label,"input_sha256":digest(text),"output_sha256":digest(result),"source":step["sources"][0],"direction":"reverse reconstruction or exact replacement; not a new legal event","effective_on":date})
        return result
    def check(number,date,text):
        if text!=by[number,date]["text"]:raise ValueError(f"Raw reconstruction differs from approved wording: {number} {date}")
    p="part1.html";current=article(p,"6");check("6","2025-11-13",current)
    base=run(current,"Federal Constitutional Court","","https://www.na.gov.pk/uploads/documents/691ec19a6a212_270.pdf","2025-11-13","27th section 2 reverse court-name insertion")
    base=" ".join(base.split());check("6","2010-04-19",base)
    new_clause=clause_text(base,"1","2");old_clause=note(p,11)
    prior=run(base,new_clause,old_clause,"amendments/18amendment.html","2010-04-19","18th section 4 clause 1 reverse substitution")
    prior=run(prior,"or collaborating ","","amendments/18amendment.html","2010-04-19","18th section 4 clause 2 reverse insertion")
    match=re.search(r" \(2A\).*?(?= \(3\))",prior)
    if match is None:raise ValueError("Required clause 2A missing")
    prior=run(prior,match.group(),"","amendments/18amendment.html","2010-04-19","18th section 4 clause 2A reverse insertion")
    check("6","1985-03-02",prior)
    p="part3.ch3.html";check("90","2010-04-19",article(p,"90"));check("90","1985-11-09",note(p,228))
    row,_=source("amendments/18amendment.html")
    audits.append({"recipe":"18th section 28 whole Article 90 substitution; independently extract current row and note 228 predecessor","input_sha256":digest(by["90","1985-11-09"]["text"]),"output_sha256":digest(by["90","2010-04-19"]["text"]),"source":{"snapshot_sha256":row["sha256"],"url":row["requested_url"],"locator":"section 28; predecessor in chapter note 228"},"effective_on":"2010-04-19"})
    p="part7.ch1.html";current=article(p,"175").split(" Provided that",1)[0];check("175","2025-11-13",current)
    base=run(current,"a Federal Constitutional Court of Pakistan, hereinafter referred to as the Federal Constitutional Court ","","https://www.na.gov.pk/uploads/documents/691ec19a6a212_270.pdf","2025-11-13","27th section 19 first insertion reversed")
    base=run(base," hereinafter referred to as the Supreme Court","","https://www.na.gov.pk/uploads/documents/691ec19a6a212_270.pdf","2025-11-13","27th section 19 second insertion reversed")
    check("175","2011-01-01",base)
    explanation=re.search(r"Explanation\.-.*?(?= \(2\))",base)
    if explanation is None:raise ValueError("Required explanation missing")
    prior=run(base,explanation.group().strip(),note(p,433),"amendments/19amendment.html","2011-01-01","19th section 3 explanation reverse substitution")
    check("175","2010-04-19",prior)
    return {"recipes":audits,"result":"raw HTML reconstruction equals existing owner-approved fixtures","scan_policy":"21st/23rd proviso and entries use source-hash-pinned approved transcription; no automatic OCR repair"}
