#!/usr/bin/env python3
"""Offline, bounded reconstruction experiment; never a production ingester.

Requires the acquired sources, beautifulsoup4 and pdftotext. Outputs review
candidates, not verified law. Dates describe textual events, not a claim of
uninterrupted constitutional operation during suspensions/emergencies.
"""
import copy
import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from bs4 import BeautifulSoup

BASE = "https://www.pakistani.org/pakistan/constitution/"
RAW = Path("data/raw")
OUT = Path("data/processed/spike")

class Sources:
    def __init__(self):
        self.rows = {}
        for manifest in sorted(RAW.glob("snapshot-*/manifest.json")):
            row = json.loads(manifest.read_text())
            body = (manifest.parent / row["snapshot_file"]).read_bytes()
            if hashlib.sha256(body).hexdigest() != row["sha256"] or len(body) != row["size_bytes"]:
                raise ValueError(f"Corrupt snapshot {manifest}")
            row["snapshot_directory"] = str(manifest.parent)
            url = row["requested_url"]
            if url not in self.rows or row["retrieved_at"] > self.rows[url]["retrieved_at"]:
                self.rows[url] = row
    def ref(self, path, locator):
        url = path if path.startswith("https:") else BASE + path
        if url not in self.rows:
            raise ValueError(f"Required source missing; STOP reconstruction: {url}")
        return {**self.rows[url], "locator": locator}
    def soup(self, path):
        row = self.ref(path, "document")
        body = (Path(row["snapshot_directory"]) / "source.bin").read_bytes()
        # Current chapter pages declare UTF-8; older pages declare ISO-8859-1.
        encoding = "utf-8" if re.search(br"charset=[\"\']?utf-8", body, re.I) else "latin-1"
        return BeautifulSoup(body.decode(encoding), "html.parser")

def clean(tag):
    node = copy.deepcopy(tag)
    for sup in node.select("sup"):
        sup.decompose()
    # Only sampled article/annotation passages: all square brackets in these
    # passages are publisher amendment markup. This is NOT a corpus-wide rule.
    return " ".join(node.get_text(" ", strip=True).replace("[", "").replace("]", "").split())

def article(sources, path, number):
    soup = sources.soup(path)
    labels = [b for b in soup.select("nobr b") if b.get_text(strip=True).rstrip(".") == number and not b.find_parent("div", class_="references")]
    if len(labels) != 1:
        raise ValueError(f"Ambiguous article boundary {number}: {len(labels)}")
    return clean(labels[0].find_parent("tr"))

def note(sources, path, number):
    return sources.soup(path).find("div", id=str(number))

def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Amendment precondition mismatch: {old!r}, {text.count(old)} hits")
    return text.replace(old, new, 1)

