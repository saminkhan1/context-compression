"""Premise probe (throwaway): do reading-arm reasoning tokens grow with the rows a counting
question must scan? Synthetic CSV tables of N rows, exact-count questions, Inkling at minimal effort.
Usage: venv/bin/python scaling_probe.py out.jsonl [--sizes 50 200 800 3200] [--per 5] [--workers 2]
"""
import argparse, csv, io, json, random, re, threading
from concurrent.futures import ThreadPoolExecutor
from pilot import call

DEPTS = ["Sales", "Engineering", "Marketing", "Finance", "Support", "Legal"]
CITIES = [f"City{i:02d}" for i in range(20)]


def table(n, rnd):
    rows = [{"id": i + 1, "name": "".join(rnd.choice("abcdefghijklmnop") for _ in range(7)),
             "dept": rnd.choice(DEPTS), "city": rnd.choice(CITIES), "salary": rnd.randrange(30000, 200000, 500),
             "active": rnd.random() < 0.6} for i in range(n)]
    buf = io.StringIO(); w = csv.DictWriter(buf, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    return rows, buf.getvalue()


def questions(rows, rnd):
    d, c, t = rnd.choice(DEPTS), rnd.choice(CITIES), rnd.randrange(60000, 170000, 10000)
    return [
        (f"How many employees are in the {d} department?", sum(r["dept"] == d for r in rows)),
        (f"How many employees have a salary greater than {t}?", sum(r["salary"] > t for r in rows)),
        (f"How many active employees are in the {d} department?", sum(r["active"] and r["dept"] == d for r in rows)),
        (f"How many employees are located in {c}?", sum(r["city"] == c for r in rows)),
        (f"How many inactive employees have a salary greater than {t}?", sum((not r["active"]) and r["salary"] > t for r in rows)),
    ]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("out")
    ap.add_argument("--sizes", type=int, nargs="+", default=[50, 200, 800, 3200]); ap.add_argument("--per", type=int, default=5)
    ap.add_argument("--workers", type=int, default=2); ap.add_argument("--effort", default="minimal")
    a = ap.parse_args(); rnd = random.Random(2026); jobs = []
    for n in a.sizes:
        rows, text = table(n, rnd)
        for q, gold in questions(rows, rnd)[: a.per]:
            jobs.append((n, q, gold, text))
    lock = threading.Lock()

    def work(job):
        n, q, gold, text = job
        prompt = f"Given the following table in CSV format:\n\n```csv\n{text}```\n\nQuestion: {q}\n\nAnswer with only the number.\n\nAnswer:"
        d = call(prompt, a.effort, 32000)
        got = re.findall(r"-?\d+", d.get("content") or "")
        rec = {"rows": n, "question": q, "gold": gold, "answer": d.get("content"), "correct": bool(got) and int(got[-1]) == gold,
               "usage": d.get("usage"), "latency": d.get("latency"), "finish": d.get("finish"), "error": d.get("error")}
        with lock, open(a.out, "a") as fh:
            fh.write(json.dumps(rec) + "\n")

    with ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(work, jobs))


if __name__ == "__main__":
    main()
