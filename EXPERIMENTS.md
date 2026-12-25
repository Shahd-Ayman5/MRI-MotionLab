# Experiment record

Status on 2026-12-25. Result tables: `Output/summary.md` (`python -m experiments.summarize`).
Motion settings (10° about 'x') and tissue (Config U) are **provisional**, see
`DECISIONS_FOR_SUPERVISOR.md`. The success criteria SC1-SC4 apply only at 64³.

## Checklist

| # | Experiment | Data | Status |
|---|---|---|---|
| 1 | Small-N integration, all 11 scenarios | real Bloch, n = 16 (U, T) and 32 (U), 8 frames | done |
| 2 | Static Bloch against the analytical image | real Bloch, n = 16, 32; 64 Cartesian | done; 64³ SoS pending |
| 3 | Original baseline, Protocols F and C | Original, n = 16, 32, 8 frames | done, including 64³ with 100 frames |
| 4 | Pilot motion scenarios S1-S8 | real Bloch, 64³, 100 frames | Cartesian S1-S4 done; SoS running |
| 5-7 | Cartesian vs SoS, smooth vs non-smooth, instantaneous vs drift | from 3 and 4 | small N done; 64³ pending |
| 8 | Original vs Bloch | from 3 and 4 | small N done; 64³ pending |
| 9 | 64³ pilot evaluation | from 4 | Cartesian done; SoS pending |
| 10 | SC1-SC4 | from 9 | **no verdict yet**: needs SoS and decisions D0, D1, D5 |

## How to run

```bash
python -m experiments.acquire all --tissue U --theta 10 --axis x --n 16 --frames 8
python -m experiments.reconstruct --protocol C --source files --acq Output/acquisition --tissue U --scenarios all --n 16 --theta 10 --axis x
python -m experiments.reconstruct --protocol F --source original --scenarios all --n 16 --frames 8 --theta 10 --axis x
python -m experiments.static_validation --n 16 32 64
python -m experiments.bloch_vs_fourier --tissue U T --n 16 32 --frames 8 --theta 10 --axis x
python Bloch/profile_memory.py --n 32 --trajectory sos --json Output/benchmarks/bloch_profile.jsonl
```

`acquire` writes a `.npz.json` next to every file with settings, seed, versions, commit,
runtime and peak memory, and skips files that exist.

## Results so far

**Static validation.** Error against the analytical spoiled-GRE image, whole volume: Cartesian
0.14 %, 0.22 % and 0.34 % at n = 16, 32 and 64. SoS 0.2-0.3 % at n = 16 and 4.2 % (smooth) and
6.5 % (non-smooth) at n = 32. The simulated n = 32 SoS signal itself matches the model to 0.12 %
on the valid samples, so that error arises in the reconstruction from 56 spokes.

**Bloch adds no motion-dependent physics with the current settings.** See D0 in
`DECISIONS_FOR_SUPERVISOR.md`.

**Smooth vs non-smooth, small N (not SC3).** Bloch and Original agree on 3 of 4 pairs at
n = 16 and 32. The fourth, Cartesian instantaneous, is close to a tie in both pipelines.

**64³ Cartesian, real Bloch, 100 frames** (Protocol C, `C_files_U_n64_10deg_x_cartesian`).
Motion against own static, NRMSE in the mask, and Bloch against Original SSIM:

| Scenario | Bloch NRMSE | Original NRMSE | Bloch vs Original SSIM |
|---|---|---|---|
| S1 smooth, instantaneous | 0.4595 | 0.4423 | 0.910 |
| S2 smooth, drift | 0.3769 | 0.3577 | 0.923 |
| S3 non-smooth, instantaneous | 0.4605 | 0.4475 | 0.955 |
| S4 non-smooth, drift | 0.3323 | 0.3242 | 0.966 |

- SC3: both Cartesian pairs agree. The instantaneous pair is decided by 0.2 % (Bloch) and 1.2 %
  (Original). The table prints `sc3_met = False` because only 2 of the 4 pairs exist yet.
- SC4: all four are above 0.85. The static floor is 1.000, so they are 0.03-0.09 below it (D5).

## Runtime and memory

2 cores / 4 threads, 11.8 GB RAM, no GPU. Peak is resident memory of the whole process.

| Scan (Config U) | Readouts x samples | Runtime | Peak |
|---|---|---|---|
| Cartesian static, n = 32 | 1024 x 32 | 20 s | 485 MB |
| SoS static, n = 32, 100 spokes | 3200 x 90 | 165 s | 670 MB |
| Cartesian static, n = 64 | 4096 x 64 | 736 s | 913 MB |
| Cartesian motion (S1), n = 64 | 4096 x 64 | 1089 s | 944 MB |

- **Memory does not limit 64³ here.** The earlier out-of-memory failure did not recur with the
  existing groups of 8000 voxels, so `simulate` was not changed. Its original cause was not
  reproduced.
- Group size (1000 or 8000) and threads (2 or 4) changed runtime by up to 14 % at n = 32
  (`Output/benchmarks/bloch_tuning.jsonl`), one run each.
- **Time is the limit.** Cost grows roughly as voxels x readouts x samples, n^6. Scaling the 64³
  static Cartesian scan gives about 2.3 h at 96³ and 13 h at 128³ per scan, and
  several times more for SoS. These are estimates; neither size was run.
- 64³ scans from S2 on shared the CPU with other jobs, so their runtimes are not benchmarks.
