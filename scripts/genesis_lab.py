"""XPO-027: bounded, offline orchestration of the existing Genesis experiments."""
import argparse
from dataclasses import dataclass
import hashlib
import html
import json
import math
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MAX_ARTIFACT_BYTES = 12 * 1024 * 1024
MAX_TOTAL_BYTES = 32 * 1024 * 1024
MAX_INDEX_BYTES = 64 * 1024
MAX_REPORT_BYTES = 128 * 1024
MAX_DEPTH = 64
MAX_SAFE_INTEGER = 2**53 - 1
PROCESS_TIMEOUT = 180


@dataclass(frozen=True)
class Phase:
    number: int
    title: str
    module: str
    cases: int
    kind: str
    oracle: str | None = None
    supplementary: int = 0

    @property
    def id(self):
        return f"XPO-{self.number:03d}"

    @property
    def artifact(self):
        return self.id + ".json"

    @property
    def producer(self):
        return f"scripts/{self.module}_lab.py"

    @property
    def schema(self):
        return f"xpo-{self.number:03d}-e0"


# No commands, paths, import names or resource limits come from evidence.
PHASES = (
    Phase(19, "Rotating activation mesh", "activation_mesh", 48, "simulation"),
    Phase(20, "Weighted domain differentiation", "weighted_domain", 108,
          "numerical-and-simulation", supplementary=32),
    Phase(21, "Reciprocal reflection", "reciprocal_mesh", 30, "simulation",
          "scripts/verify_reciprocal_mesh.py"),
    Phase(22, "Identity inheritance", "identity_inheritance", 9, "simulation",
          "scripts/verify_identity_inheritance.py"),
    Phase(23, "Nested activation domains", "nested_activation", 18, "simulation",
          "scripts/verify_nested_activation.py"),
    Phase(24, "Temporal state continuity", "temporal_continuity", 63, "simulation",
          "scripts/verify_temporal_continuity.py"),
    Phase(25, "Predictive pocket residency", "pocket_residency", 96, "simulation",
          "scripts/verify_pocket_residency.py"),
    Phase(26, "Adaptive weight streaming", "weight_streaming", 48, "file-io",
          "scripts/verify_weight_streaming.py"),
)
EXPECTED_NAMES = {p.artifact for p in PHASES} | {"index.json", "report.html"}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=True, allow_nan=False) + "\n").encode("ascii")


def strict_json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate JSON key")
            result[key] = value
        return result

    def reject_constant(_):
        raise ValueError("non-finite JSON constant")

    try:
        value = json.loads(raw.decode("utf-8", errors="strict"),
                           object_pairs_hook=pairs, parse_constant=reject_constant)

        def visit(item, depth=0):
            require(depth <= MAX_DEPTH, "JSON nesting limit")
            if type(item) is int:
                require(abs(item) <= MAX_SAFE_INTEGER, "unsafe JSON integer")
            elif type(item) is float:
                require(math.isfinite(item), "non-finite JSON number")
            elif isinstance(item, dict):
                for child in item.values():
                    visit(child, depth + 1)
            elif isinstance(item, list):
                for child in item:
                    visit(child, depth + 1)
        visit(value)
        return value
    except (UnicodeError, json.JSONDecodeError, RecursionError) as error:
        raise ValueError("malformed JSON") from error


def read_regular(path, limit):
    # Nonblocking open also permits rejecting a FIFO without waiting for a writer.
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    require(not path.is_symlink(), "symbolic artifact")
    fd = os.open(path, flags)
    try:
        info = os.fstat(fd)
        require(stat.S_ISREG(info.st_mode), "non-regular artifact")
        require(0 < info.st_size <= limit, "artifact byte limit")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            raw = stream.read(limit + 1)
    finally:
        os.close(fd)
    require(0 < len(raw) <= limit, "artifact byte limit")
    return raw


def execute(path, raw=None, extra=(), limit=MAX_ARTIFACT_BYTES):
    command = [sys.executable, str(ROOT / path), *map(str, extra)]
    # Producers are trusted repository code. Temporary files bound retained output
    # memory; the deadline bounds execution. This is not an OS sandbox.
    with tempfile.TemporaryFile() as output, tempfile.TemporaryFile() as errors:
        try:
            result = subprocess.run(command, input=raw, stdout=output, stderr=errors,
                                    cwd=ROOT, timeout=PROCESS_TIMEOUT, check=False)
        except subprocess.TimeoutExpired as error:
            raise ValueError(path + ": execution deadline") from error
        errors.seek(0)
        require(result.returncode == 0,
                path + ": execution failed: " + errors.read(512).decode("utf-8", "replace"))
        output.seek(0)
        result_raw = output.read(limit + 1)
    require(0 < len(result_raw) <= limit, path + ": output byte limit")
    return result_raw


