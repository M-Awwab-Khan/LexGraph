"""Parse publisher displays without assigning legal validity to them."""
import copy
import re
from urllib.parse import urlsplit

ARTICLE_PAGE=re.compile(r"/part(\d+)(?:\.ch(\d+[A-Z]?))?\.html$")
ARTICLE_ID=re.compile(r"\d+[A-Z]*\.?")
CLAUSE_ID=re.compile(r"\(([0-9]+[A-Z]?|[a-z]+|[ivx]+)\)")

def display_text(tag):
    node=copy.deepcopy(tag)
    for extra in node.select("sup, script, style, form, div.references"):
        extra.decompose()
    # Keep publisher brackets; corpus-wide removal would damage legal text.
    return " ".join(node.get_text(" ",strip=True).split())

def provenance(row,locator,encoding):
    return {"snapshot_sha256":row["sha256"],"url":row["requested_url"],"locator":locator,"encoding":encoding}

def label_of(row):
    cells=row.find_all("td",recursive=False)
    return display_text(cells[0]).strip("[] ") if cells else ""

def parse_article_page(soup,row,encoding):
    match=ARTICLE_PAGE.search(urlsplit(row["requested_url"]).path)
    if not match:
        raise ValueError("Not a current part/chapter page")
    part,chapter=match.groups()
    nodes=[];displays=[]
    part_id=f"part/{part}"
    headings=soup.find_all("h2")
    part_heading=next((h for h in headings if h.get_text(strip=True).startswith("Part ")),None)
    if part_heading is None:
        raise ValueError(f"Part heading missing: {row['requested_url']}")
    nodes.append({"id":part_id,"kind":"Part","label":display_text(part_heading),"parent":None,"sources":[provenance(row,"h2 Part heading",encoding)]})
    chapter_id=None
    if chapter:
        chapter_id=f"{part_id}/chapter/{chapter}"
        ch=next((h for h in headings if h.get_text(strip=True).startswith("Chapter ")),None)
        if ch is None:raise ValueError("Chapter heading missing")
        nodes.append({"id":chapter_id,"kind":"Chapter","label":display_text(ch),"parent":part_id,"sources":[provenance(row,"h2 Chapter heading",encoding)]})
    labels=[b for b in soup.select("nobr b") if ARTICLE_ID.fullmatch(b.get_text(strip=True)) and not b.find_parent("div",class_="references")]
    seen=set()
    for bold in labels:
        number=bold.get_text(strip=True).rstrip(".")
        if number in seen:raise ValueError(f"Duplicate current article {number}")
        seen.add(number)
        article_row=bold.find_parent("tr")
        cells=article_row.find_all("td",recursive=False)
        if len(cells)<2:raise ValueError("Article body missing")
        preceding=article_row.find_previous("h2")
        parent=chapter_id if chapter_id and preceding and preceding.get_text(strip=True).startswith("Chapter ") else part_id
        node_id=f"article/{number}"
        title=cells[1].find("b")
        full=display_text(article_row)
        status="omitted" if re.search(r"\b(?:omitted|repealed|cease to)\b",display_text(title or cells[1]),re.I) else "displayed"
        source=provenance(row,f"current article row {number}, outside div.references",encoding)
        nodes.append({"id":node_id,"kind":"Article","label":display_text(title) if title else number,"parent":parent,"status":status,"sources":[source]})
        displays.append({"node_id":node_id,"text":full,"representation":"publisher-display","state":status,"sources":[source]})
        paths=set()
        for clause_row in article_row.find_all("tr"):
            label=label_of(clause_row)
            m=CLAUSE_ID.fullmatch(label)
            if not m:continue
            ancestors=[]
            contexts=[]
            for ancestor in clause_row.parents:
                if ancestor is article_row:break
                if ancestor.name=="blockquote":
                    # A proviso may be a sibling of the table ending in (l).
                    preceding=ancestor.find_previous_sibling("table")
                    last=preceding.find_all("tr")[-1] if preceding else None
                    anchor=CLAUSE_ID.fullmatch(label_of(last)) if last else None
                    if anchor:
                        contexts.append(("proviso-"+anchor.group(1), ancestor))
                        ancestors.append("proviso-"+anchor.group(1))
                if ancestor.name=="tr":
                    am=CLAUSE_ID.fullmatch(label_of(ancestor))
                    if am:ancestors.append(am.group(1))
                    elif not label_of(ancestor):
                        cells=ancestor.find_all("td",recursive=False)
                        term=re.match(r'["“]([^"”]+)["”]',display_text(cells[1])) if len(cells)>1 else None
                        if term:
                            import hashlib
                            key="definition-"+hashlib.sha256(term.group(1).encode()).hexdigest()[:12]
                            ancestors.append(key);contexts.append((key,ancestor))
            path=list(reversed(ancestors))+[m.group(1)]
            for key,tag in contexts:
                index=path.index(key);context_id=node_id+"/clause/"+"/".join(path[:index+1])
                if context_id not in paths:
                    paths.add(context_id)
                    parent_context=node_id+"/clause/"+"/".join(path[:index])
                    source=provenance(row,f"Article {number}, layout context {'/'.join(path[:index+1])}",encoding)
                    nodes.append({"id":context_id,"kind":"Clause","label":key,"parent":parent_context,"sources":[source],"structural_context":True})
                    displays.append({"node_id":context_id,"text":display_text(tag),"representation":"publisher-display","state":"displayed","sources":[source]})
            identity=node_id+"/clause/"+"/".join(path)
            if identity in paths:
                # Retain the article display, but stop its clause extraction.
                # Never invent a replacement number for publisher duplication.
                nodes=[n for n in nodes if not n["id"].startswith(node_id+"/clause/")]
                displays=[d for d in displays if not d["node_id"].startswith(node_id+"/clause/")]
                next(n for n in nodes if n["id"]==node_id)["clause_parse_error"]=f"Ambiguous clause path {identity}"
                break
            paths.add(identity)
            parent_id=node_id if len(path)==1 else node_id+"/clause/"+"/".join(path[:-1])
            source=provenance(row,f"Article {number}, nested clause path {'/'.join(path)}",encoding)
            nodes.append({"id":identity,"kind":"Clause","label":label,"parent":parent_id,"sources":[source]})
            displays.append({"node_id":identity,"text":display_text(clause_row),"representation":"publisher-display","state":"displayed","sources":[source]})
    return nodes,displays,sorted(seen)

