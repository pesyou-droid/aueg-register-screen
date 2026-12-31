#!/usr/bin/env python3
"""Read-only, local screening of the official BA public register."""
import argparse
import csv
import hashlib
import json
import re
import sys
import unicodedata
import urllib.request
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path
from difflib import SequenceMatcher

SOURCE = "https://www.spitzenverbaende.arbeitsagentur.de/"
FEED = SOURCE + "json/gesamt.json"
AUTHORITY = "https://www.arbeitsagentur.de/unternehmen/personalfragen/arbeitnehmerueberlassung"
FIELDS = ("name1", "name2", "name3", "strasse", "hausnr", "plz", "ort", "staat", "hauptagenturnummer")
MAX_BYTES = 20 * 1024 * 1024
MIN_LIVE_RECORDS = 1000  # sanity check, not an assertion about statutory coverage
MAX_SUPPLIERS = 500
DISCLAIMER = ("Public-list screening only; not a binding licence confirmation or a legal verdict. "
              "A missing record is not proof of unlawful activity. A listed record does not establish current "
              "licence validity, lawful operations or social-insurance compliance. Only the competent Agentur "
              "für Arbeit can provide binding status information to third parties.")

def norm(value):
    """Conservative case/space normalization; preserve legal form and punctuation."""
    return " ".join(unicodedata.normalize("NFC", value).casefold().split())

def loose(value):
    value = norm(value).replace("ä", "ae").replace("ö", "oe").replace("ü", "ue")
    return " ".join(re.sub(r"[^\w]+", " ", value).split())

def parse_feed(raw, minimum=MIN_LIVE_RECORDS):
    if len(raw) > MAX_BYTES:
        raise ValueError("Source payload exceeds limit")
    text = raw.decode("utf-8-sig")
    match = re.fullmatch(r"\s*processVerleiher\s*\((.*)\)\s*;?\s*", text, re.S)
    if not match:
        raise ValueError("Unexpected official feed wrapper")
    records = json.loads(match.group(1))
    if not isinstance(records, list) or len(records) < minimum:
        raise ValueError("Incomplete or unexpected feed")
    for record in records:
        if not isinstance(record, dict) or any(not isinstance(record.get(k), str) for k in FIELDS):
            raise ValueError("Unexpected official feed schema")
        if not any(record[k].strip() for k in FIELDS[:3]):
            raise ValueError("Record missing name")
    return records

def now():
    return datetime.now(timezone.utc)