def describe(phase, raw):
    data = strict_json(raw)
    keys = {"schema", "cases"}
    if phase.number == 20:
        keys.add("cone")
    elif phase.number == 25:
        keys.add("unit_bytes")
    elif phase.number == 26:
        keys.update(("block_bytes", "dimension", "canonical_periods"))
    require(type(data) is dict and set(data) == keys, phase.id + ": evidence shape")
    require(data["schema"] == phase.schema, phase.id + ": schema")
    require(type(data["cases"]) is list and len(data["cases"]) == phase.cases
            and all(type(case) is dict for case in data["cases"]), phase.id + ": cases")
    if phase.supplementary:
        require(type(data["cone"]) is list and len(data["cone"]) == phase.supplementary
                and all(type(row) is dict for row in data["cone"]), phase.id + ": quadrature")
    require(raw == canonical(data), phase.id + ": noncanonical evidence")
    return dict(id=phase.id, title=phase.title, schema=phase.schema,
                artifact=phase.artifact, sha256=sha(raw), bytes=len(raw),
                case_counts=dict(experiment=phase.cases, quadrature=phase.supplementary),
                experiment_kind=phase.kind, reference_output="MATCHED",
                separate_verifier=phase.oracle,
                verification_result="PASS" if phase.oracle else "REFERENCE_REPLAY_ONLY",
                runtime_timing_measured=False,
                file_reads_executed=phase.number == 26)


def sources():
    paths = {"scripts/genesis_lab.py"}
    for phase in PHASES:
        paths.update((phase.producer, f"src/{phase.module}.py"))
        if phase.oracle:
            paths.add(phase.oracle)
    return [dict(path=path, sha256=sha(read_regular(ROOT / path, MAX_ARTIFACT_BYTES)))
            for path in sorted(paths)]


def index_for(artifacts):
    entries = [describe(p, artifacts[p.artifact]) for p in PHASES]
    return dict(schema="xpo-027-e0", synthetic=True, authority="NONE",
                scope="Offline orchestration of separate experiments; no unified runtime",
                entries=entries, case_counts=dict(experiment=420, quadrature=32, total=452),
                sources=sources(), limits=dict(artifact_bytes=MAX_ARTIFACT_BYTES,
                    total_bytes=MAX_TOTAL_BYTES, index_bytes=MAX_INDEX_BYTES,
                    report_bytes=MAX_REPORT_BYTES, json_depth=MAX_DEPTH,
                    process_timeout_seconds=PROCESS_TIMEOUT),
                reproducibility="Same source and compatible Python/math runtime; XPO-020 uses floats",
                integrity="SHA-256 consistency and executable replay; no external attestation")


def report(index):
    esc = html.escape
    cards = []
    for entry in index["entries"]:
        count = entry["case_counts"]
        verifier = ("Separate Python oracle passed: " + entry["separate_verifier"]
                    if entry["separate_verifier"] else
                    "Reference producer replay only; no separate evidence oracle exists")
        cards.append(
            f'<details data-kind="{esc(entry["experiment_kind"])}"><summary>'
            f'{esc(entry["id"])} · {esc(entry["title"])} · {count["experiment"]} cases</summary>'
            f'<p>{count["quadrature"]} additional quadrature records.</p>'
            f'<p>Evidence class: <strong>{esc(entry["experiment_kind"])}</strong>. '
            'No runtime timing measurements.</p>'
            f'<p>{esc(verifier)}. Full reference output matched.</p>'
            f'<p>Schema: <code>{esc(entry["schema"])}</code> · {entry["bytes"]:,} bytes</p>'
            f'<p><a href="{esc(entry["artifact"])}">Open evidence JSON</a></p>'
            f'<p>SHA-256: <code>{entry["sha256"]}</code></p></details>')
    return ('''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Recursive Genesis · XPO-027 evidence laboratory</title>
<style>body{max-width:960px;margin:2rem auto;padding:0 1rem;background:#101822;color:#ecf1f5;font:16px/1.6 system-ui}
h1{color:#8ce3cc}a{color:#9bd0ff}details{border:1px solid #577080;border-radius:8px;padding:1rem;margin:1rem 0}
summary{cursor:pointer;font-weight:600}code{overflow-wrap:anywhere}button{font:inherit;color:inherit;background:#233445;border:1px solid #577080;border-radius:6px;padding:.5rem .8rem;margin:.25rem}
button[aria-pressed=true]{background:#285e59}button:focus-visible,summary:focus-visible{outline:3px solid #8ce3cc}footer{border-top:1px solid #577080;margin-top:2rem}</style>
<h1>Recursive Genesis</h1><p>XPO-027 · Offline evidence laboratory · synthetic / authority NONE</p>
<p><strong>Eight separate experiments: 420 experiment cases and 32 quadrature records.</strong>
These 452 heterogeneous records are not a performance score.</p>
<p>One harness executes existing protocols; their algorithms have not become a unified runtime.
XPO-026 performs actual fixture-file reads and records deterministic byte accounting.
The other experiments are numerical studies and simulations. None measures runtime latency or GPU memory.</p>
<nav aria-label="Filter experiments"><button type="button" data-filter="all" aria-pressed="true">All eight</button>
<button type="button" data-filter="simulation" aria-pressed="false">Simulations</button>
<button type="button" data-filter="numerical-and-simulation" aria-pressed="false">Numerical study</button>
<button type="button" data-filter="file-io" aria-pressed="false">Fixture file I/O</button></nav>
''' + "".join(cards) + '''
<footer><p><a href="index.json">Open manifest and source hashes</a></p>
<p>Check with <code>python3 scripts/genesis_lab.py check genesis-output</code> using the matching source.
Checking reruns all eight producers and the six existing separate oracles, including XPO-024 against the supplied XPO-023 baseline.</p>
<p>XPO-020 uses floating-point quadrature. Reproducibility here is scoped to identical source and a compatible Python/math runtime;
cross-platform byte identity has not been established. Hashes and replay do not establish external authenticity,
independent maintainer reproduction, physical validation or release authority.</p></footer>
<script>for(const button of document.querySelectorAll('button[data-filter]')){
button.addEventListener('click',()=>{for(const other of document.querySelectorAll('button[data-filter]')){
other.setAttribute('aria-pressed',String(other===button));}
for(const card of document.querySelectorAll('details[data-kind]')){
card.hidden=button.dataset.filter!=='all'&&card.dataset.kind!==button.dataset.filter;}});}</script></html>
''').encode("utf-8")


