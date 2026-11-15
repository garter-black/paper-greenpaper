#!/usr/bin/env python3
"""paper-greenpaper - live byte comparison against the pinned capture (stdlib only).

Reads SOURCE-DIGESTS.json, fetches each pinned path from the recorded pages.dev origin and
compares length and sha256 against the pin. This is the NETWORK verifier; build.py is the
offline equivalent and proves capture integrity without touching the origin.

Read-only: GETs only. It never writes to the origin, never deploys and never edits a Worker.

Exit 0 = every artifact matches the pin, 1 = drift or an unreachable origin.
"""
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
BASE = "https://paper-greenpaper.pages.dev"
UA = "hecate-estate-sot/1.0 (read-only)"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except Exception as e:  # network failure is not byte drift
        return None, ("EXC:%s: %s" % (type(e).__name__, e)).encode()


def main():
    with open(os.path.join(ROOT, "SOURCE-DIGESTS.json"), encoding="utf-8") as f:
        manifest = json.load(f)
    bad = 0
    print("%-40s %6s %10s %10s  %s" % ("path", "status", "live", "pinned", "result"))
    for entry in manifest["artifacts"]:
        path = entry["served_path"]
        status, body = fetch(BASE + path)
        if status is None:
            print("%-40s %6s %10s %10d  UNREACHABLE %s" % (path, "-", "-", entry["bytes"], body.decode("utf-8", "replace")))
            bad += 1
            continue
        sha = hashlib.sha256(body).hexdigest()
        ok = status == 200 and len(body) == entry["bytes"] and sha == entry["sha256"]
        print("%-40s %6d %10d %10d  %s" % (path, status, len(body), entry["bytes"], "MATCH" if ok else "DRIFT"))
        if not ok:
            bad += 1
            print("    live sha256 %s" % sha)
            print("    pinned      %s" % entry["sha256"])
    print("origin      %s" % BASE)
    print("VERDICT     %s" % ("PASS" if bad == 0 else "FAIL (%d)" % bad))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
