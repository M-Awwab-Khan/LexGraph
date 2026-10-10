#!/usr/bin/env python3
"""Inventory same-site constitutional HTML links and snapshot original bytes.

Discovery is not an assertion that linked bills or editorial notes are law.
The local inventory is regenerated from immutable snapshot manifests.
"""
import argparse
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit
from snapshot_source import snapshot

ROOT = "https://www.pakistani.org/pakistan/constitution/"

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.append(href)

def discover(body, base):
    parser = Links()
    parser.feed(body.decode("latin-1"))
    found = set()
    for href in parser.links:
        p = urlsplit(urljoin(base, href))
        if p.hostname != "www.pakistani.org" or not p.path.startswith("/pakistan/constitution/"):
            continue
        if not (p.path.endswith((".html", "/"))):
            continue
        found.add(urlunsplit(("https", p.netloc, p.path, "", "")))
    return found

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--max-pages", type=int, default=250)
    args = ap.parse_args()
    output = Path("data/raw")
    records = {}
    for manifest in sorted(output.glob("snapshot-*/manifest.json")):
        row = json.loads(manifest.read_text())
        body = (manifest.parent / row["snapshot_file"]).read_bytes()
        if hashlib.sha256(body).hexdigest() != row["sha256"] or len(body) != row["size_bytes"]:
            raise ValueError(f"Snapshot integrity failure: {manifest}")
        row["snapshot_directory"] = str(manifest.parent)
        url = row["requested_url"]
        if url not in records or row["retrieved_at"] > records[url]["retrieved_at"]:
            records[url] = row
    pending = {ROOT}
    visited = set()
    failures = []
    edges = []
    started = datetime.now(timezone.utc).isoformat()
    def fetch(url):
        if url in records:
            return records[url]
        directory = snapshot(url, output, timeout=25)
        row = json.loads((directory / "manifest.json").read_text())
        row["snapshot_directory"] = str(directory)
        return row
    while pending and len(visited) < args.max_pages:
        batch = sorted(pending - visited)[:min(8, args.max_pages-len(visited))]
        if not batch:
            break
        pending.difference_update(batch)
        with ThreadPoolExecutor(max_workers=4) as pool:
            jobs = [(url, pool.submit(fetch, url)) for url in batch]
            for url, job in jobs:
                visited.add(url)
                try:
                    row = job.result()
                    records[url] = row
                    body = (Path(row["snapshot_directory"]) / row["snapshot_file"]).read_bytes()
                    children = discover(body, row["resolved_url"])
                    edges.extend({"from": url, "to": child} for child in sorted(children))
                    pending.update(children - visited)
                    print(f"OK {url}", flush=True)
                except Exception as error:
                    failures.append({"url": url, "error": str(error)})
                    print(f"FAILED {url}: {error}", flush=True)
        inventory = {"started_at": started, "updated_at": datetime.now(timezone.utc).isoformat(),
                     "root": ROOT, "verified": False,
                     "scope": "same-site linked constitutional HTML, including proposals and commentary",
                     "sources": [records[u] for u in sorted(visited & records.keys())],
                     "links": edges, "failures": failures, "pending": sorted(pending - visited)}
        (output / "inventory.json").write_text(json.dumps(inventory, indent=2) + "\n")
    return 1 if failures or pending - visited else 0

if __name__ == "__main__":
    raise SystemExit(main())
