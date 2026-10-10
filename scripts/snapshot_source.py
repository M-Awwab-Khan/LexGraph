#!/usr/bin/env python3
"""Save original HTTP response bytes and provenance without replacing old snapshots."""

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen


def snapshot(url: str, output: Path, timeout: float = 30) -> Path:
    if urlparse(url).scheme not in {"http", "https"}:
        raise ValueError("Source URL must use HTTP or HTTPS")
    request = Request(url, headers={"User-Agent": "LexGraph-PK-source-spike/0.1"})
    with urlopen(request, timeout=timeout) as response:
        body = response.read()
        if not body:
            raise ValueError("Source returned an empty response")
        metadata = {
            "requested_url": url,
            "resolved_url": response.url,
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "status": response.status,
            "content_type": response.headers.get("Content-Type"),
            "etag": response.headers.get("ETag"),
            "last_modified": response.headers.get("Last-Modified"),
            "size_bytes": len(body),
            "sha256": hashlib.sha256(body).hexdigest(),
            "verified": False,
        }
    output.mkdir(parents=True, exist_ok=True)
    # One immutable directory per acquisition; bytes are stored without decoding.
    import tempfile

    directory = Path(tempfile.mkdtemp(prefix="snapshot-", dir=output))
    (directory / "source.bin").write_bytes(body)
    metadata["snapshot_file"] = "source.bin"
    (directory / "manifest.json").write_text(
        json.dumps(metadata, indent=2) + "\n", encoding="utf-8"
    )
    return directory


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--output", type=Path, default=Path("data/raw"))
    parser.add_argument("--timeout", type=float, default=30)
    args = parser.parse_args()
    try:
        directory = snapshot(args.url, args.output, args.timeout)
    except (URLError, OSError, ValueError) as error:
        print(f"Snapshot failed: {error}", file=sys.stderr)
        return 1
    print(directory)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
