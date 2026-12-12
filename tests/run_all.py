"""Run every offline test: python tests/run_all.py"""
import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ENV = {**os.environ, "PYTHONPATH": ROOT, "PYTHONUTF8": "1"}


def run(name, *args):
    with tempfile.TemporaryDirectory() as empty:  # an empty folder, so no .env is ever read
        p = subprocess.run([sys.executable, os.path.join(HERE, name), *args], cwd=empty, env=ENV, capture_output=True, text=True, encoding="utf-8")
        out = p.stdout.strip().splitlines()
        if name == "general_cases.py" and os.path.exists(os.path.join(empty, "out.json")):
            with open(os.path.join(empty, "out.json"), encoding="utf-8") as f:
                cases = json.load(f)
            out = [f"total {sum(c['ok'] for c in cases)} / {len(cases)}"]
    last = next((x for x in out if x.startswith("total") or "passed" in x), None) or (p.stderr.strip().splitlines() or ["no output"])[-1]
    print(f"{name:24} {last}")


run("test_safety.py")
run("general_cases.py", ROOT, "out.json")
run("reply_checks.py")
run("fraud_cases.py", ROOT)
run("fraud_new_wording.py", ROOT, os.path.join(HERE, "fraud_cases.py"))
