# First Interpreter: XiPhiOmega → Altermath ABL R0

This candidate connects the original ΦMirror decimal Gear to the actual pinned Altermath ABL interpreter. It is an offline research adapter, not a live service or a production integration.

- XiPhiOmega baseline: `2e2b2e85583d586f918d2875a3fb786298e5a715` (draft PR #83).
- Altermath source: [pinned commit](https://github.com/MichaelWave369/Altermath/tree/9506ff78dec6e14b5006039b87cc34aba33d0bc9), `src/abl-belt.mjs` at SHA-256 `3eed0a6389855d2bdf645ef6d3fd263933d19d151c6bf20c4c18a4ac0aad3a22`. Included unmodified with its MIT license and pinned upstream tests.
- Python 3.14.0 calls the existing decimal Gear and compares 1,000 six-digit outputs against scaled integer arithmetic. Node 24.12.0 loads the source only after verifying its SHA-256, using the exact checked in-memory bytes.
- Each six-digit block becomes 24 bits using binary-coded decimal, so leading zeroes survive. The fixed ABL program navigates to one pocket, observes and invokes the existing count-ones Gear, folds with an exact residual, unfolds and returns. No user-provided programs, live endpoints, credentials, or execution authority.
- The independent expected-route/hash reconstruction checked 8,000 native steps. The eight refusal checks are named in each receipt. Three cold adapter replays produced byte-identical evidence. The 11 upstream tests passed separately.
- The BCD round trip does not measure compression: ABL retains the residual. All 1,000 native final heads are equal because the native step chain describes the operations, not the values. The outer receipt separately binds the exact input fixture and ordered outputs. Neither digest authenticates an operator or grants authority.
- The upstream suite's wall time is observational. Node's version is intentionally part of the replay receipt. No other upstream integration is claimed.

## Reproduce offline

From this extracted folder, with the PR #83 source present as a separate checkout:

```powershell
$xi = 'C:\path\to\XiPhiOmega'
$utf = [Text.UTF8Encoding]::new($false)
$fixture = python -B make-fixture.py $xi
if ($LASTEXITCODE -ne 0) { throw 'Fixture regeneration failed' }
[IO.File]::WriteAllText((Join-Path (Get-Location) 'regenerated.json'), $fixture, $utf)
if ((Get-FileHash regenerated.json).Hash -ne (Get-FileHash fixture.json).Hash) { throw 'Fixture differs' }
node --test tests/abl-belt.test.mjs
node adapter.mjs src/abl-belt.mjs regenerated.json altered-abl.mjs
```

The last command verifies the tampered source is refused without loading it, then prints the canonical one-line receipt retained in `replay-1.json`. Compare stdout without its line ending. Check files against `SHA256SUMS` before replay.
