"""Integration and artifact tamper controls for the EMET lab."""
import json
from pathlib import Path
import tempfile
from emet_lab import generate,check,PHASES

def refused(action):
    try:
        action()
    except (ValueError,OSError):
        return
    raise AssertionError("expected refusal")

def main():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        a,b=root/"a",root/"b"
        generate(a)
        first=check(a)
        assert first["total_cases"]==213
        assert len(first["entries"])==8
        generate(b)
        assert {p.name:p.read_bytes() for p in a.iterdir()}=={p.name:p.read_bytes() for p in b.iterdir()}, "repeat generation differs"
        refused(lambda: generate(a))
        assert check(a)==first
        artifact=a/(PHASES[0][0]+".json")
        original=artifact.read_bytes()
        artifact.write_bytes(original+b" ")
        refused(lambda: check(a))
        artifact.write_bytes(original)
        artifact.unlink()
        refused(lambda: check(a))
        artifact.write_bytes(original)
        report=a/"report.html"
        old=report.read_bytes()
        report.write_bytes(old+b" ")
        refused(lambda: check(a))
        report.write_bytes(old)
        extra=a/"unexpected.json"
        extra.write_text("{}")
        refused(lambda: check(a))
        extra.unlink()
        index=a/"index.json"
        old=index.read_bytes()
        d=json.loads(old)
        d["entries"][0]["sha256"]="0"*64
        index.write_text(json.dumps(d))
        refused(lambda: check(a))
        index.write_bytes(old)
        assert check(a)==first
    print("EMET lab: two identical generations; overwrite, altered evidence, missing evidence, altered report, extra artifact and altered index refused")

if __name__=="__main__":
    main()