def verify_artifacts(artifacts, replay):
    # Snapshot the already bounded/parsed baseline; never give a verifier an
    # evidence-supplied path or a mutable input-directory path.
    with tempfile.TemporaryDirectory(prefix="xpo-027-verify-") as temporary:
        baseline = Path(temporary) / "XPO-023.json"
        baseline.write_bytes(artifacts["XPO-023.json"])
        for phase in PHASES:
            raw = artifacts[phase.artifact]
            if replay:
                fresh = canonical(strict_json(execute(phase.producer)))
                require(fresh == raw, phase.id + ": reference replay mismatch")
            if phase.oracle:
                extra = (baseline,) if phase.number == 24 else ()
                result = execute(phase.oracle, raw, extra, limit=4096)
                require(result == f"verified {phase.cases} cases\n".encode("ascii"),
                        phase.id + ": verifier result")


def snapshot(directory):
    require(directory.is_dir() and not directory.is_symlink(), "regular evidence directory required")
    require({path.name for path in directory.iterdir()} == EXPECTED_NAMES,
            "missing or unexpected artifacts")
    artifacts = {}
    size = 0
    for name in sorted(EXPECTED_NAMES):
        limit = (MAX_INDEX_BYTES if name == "index.json" else
                 MAX_REPORT_BYTES if name == "report.html" else MAX_ARTIFACT_BYTES)
        raw = read_regular(directory / name, limit)
        size += len(raw)
        require(size <= MAX_TOTAL_BYTES, "total evidence byte limit")
        artifacts[name] = raw
    return artifacts


def consistency(artifacts):
    index = index_for(artifacts)
    require(artifacts["index.json"] == canonical(index), "index or evidence mismatch")
    require(artifacts["report.html"] == report(index), "report mismatch")
    return index


def check(directory):
    artifacts = snapshot(Path(directory))
    index = consistency(artifacts)
    verify_artifacts(artifacts, replay=True)
    return index


def generate(destination):
    destination = Path(destination)
    require(not destination.exists() and not destination.is_symlink(), "destination already exists")
    destination.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".genesis-", dir=destination.parent))
    try:
        artifacts = {}
        total = 0
        for phase in PHASES:
            raw = canonical(strict_json(execute(phase.producer)))
            describe(phase, raw)
            total += len(raw)
            require(total <= MAX_TOTAL_BYTES, "total evidence byte limit")
            artifacts[phase.artifact] = raw
            (staging / phase.artifact).write_bytes(raw)
        verify_artifacts(artifacts, replay=False)
        index = index_for(artifacts)
        (staging / "index.json").write_bytes(canonical(index))
        (staging / "report.html").write_bytes(report(index))
        consistency(snapshot(staging))
        require(not destination.exists() and not destination.is_symlink(), "destination already exists")
        staging.rename(destination)
        return index
    finally:
        if staging.exists():
            shutil.rmtree(staging)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("generate", "check"))
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    try:
        index = generate(args.directory) if args.operation == "generate" else check(args.directory)
    except (ValueError, OSError) as error:
        parser.exit(1, f"Genesis refused: {error}\n")
    print(f'Genesis: {len(index["entries"])} experiments; 420 cases + 32 quadrature records; '
          'six separate oracles passed; authority NONE')


if __name__ == "__main__":
    main()
