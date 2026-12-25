# Environment

One Python 3.12 environment runs every part of the project: phantom, Bloch
simulation, motion, k-space acquisition, reconstruction, the Original baseline and
all tests.

## Setup

```bash
python3.12 -m venv .venv
# Windows: .venv\Scripts\activate     Linux/macOS: source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt        # or requirements-lock.txt for exact versions
```

`requirements.txt` lists what the project imports directly. `requirements-lock.txt`
holds the exact versions the full test suite and the experiments in
`EXPERIMENTS.md` were run with:

| Package | Version | Used by |
|---|---|---|
| MRzeroCore | 1.4.0 | Bloch simulation, phantom export |
| torch | 2.16.0 (CPU build) | MRzeroCore |
| pypulseq | 1.5.0.post2 | sequence building |
| sigpy | 0.1.27 | Original baseline (authors' reconstruction), reference tests |
| numba | 0.68.1 | sigpy |
| numpy / scipy | 2.5.5 / 1.18.1 | everything |
| scikit-image | 0.26.0 | SSIM, phantom |
| pandas | 3.1.2 | motion tables, result tables |
| matplotlib | 3.11.2 | figures |
| psutil | 7.2.2 | memory profiling |

On Windows, PyPI installs the CPU build of torch. The simulation does not need a GPU.
For a CUDA build, install torch first from https://pytorch.org, then the rest.

Optional GPU run (NVIDIA only), in its own environment `.venv-gpu` with
`torch==2.16.0+cu132` from https://download.pytorch.org/whl/cu132 and the other packages
as in `requirements-lock.txt`. The GPU is used only when `BLOCH_DEVICE=cuda` is set:

```powershell
$env:BLOCH_DEVICE = "cuda"
.venv-gpu\Scripts\python.exe -m experiments.acquire S6 --tissue U --theta 10 --axis x --n 64 --frames 100
```

The `.npz.json` file next to each result records the device.

## Check

```bash
python -m pytest phantom/tests motion/tests kspace/tests recon/tests -q
cd Bloch && python -m unittest test_bloch -v
```

The authors' GitLab repository is needed only for one optional reference test
(V1 in `recon/VALIDATION.md`). Point `AUTHORS_REPO` at a local clone to enable it.
Without it, that test is skipped.
