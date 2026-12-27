"""Regenerate the public reference or check the API and benchmark budget."""
import json
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
api = root / "API.md"
package = next(line.split('"')[1] for line in (root / "shiki.toml").read_text().splitlines() if line.startswith("name ="))
doc = json.loads(subprocess.check_output(["shiki", "doc", "--format", "json"], cwd=root))
sections = {}
for item in doc["types"] + doc["functions"]:
    module, _, name = item["name"].rpartition(".")
    group = package + "." + module if module else package
    sections.setdefault(group, []).append(" ".join(item["signature"].split()))
lines = ["# 公開 API", "", "`python tools/quality.py --update` で生成します。変更時は差分と互換性を確認してください。"]
for group, signatures in sorted(sections.items()):
    lines.extend(["", f"## {group}", "", "~~~shiki", *sorted(signatures), "~~~"])
reference = "\n".join(lines) + "\n"
if sys.argv[1:] == ["--update"]:
    api.write_text(reference, encoding="utf-8")
    sys.exit(0)
if reference != api.read_text(encoding="utf-8"):
    sys.exit("Public API changed. Review the diff from python tools/quality.py --update")
data = json.loads(subprocess.check_output(["shiki", "bench", "--target", "interpreter", "--warmup", "1",
                                           "--iterations", "1", "--format", "json"], cwd=root / "examples/performance"))
print(json.dumps(data))
if data["benchmarks"][0]["medianNs"] > 1500000000:
    sys.exit("Benchmark exceeded the interpreter time budget")