def parse_schedule(soup,row,encoding):
    match=re.search(r"/schedule([1-7])(?:_18amendment_delete)?\.html$",row["requested_url"])
    if not match:raise ValueError("Unsupported schedule page")
    number=match.group(1);identity=f"schedule/{number}"
    h2=soup.find("h2")
    if h2 is None:raise ValueError("Schedule heading missing")
    nodes=[{"id":identity,"kind":"Schedule","label":display_text(h2),"parent":None,"status":"historical-removed" if "delete" in row["requested_url"] else "displayed","sources":[provenance(row,"schedule heading",encoding)]}]
    displays=[];part=None;subpart=None;section=None;ordinal=0;seen=set()
    for tag in h2.find_all_next(["h3","h4","tr"]):
        if tag.name in ("h3","h4"):
            title=display_text(tag)
            if title=="Notes":break
            pm=re.fullmatch(r"PART ([IVX]+)",title,re.I)
            sm=re.match(r"([IVX]+)\.\s*(.+)",title)
            if pm:
                part=pm.group(1).upper();subpart=None;section=None
                pid=f"{identity}/part/{part}"
                nodes.append({"id":pid,"kind":"SchedulePart","label":title,"parent":identity,"sources":[provenance(row,title,encoding)]})
            elif sm:
                subpart=sm.group(1);section=None
                sid=f"{identity}"+(f"/part/{part}" if part else "")+f"/subpart/{subpart}"
                nodes.append({"id":sid,"kind":"ScheduleSubpart","label":title,"parent":f"{identity}/part/{part}" if part else identity,"sources":[provenance(row,title,encoding)]})
            elif title and not re.match(r"\[?Article|Laws exempted",title,re.I):
                # Preserve named oath/section contexts and repeated item numbering.
                section=title
            continue
        if tag.find_parent("div",class_="references"):continue
        cells=tag.find_all("td",recursive=False)
        if len(cells)!=2:continue
        label=label_of(tag).rstrip(".")
        if not re.fullmatch(r"\d+[A-Z]?",label):continue
        # Nested numbered rows belong to their enclosing entry, not new entries.
        if any(a.name=="tr" for a in tag.parents):continue
        ordinal+=1
        parent=identity+(f"/part/{part}" if part else "")+(f"/subpart/{subpart}" if subpart else "")
        if section:
            import hashlib
            section_id=parent+"/section/"+hashlib.sha256(section.encode()).hexdigest()[:12]
            if section_id not in seen:
                seen.add(section_id);nodes.append({"id":section_id,"kind":"ScheduleSection","label":section,"parent":parent,"sources":[provenance(row,section,encoding)]})
            parent=section_id
        entry_id=parent+"/entry/"+label
        if entry_id in seen:
            nodes=[n for n in nodes if n["id"]!=entry_id]
            displays=[d for d in displays if d["node_id"]!=entry_id]
            nodes[0].setdefault("entry_parse_errors",[]).append(entry_id)
            continue
        seen.add(entry_id)
        source=provenance(row,f"Schedule {number}; part {part}; sub-part {subpart}; section {section}; entry {label}; display ordinal {ordinal}",encoding)
        nodes.append({"id":entry_id,"kind":"ScheduleEntry","label":label,"parent":parent,"sources":[source]})
        displays.append({"node_id":entry_id,"text":display_text(cells[1]),"representation":"publisher-display","state":"displayed","sources":[source]})
    return nodes,displays


def parse_document(soup,row,encoding):
    """Preamble/Annex main body, excluding navigation and historical notes."""
    path=urlsplit(row["requested_url"]).path
    kind="Preamble" if path.endswith("/preamble.html") else "Annex"
    identity="preamble" if kind=="Preamble" else "annex/objectives-resolution"
    headings=soup.find_all("h2")
    heading=next((h for h in headings if kind.lower() in h.get_text().lower()),None)
    if heading is None:raise ValueError(f"Missing {kind} heading")
    pieces=[]
    for sibling in heading.next_siblings:
        if (getattr(sibling,"name",None)=="h3" and sibling.get_text(strip=True)=="Notes") or (pieces and getattr(sibling,"name",None)=="hr") or getattr(sibling,"attrs",{}).get("class")==["references"]:break
        if getattr(sibling,"name",None) in ("h3","hr"):continue
        if getattr(sibling,"name",None):pieces.append(display_text(sibling))
    text=" ".join(p for p in pieces if p)
    if not text:raise ValueError(f"Empty {kind}")
    source=provenance(row,f"{kind} main body after h2, before notes/footer",encoding)
    return [{"id":identity,"kind":kind,"label":display_text(heading),"parent":None,"sources":[source]}],[{"node_id":identity,"text":text,"representation":"publisher-display","state":"displayed","sources":[source]}]
