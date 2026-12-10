# XiPhiOmega — First Stream Handoff

A SHA-256-pinned First Mesh Handoff receipt supplies 1,000 ordered records. This research harness deterministically maps those receipts to synthetic matrix IDs and derives a vector from each prior output digest. The actual PhiStream PocketRotor file reader retrieves the selected FP32 matrix from a local synthetic safetensors shard, verifies the slice digest and returns a CPU tensor. This mapping is not what the Mesh router natively does, and no routing receipt grants execution authority.

## Reproduce

Use Python 3.14.0 with the existing PyTorch 2.10.0+cu128 runtime. Everything is CPU-only; no checkpoint, GPU, install, or network is required. Verify SHA256SUMS before running from the extracted archive. Avoid a separate PhiStream installation on the import path.

```text
python -B -m unittest discover -s tests -p test_pocketrotor_file_source.py -v
python -B stream-handoff.py
```

Compare stdout without the trailing line ending to replay-1.json. The script makes and cleans up its own temporary synthetic shard in this folder. The local PyTorch build warned that NumPy is unavailable; neither test needs it. Upstream unit tests: 6 passed. Pinned PhiStream commit: [3dbffe9](https://github.com/MichaelWave369/PhiStream/tree/3dbffe98092bb17843c6ed3d4ff6b129c71a7436), source paths and pins recorded in the receipt. The pinned Mesh input comes from XiPhiOmega First Mesh Handoff; exact draft PR #85 head is recorded in the receipt. Only the checked subset of PhiStream source is included with its MIT license.

## What passed

- 9,000 matrix-vector outputs per cold run agreed exactly with a separate integer scalar loop. A list-based LRU reference independently checked read counts. Three cold replays matched byte for byte.
- Seven refusal checks covered wrong Mesh digest, expert bounds, shape, matrix digest, byte budget, same-size payload corruption and truncation.
- The two initial runs intentionally did not continue after failing the input pin gate due to transcription errors. They performed no pocket reads. The subsequently corrected pin was checked against the retained Mesh SHA-256; the guard stayed unchanged. Raw failed logs remain local; this archive includes a sanitized preflight record.
- Per 1,000 items, a four-matrix cache reduced application payload reads from 128,000 bytes to 96,000 for digest-spread, 42,240 for the hot-four trace, and 2,048 for the clustered trace. Sixteen cached matrices reduced all three to 2,048 bytes. These are verified application read bytes, not physical disk traffic, wall-clock speed, process RSS or model performance. The LRU is the research adapter's, not a benchmark of PhiStream's native cache policy. All weights and routes here are synthetic.
