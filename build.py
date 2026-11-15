#!/usr/bin/env python3
"""paper-greenpaper - capture-integrity build (stdlib only).

CLASS: CAPTURE-ONLY. This project has no authored source and no build step; the committed
files are the deployed pages.dev origin's bytes (decision record:
D:/HecateGithub/PBIWebsites/decisions/paper-greenpaper.md). Four served paths are pinned:
index.html, robots.txt, sitemap.xml and the 32-byte domain-verification file.

This recipe copies each pinned artifact byte-for-byte into dist/ and refuses to pass unless the
emitted file's length AND sha256 match the digest in SOURCE-DIGESTS.json.

What it proves: the committed artifacts are intact and are exactly the byte sequences that were
adjudicated as the source of truth for this project.
What it does NOT prove: regeneration from authored source. A repo whose only recipe is this one
must be scored CAPTURE-ONLY, never REBUILDABLE.

Offline and deterministic: makes no network call, so a transient origin outage can never read as
source drift. verify.py is the live-comparison counterpart.

EOL: mixed by artifact, and measured rather than inferred. index.html is pure LF (0 CR, 7718 LF);
a fresh clone on this machine (system core.autocrlf=true) inflates it by exactly 7718 bytes
without a guard, so .gitattributes (* -text) is LOAD-BEARING for index.html. robots.txt and
sitemap.xml are already CRLF and the verification file has no newline; the same control measured
a +0 byte delta for all three, so the guard is PREVENTATIVE for them.

Usage:
  python build.py            build into dist/ and verify every pinned artifact
  python build.py --verify   same check, intended for a clean checkout / CI
Exit 0 = PASS, 1 = FAIL.
"""
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
MANIFEST = "SOURCE-DIGESTS.json"


def load_manifest():
    with open(os.path.join(ROOT, MANIFEST), encoding="utf-8") as f:
        return json.load(f)


def main():
    manifest = load_manifest()
    dist = os.path.join(ROOT, "dist")
    os.makedirs(dist, exist_ok=True)
    failures = []
    print("%-40s %10s %10s  %s" % ("artifact", "bytes", "pinned", "sha256"))
    for entry in manifest["artifacts"]:
        artifact = entry["artifact"]
        dist_name = entry.get("dist_name") or os.path.basename(artifact)
        expected_bytes = entry["bytes"]
        expected_sha = entry["sha256"]
        src = os.path.join(ROOT, *artifact.split("/"))
        dst = os.path.join(dist, *dist_name.split("/"))
        os.makedirs(os.path.dirname(dst) or dist, exist_ok=True)
        # Binary only: text-mode writes rewrite LF to CRLF on Windows (known trap).
        with open(src, "rb") as f:
            payload = f.read()
        with open(dst, "wb") as f:
            f.write(payload)
        # Read the emitted file back; never grade the buffer we just wrote.
        with open(dst, "rb") as f:
            emitted = f.read()
        got_sha = hashlib.sha256(emitted).hexdigest()
        ok = len(emitted) == expected_bytes and got_sha == expected_sha
        print("%-40s %10d %10d  %s %s" % (artifact, len(emitted), expected_bytes,
                                          got_sha[:16], "ok" if ok else "MISMATCH"))
        if not ok:
            failures.append("%s: emitted %d B / %s, pinned %d B / %s" % (
                artifact, len(emitted), got_sha, expected_bytes, expected_sha))
    print("class      CAPTURE-ONLY (captured production bytes, not authored source)")
    print("artifacts  %d" % len(manifest["artifacts"]))
    if failures:
        for line in failures:
            print("FAIL: " + line)
        print("VERDICT    FAIL")
        return 1
    print("VERDICT    PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