def download():
    # One fixed public URL per run, no supplier data in request, no credentials.
    req = urllib.request.Request(FEED, headers={"User-Agent": "AUEG-Register-Screen/0.1 (read-only lookup)",
                                              "Accept": "application/json, text/javascript, */*",
                                              "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=35) as response:
        if response.geturl() != FEED:
            raise ValueError("Unexpected source redirect")
        raw = response.read(MAX_BYTES + 1)
        modified = response.headers.get("Last-Modified")
        etag = response.headers.get("ETag")
    retrieved = now()
    records = parse_feed(raw)
    freshness = "unknown"
    if modified:
        updated = parsedate_to_datetime(modified).astimezone(timezone.utc)
        age = retrieved - updated
        freshness = "fresh" if timedelta(minutes=-10) <= age <= timedelta(days=3) else "stale"
    return records, {"source": SOURCE, "data_url": FEED, "retrieved_at_utc": retrieved.isoformat(),
                     "http_last_modified": modified, "etag": etag,
                     "snapshot_sha256": hashlib.sha256(raw).hexdigest(),
                     "record_count": len(records), "freshness": freshness}

def public_record(r):
    return {"name": " ".join(r[k].strip() for k in FIELDS[:3] if r[k].strip()),
            "street": " ".join(r[k].strip() for k in ("strasse", "hausnr") if r[k].strip()),
            "postal_code": r["plz"], "city": r["ort"], "country": r["staat"],
            "agency_code": r["hauptagenturnummer"]}

def clean_query(query):
    if not isinstance(query, dict):
        raise ValueError("Supplier must be an object")
    q = {k: str(query.get(k) or "").strip() for k in ("name", "street", "postal_code", "city", "country")}
    if not q["name"] or len(q["name"]) > 300 or any(len(v) > 400 for v in q.values()):
        raise ValueError("Provide a legal name and optional address (reasonable lengths)")
    return q

def assess(query, records, evidence):
    q = clean_query(query)
    qn = norm(q["name"])
    exact, candidates = [], []
    public = [public_record(r) for r in records]
    exact = [r for r in public if norm(r["name"]) == qn]
    if not exact:
        qloose = loose(q["name"])
        for rec in public:
            rn = norm(rec["name"])
            rloose = loose(rec["name"])
            similar = False
            if len(qn) >= 5 and len(rn) >= 5:
                sim = SequenceMatcher(None, qloose, rloose, autojunk=False)
                similar = (qn in rn or rn in qn or
                           (sim.real_quick_ratio() >= .88 and sim.quick_ratio() >= .88 and sim.ratio() >= .88))
            if qloose == rloose or similar:
                candidates.append(rec)
    addr_keys = ("street", "postal_code", "city", "country")
    provided = [k for k in addr_keys if q[k]]
    matching = [r for r in exact if all(norm(q[k]) == norm(r[k]) for k in provided)]
    # Only an unambiguous exact name + complete address from the user qualifies.
    if len(matching) == 1 and len(provided) == 4:
        status = "listed_name_address_match"
    elif exact:
        status = "identity_unverified" if matching else "address_mismatch"
    elif candidates:
        status = "possible_match"
    else:
        status = "not_found"
    if evidence.get("freshness") != "fresh":
        status = "source_freshness_unverified"
    ordered = matching + [r for r in exact if r not in matching] + candidates
    return {"query": q, "status": status, "exact_name_count": len(exact),
            "address_match_count": len(matching), "candidate_count": len(ordered),
            "candidates_truncated": len(ordered) > 20, "candidates": ordered[:20],
            "action": "PRELIMINARY_MATCH_ONLY" if status == "listed_name_address_match"
                      else "HOLD_NEW_CONTRACT_AND_DEPLOYMENT_PENDING_VERIFICATION",
            "next_step": "Check legal entity, original/current Erlaubnisbescheid, scope and validity; "
                         "obtain competent authority confirmation if unresolved. For existing arrangements, "
                         "escalate to legal/compliance rather than automatically terminating.",
            "evidence": evidence, "disclaimer": DISCLAIMER, "authority_contact": AUTHORITY}

def screen_many(queries):
    if not 1 <= len(queries) <= MAX_SUPPLIERS:
        raise ValueError(f"Provide 1 to {MAX_SUPPLIERS} suppliers per run")
    cleaned = [clean_query(q) for q in queries]
    try:
        records, evidence = download()
    except Exception as exc:
        # Failure never turns into a negative list result.
        return [{"query": q, "status": "source_unavailable",
                 "action": "HOLD_NEW_CONTRACT_AND_DEPLOYMENT_PENDING_VERIFICATION",
                 "evidence": {"source": SOURCE, "data_url": FEED, "attempted_at_utc": now().isoformat(),
                              "error_type": type(exc).__name__},
                 "next_step": "Manually open official list or contact competent authority; do not conclude absence.",
                 "authority_contact": AUTHORITY, "disclaimer": DISCLAIMER} for q in cleaned]
    return [assess(q, records, evidence) for q in cleaned]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--name", help="Full legal company name")
    source.add_argument("--csv", type=Path, help="Local UTF-8 CSV: name,street,postal_code,city,country")
    parser.add_argument("--street", default="")
    parser.add_argument("--postal-code", default="")
    parser.add_argument("--city", default="")
    parser.add_argument("--country", default="")
    args = parser.parse_args()
    if args.csv:
        with args.csv.open(encoding="utf-8-sig", newline="") as f:
            queries = list(csv.DictReader(f))
    else:
        queries = [{k: getattr(args,k) for k in ("name","street","postal_code","city","country")}]
    try:
        results = screen_many(queries)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return 2 if any(r["status"] == "source_unavailable" for r in results) else 0

if __name__ == "__main__":
    sys.exit(main())
