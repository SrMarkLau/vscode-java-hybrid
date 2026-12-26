"""Validate completed Java 7 debug runs against the current VSIX."""
import hashlib
import json
from pathlib import Path
import sys

if not __debug__:
    raise RuntimeError("Checks must be enabled")
run, count = sys.argv[1:3]
explicit = "--hook" in sys.argv[3:]
fixtures = Path("lab/repeat" if explicit else "lab")
pin = Path(__file__).resolve().parents[2] / "base.json"
base = json.loads(pin.read_text("utf8"))
version = base["version"]
vsix = Path(f"java-hybrid-{version}-r{base['revision']}-win32-x64.vsix")
digest = hashlib.sha256(vsix.read_bytes()).hexdigest()
assert digest == vsix.with_suffix(".sha256").read_text().split()[0]
pack = Path("lab") / f"pack-{version}-{digest[:12].upper()}" / f"redhat.java-{version}"
for project in ("maven", "gradle"):
    path = fixtures / f"{project}-{run}.jsonl"
    header, *rows = map(json.loads, path.read_text("utf8").splitlines())
    assert Path(header["ext"]).samefile(pack), header
    assert len(rows) == int(count) > 0, (project, len(rows), count)
    for index, row in enumerate(rows):
        assert row.get("ok") and row["i"] == index and row["launched"], row
        assert row["reason"] == "breakpoint" and row["line"] == 6 and row["answer"] == "42", row
        assert not row["errors"] and row["exit"] == (17 if explicit else 0) and row["lastEvent"] == "terminated", row
        assert row["output"].splitlines() == ["HYBRID 42 JVM 1.7.0_352"] + (["HOOK COMPLETE"] if explicit else []), row
    assert len({r["session"] for r in rows}) == len(rows)
    print(project, len(rows), "PASS", digest)
