"""Small end-to-end smoke benchmark. Run with the API online."""
import argparse
import json
import re
import time
from pathlib import Path
from statistics import median

import httpx

cases = [
    ("How many days of paid annual leave do full-time employees get?", "24"),
    ("What is the yearly training budget in euros?", "600"),
    ("Within how many days must travel expenses be submitted?", "14"),
    ("What is the company policy on pets?", None),
]


def check(response):
    if response.is_error:
        raise SystemExit(response.text)
    return response.json()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["ai","preview"], default="ai")
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    with httpx.Client(base_url=args.url,timeout=360) as client:
        sample = Path("app/static/handbook.txt").read_bytes()
        doc = check(client.post("/api/documents", data={"mode":args.mode},
                                files={"file":("handbook.txt",sample)}))
        rows = []
        try:
            for question, fact in cases:
                start = time.perf_counter()
                out = check(client.post("/api/ask", json={
                    "document_id": doc["document_id"], "question":question,"k":2}))
                row = dict(question=question,expected=fact,**out)
                row["roundtrip_ms"] = round((time.perf_counter()-start)*1000,1)
                if fact:
                    def matches(text):
                        return bool(re.search(r"\b"+fact+r"\b",text))
                    row["retrieved"] = any(matches(s["text"]) for s in out["sources"])
                    if args.mode=="ai":
                        row["supported_number"] = matches(out["answer"]) and any(
                            matches(s["text"]) and f"[{s['ref']}]" in out["answer"]
                            for s in out["sources"])
                elif args.mode=="ai":
                    row["abstained"] = out["answer"].startswith("I couldn't find")
                rows.append(row)
        finally:
            client.delete("/api/documents/"+doc["document_id"])
    report = {"mode":args.mode,"retrieval_hits_at_2":sum(r["retrieved"] for r in rows[:3]),
              "answerable_questions":3,"median_roundtrip_ms":median(r["roundtrip_ms"] for r in rows)}
    if args.mode=="ai":
        report.update(supported_numbers=sum(r["supported_number"] for r in rows[:3]),
                      abstained_on_missing_fact=rows[-1]["abstained"])
    print(json.dumps(report,indent=2))
    Path(f"evaluation-{args.mode}.json").write_text(json.dumps({"summary":report,"cases":rows},indent=2),encoding="utf-8")


if __name__=="__main__":
    main()
