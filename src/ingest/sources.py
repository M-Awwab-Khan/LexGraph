"""Validate and select frozen raw snapshots before parsing."""
import hashlib
import json
import re
from pathlib import Path
from bs4 import BeautifulSoup

class SourceError(ValueError):
    pass

class SourceCatalog:
    def __init__(self, root=Path(".")):
        self.root=Path(root)
        self._soups={}
        self.by_hash={}
        self.by_url={}
        for path in sorted((self.root/"data/raw").glob("snapshot-*/manifest.json")):
            m=json.loads(path.read_text())
            relative=Path(m["snapshot_file"])
            if relative.is_absolute() or ".." in relative.parts:
                raise SourceError("Unsafe snapshot path")
            body=(path.parent/relative).read_bytes()
            if len(body)!=m["size_bytes"] or hashlib.sha256(body).hexdigest()!=m["sha256"]:
                raise SourceError(f"Snapshot integrity failure: {path}")
            row={**m,"path":path.parent/relative}
            self.by_hash.setdefault(m["sha256"],[]).append(row)
            old=self.by_url.get(m["requested_url"])
            if old is None or m["retrieved_at"]>old["retrieved_at"]:
                self.by_url[m["requested_url"]]=row
    def require(self, digest, url=None):
        for row in self.by_hash.get(digest,[]):
            if url is None or row["requested_url"]==url:
                return row
        raise SourceError(f"Required source unavailable: {url or digest}")
    def frozen(self, inventory):
        return [self.require(r["sha256"],r["requested_url"]) for r in inventory["sources"]]
    def soup(self, row):
        if row["sha256"] in self._soups:return self._soups[row["sha256"]]
        body=row["path"].read_bytes()
        match=re.search(br"charset=[\"\']?([a-zA-Z0-9_-]+)",body,re.I)
        encoding=match.group(1).decode() if match else "utf-8"
        try:
            text=body.decode(encoding)
        except (UnicodeError,LookupError) as error:
            raise SourceError(f"Cannot decode {row['requested_url']}: {error}") from error
        self._soups[row["sha256"]]=(BeautifulSoup(text,"html.parser"),encoding)
        return self._soups[row["sha256"]]