def main():
    started = datetime.now(timezone.utc).isoformat()
    sources = Sources()
    versions = []
    def add(article_id, event_date, text, refs, operation, limitations=None):
        if event_date == "1973-08-14":
            refs = refs + [sources.ref("part12.ch6.html", "Article 265(2), commencing-day baseline")]
        previous = next((v["candidate_id"] for v in reversed(versions) if v["article"] == article_id), None)
        versions.append({"candidate_id": f"spike:article:{article_id}:{event_date}",
                         "article": article_id, "text_change_date": event_date,
                         "text": text, "verified": False, "publishable": False,
                         "representation": "whitespace-normalized review candidate",
                         "supersedes_candidate": previous, "operation": operation,
                         "sources": refs, "limitations": limitations or []})
    r = sources.ref
    timings = {}
    checkpoint = perf_counter()
    p1 = "part1.html"
    current6 = article(sources, p1, "6")
    pre27 = replace_once(current6, "Federal Constitutional Court", "")
    pre27 = " ".join(pre27.split())
    old1 = clean(note(sources,p1,11).find("blockquote"))
    post1 = re.search(r"\(1\).*?(?= \(2\))", pre27).group().strip()
    pre18 = replace_once(pre27, post1, old1)
    pre18 = replace_once(pre18, "or collaborating ", "")
    pre18 = re.sub(r" \(2A\).*?(?= \(3\))", "", pre18)
    original6 = replace_once(pre18, "Majlis-e-Shoora (Parliament)", "Parliament")
    refs6 = [r(p1,"Article 6; notes #11-15"),r("orders/po14_1985.html","Schedule item 1"),r("amendments/18amendment.html","section 4")]
    add("6","1973-08-14",original6,refs6+[r("part12.ch6.html","Article 265(2)")],"reverse substitutions/insertion",["Commencing-day baseline; operational suspension history not certified"])
    add("6","1985-03-02",pre18,refs6,"global terminology substitution",["Amendment date differs from revival: Article 6 excluded by March 10 notification; revival notification required"])
    add("6","2010-04-19",pre27,refs6,"substitute clause 1; insert in clause 2; insert clause 2A")
    add("6","2025-11-13",current6,refs6+[r("https://www.na.gov.pk/uploads/documents/691ec19a6a212_270.pdf","section 2, PDF page 2")],"insert court name in clause 2A",["HTML lacks comma present in amending operation; compare against primary source before approval"])

    timings["6"] = perf_counter() - checkpoint
    checkpoint = perf_counter()
    p2="part2.ch1.html"
    current8=article(sources,p2,"8")
    pre85=replace_once(current8,"Majlis-e-Shoora (Parliament)","Parliament")
    oldb=clean(note(sources,p2,17).find("blockquote"))
    newb=re.search(r"\(b\) any of the:-.*?(?= and no such law)",pre85).group().strip()
    pre4=replace_once(pre85,newb,oldb)
    pre4=replace_once(pre4,"Part II of the First Schedule", "the First Schedule, not being a law which relates to, or is connected with, economic reforms")
    original8=replace_once(pre4," or as amended by any of the laws specified in that Schedule","")
    refs8=[r(p2,"Article 8; notes #17-20"),r("amendments/1amendment.html","section 3"),r("amendments/4amendment.html","section 2 (HTML incomplete)"),r("https://www.na.gov.pk/uploads/documents/1491974219_713.pdf","section 2(a)-(b), PDF pages 1-2"),r("orders/po14_1985.html","Schedule item 1")]
    for date,txt,op in [("1973-08-14",original8,"reverse insertion and substitutions"),("1974-05-04",pre4,"insert qualifying words in clause 3(b)"),("1975-11-21",pre85,"substitute clause 3(b) and clause 4 scope"),("1985-03-02",current8,"global terminology substitution")]:
        add("8",date,txt,refs8,op,["First Schedule changes have their own timeline; no blanket exemption inference", "Operational suspension/revival history needs review"])

    timings["8"] = perf_counter() - checkpoint
    checkpoint = perf_counter()
    p3="part3.ch3.html"
    current90=article(sources,p3,"90")
    before18=clean(note(sources,p3,228).find("blockquote"))
    before8=re.split(r" \(2\)",before18,maxsplit=1)[0].replace("(1) ","",1)
    # Note #227 contains a prior block spanning Articles 90-96: select Article 90 row only.
    old_block=note(sources,p3,227).find("blockquote")
    b=next(b for b in old_block.select("nobr b") if b.get_text(strip=True)=="90")
    original90=clean(b.find_parent("tr"))
    refs90=[r(p3,"Article 90; notes #227-230"),r("orders/po14_1985.html","Schedule item 20"),r("amendments/8amendment.html","section 9"),r("amendments/18amendment.html","section 28")]
    for date,txt,op in [("1973-08-14",original90,"prior text preserved in note #227"),("1985-03-02",before8,"whole-article substitution"),("1985-11-09",before18,"renumber and insert clause 2"),("2010-04-19",current90,"whole-article substitution")]:
        add("90",date,txt,refs90,op,["Quotes/headings preserved as source artifacts; compare primary typography", "March 2 amendment and March 10 revival are separate events"])

    timings["90"] = perf_counter() - checkpoint
    checkpoint = perf_counter()
    p7="part7.ch1.html"
    displayed175=article(sources,p7,"175")
    base2025=displayed175.split(" Provided that",1)[0]
    base2011=replace_once(base2025,"a Federal Constitutional Court of Pakistan, hereinafter referred to as the Federal Constitutional Court ","")
    base2011=replace_once(base2011," hereinafter referred to as the Supreme Court","")
    newexp=re.search(r"Explanation\.-.*?(?= \(2\))",base2011).group().strip()
    oldexp=clean(note(sources,p7,433).find("blockquote"))
    base2010=replace_once(base2011,newexp,oldexp)
    base1985=replace_once(base2010," and a High Court for the Islamabad Capital Territory","")
    base1985=replace_once(base1985,oldexp+" ","")
    base1976=replace_once(base1985,"fourteen","five")
    base1973=replace_once(base1976,"five","three")
    # Agent transcription from inspected Gazette images, not OCR repair.
    proviso21='Provided that the provisions of this Article shall have no application to the trial of persons under any of the Acts mentioned at serial No. 6, 7, 8 and 9 of sub-part III of Part I of the First Schedule, who claims, or is known, to belong to any terrorist group or organization using the name of religion or a sect. Explanation: In this proviso, the expression “sect” means a sect of religion and does not include any religious or political party regulated under the Political Parties Order, 2002.'
    proviso23='Provided that the provisions of this Article shall have no application to the trial of persons under any of the Acts mentioned at Serial No. 6 and 7 of sub-part III of Part I of the First Schedule, who claim, or are known, to belong to any terrorist group or organization misusing the name of religion or a sect. Explanation.—In this proviso, the expression “sect” means a sect of religion and does not include any religious or political party regulated under the Political Parties Order, 2002.'
    refs175=[r(p7,"Article 175; notes #430-438"),r("https://www.na.gov.pk/uploads/documents/691ec19a6a212_270.pdf","section 19, Article 175(1) insertions"),r("https://www.na.gov.pk/uploads/documents/1493112906_562.pdf","sections 1,4; PDF pages 1-2"),r("orders/po14_1985.html","Schedule item 33 (not item 1 as chapter note claims)"),r("amendments/18amendment.html","section 66"),r("amendments/19amendment.html","section 3"),r("https://www.na.gov.pk/uploads/documents/1420800195_264.pdf","sections 1-2; PDF pages 1-3; scanned proviso transcribed by agent"),r("https://www.na.gov.pk/uploads/documents/1491460727_515.pdf","sections 1-2; PDF pages 1-3; scanned proviso transcribed by agent"),r("https://www.na.gov.pk/uploads/documents/6926e060076ed_467.pdf","printed page 91, Article 175 and expiry footnotes")]
    timeline=[("1973-08-14",base1973,"baseline reverse substitutions"),("1976-09-13",base1976,"three -> five; Gazette assent and at-once commencement"),("1985-03-02",base1985,"five -> fourteen; amendment date only"),("2010-04-19",base2010,"insert Islamabad High Court and explanation"),("2011-01-01",base2011,"substitute explanation"),("2015-01-07",base2011.rstrip(".")+": "+proviso21,"insert temporary proviso; 21st Amendment"),("2017-01-07",base2011.rstrip(".")+": "+proviso23,"new temporary proviso; 23rd Amendment deemed effect; assent 2017-03-30"),("2019-01-07",base2011,"expiry; restore base text; exclusive next-day boundary inferred from final in-force day 2019-01-06"),("2025-11-13",base2025,"insert Federal Constitutional Court and Supreme Court defined name")]
    for date,txt,op in timeline:
        add("175",date,txt,refs175,op,["Agent transcription and punctuation require human review", "Current HTML retains expired proviso; never treat display as valid today", "Textual timeline does not certify suspension/emergency legal operation"])

    timings["175"] = perf_counter() - checkpoint
    checkpoint = perf_counter()
    # Bounded schedule experiment: only temporary entries after Part I/III entry 5.
    schedule_refs=[r("schedules/schedule1.html","notes #959-961; Part I, sub-part III"),r("https://www.na.gov.pk/uploads/documents/1420800195_264.pdf","section 3; PDF page 3"),r("https://www.na.gov.pk/uploads/documents/1491460727_515.pdf","sections 1,3; PDF pages 2-3"),r("https://www.na.gov.pk/uploads/documents/6926e060076ed_467.pdf","printed page 190, expiry footnote")]
    schedules=[{"event_date":"2015-01-07","operation":"insert entries 6-9","entries":["The Pakistan Army Act, 1952 (XXXIX of 1952).","The Pakistan Air Force Act, 1953 (VI of 1953).","The Pakistan Navy Ordinance, 1961 (XXXV of 1961).","The Protection of Pakistan Act, 2014 (X of 2014)."]},
               {"event_date":"2017-01-07","operation":"21st expiry; 23rd deemed-effect insertion of distinct entries 6-7","entries":["The Pakistan Army Act, 1952 (XXXIX of 1952).","The Anti-Terrorism Act, 1997 (XXVII of 1997), only to the extent of sub-clause (iv) of clause (d) of sub-section (1) of section 2 of the Pakistan Army Act, 1952 (XXXIX of 1952), added through the Pakistan Army (Amendment) Act, 2017 (XI of 2017)."]},
               {"event_date":"2019-01-07","operation":"23rd expiry; no temporary entries remain","entries":[]}]
    for row in schedules:
        row.update({"verified":False,"sources":schedule_refs,"scope":"First Schedule, Part I/III temporary entries only; not full Schedule history", "target":"Article 8(1)-(2), via Article 8(3)(b); Article 175 proviso has separate qualified scope"})
    timings["temporary_schedule_entries"] = perf_counter() - checkpoint
    OUT.mkdir(parents=True,exist_ok=True)
    # Keep original annotated passages for reviewers beside the candidates.
    for number,path in [("6",p1),("8",p2),("90",p3),("175",p7)]:
        (OUT/f"article-{number}-source.html").write_text(str(sources.soup(path)),encoding="utf-8")
    for url,row in sources.rows.items():
        if "na.gov.pk/uploads/" in url and row["content_type"] and "pdf" in row["content_type"]:
            text=subprocess.run(["pdftotext","-layout",str(Path(row["snapshot_directory"])/"source.bin"),"-"],capture_output=True,check=True).stdout
            (OUT/(url.rsplit("/",1)[1]+".txt")).write_bytes(text)
    result={"experiment":"Step 0 bounded textual reconstruction", "started_at":started,
            "finished_at":datetime.now(timezone.utc).isoformat(),"verified":False,
            "human_verified_versions":0,"coverage_certified":False,
            "automated_reconstruction_seconds":timings,
            "versions":versions,"schedule_events":schedules,
            "review_gates":["human confirmation of wording and dates", "operational suspension/revival scope", "full First Schedule history not reconstructed", "source discrepancies and original historical coverage review"]}
    (OUT/"candidates.json").write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(f"{len(versions)} unverified article candidates; {len(schedules)} bounded schedule events")

if __name__ == "__main__":
    main()
