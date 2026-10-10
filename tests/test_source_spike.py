"""Acquisition integrity and bounded-spike safeguards; no model calls."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from unittest.mock import patch
from urllib.error import URLError
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from snapshot_source import snapshot
from acquire_constitution import discover
from reconstruct_spike import Sources, article, replace_once

class Response:
    url = "https://example.org/final"
    status = 200
    headers = {"Content-Type":"text/html"}
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def read(self): return b"original\x00\xff\r\nbytes"

def test_snapshots_preserve_bytes_and_prior_acquisitions(tmp_path):
    with patch("snapshot_source.urlopen", return_value=Response()):
        a = snapshot("https://example.org/source", tmp_path)
        b = snapshot("https://example.org/source", tmp_path)
    assert a != b
    for directory in (a,b):
        body = (directory / "source.bin").read_bytes()
        m = json.loads((directory / "manifest.json").read_text())
        assert body == Response().read()
        assert m["sha256"] == hashlib.sha256(body).hexdigest()
        assert m["size_bytes"] == len(body)
        assert m["verified"] is False
        assert m["requested_url"] == "https://example.org/source"
        assert m["resolved_url"] == Response.url

def test_failed_acquisition_leaves_no_snapshot(tmp_path):
    output = tmp_path / "raw"
    with patch("snapshot_source.urlopen", side_effect=URLError("unavailable")):
        with pytest.raises(URLError): snapshot("https://example.org/source", output)
    assert not output.exists()

def test_discovery_is_bounded_and_preserves_lettered_chapters():
    body = b'<a href="part7.ch1A.html#175B">x</a><a href="https://outside.org/a.html">y</a><a href="/pakistan/legislation/a.html">z</a><a href="const_style.css">css</a>'
    assert discover(body,"https://www.pakistani.org/pakistan/constitution/") == {"https://www.pakistani.org/pakistan/constitution/part7.ch1A.html"}

def test_amendments_fail_on_missing_or_ambiguous_old_text():
    assert replace_once("a five b","five","fourteen") == "a fourteen b"
    for text in ("a three b","five five"):
        with pytest.raises(ValueError): replace_once(text,"five","fourteen")

def test_corrupt_source_is_rejected(tmp_path, monkeypatch):
    import reconstruct_spike
    monkeypatch.setattr(reconstruct_spike,"RAW",tmp_path)
    directory = tmp_path / "snapshot-test"
    directory.mkdir()
    (directory / "source.bin").write_bytes(b"modified")
    (directory / "manifest.json").write_text(json.dumps({"snapshot_file":"source.bin","sha256":"0"*64,"size_bytes":8}))
    with pytest.raises(ValueError,match="Corrupt"): Sources()

def test_missing_required_source_stops_reconstruction(tmp_path, monkeypatch):
    import reconstruct_spike
    monkeypatch.setattr(reconstruct_spike,"RAW",tmp_path)
    with pytest.raises(ValueError,match="Required source missing; STOP"):
        Sources().ref("missing.html","section 1")

@pytest.mark.skipif(not (ROOT / "data/processed/spike/candidates.json").exists(), reason="Local raw sources and spike output required")
def test_real_candidates_have_provenance_and_explicit_review_gate(monkeypatch):
    monkeypatch.chdir(ROOT)
    x=json.loads((ROOT / "data/processed/spike/candidates.json").read_text())
    assert x["human_verified_versions"] == 0 and x["coverage_certified"] is False
    assert len(x["versions"]) == 21
    sources=Sources()
    assert article(sources,"part3.ch3.html","90").count("90.") == 1
    for v in x["versions"]:
        assert v["verified"] is False and v["publishable"] is False
        assert v["sources"] and all(s["sha256"] and s["locator"] for s in v["sources"])
    byid={v["candidate_id"]:v for v in x["versions"]}
    assert "Provided that" in byid["spike:article:175:2017-01-07"]["text"]
    assert "Provided that" not in byid["spike:article:175:2019-01-07"]["text"]
    assert "three years" in byid["spike:article:175:1973-08-14"]["text"]
    assert "five years" in byid["spike:article:175:1976-09-13"]["text"]
    assert [len(e["entries"]) for e in x["schedule_events"]] == [4,2,0]


def test_latest_snapshot_selection_uses_retrieval_time_not_directory_name(tmp_path, monkeypatch):
    import reconstruct_spike
    monkeypatch.setattr(reconstruct_spike,"RAW",tmp_path)
    url="https://www.pakistani.org/pakistan/constitution/part1.html"
    for name,date,body in [("snapshot-z-old","2026-10-01T00:00:00+00:00",b"old"),("snapshot-a-new","2026-10-10T00:00:00+00:00",b"new")]:
        directory=tmp_path/name;directory.mkdir()
        (directory/"source.bin").write_bytes(body)
        (directory/"manifest.json").write_text(json.dumps({"requested_url":url,"retrieved_at":date,"snapshot_file":"source.bin","size_bytes":len(body),"sha256":hashlib.sha256(body).hexdigest()}))
    assert Sources().ref("part1.html","Article 6")["snapshot_directory"] == str(tmp_path/"snapshot-a-new")
