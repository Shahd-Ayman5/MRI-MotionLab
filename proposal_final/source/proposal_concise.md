# Abstract
Patient motion during magnetic resonance imaging (MRI) creates artifacts that depend on the motion and on the order in which k-space is sampled. Schauman et al. [@schauman] studied these interactions in 3D MRI with a Fourier-domain simulation that does not model magnetization dynamics. MRI MotionLab asks whether the same artifact patterns and sampling-dependent trends appear when the signal comes from a Bloch-equation-based simulation.

Two pipelines image one 3D Shepp-Logan phantom at 64³. The *Original* pipeline follows the authors' published code. The *Bloch* pipeline simulates a 3D spoiled gradient-echo scan in MRzero while the phantom rotates. Eight pilot scenarios combine Cartesian or Stack-of-Stars (SoS) sampling, smooth or non-smooth ordering, and instantaneous or drift rotation of ±10° about x. Images are compared by normalized root-mean-square error (NRMSE) and structural similarity (SSIM).

All eight scenarios are complete for uniform (Config U) and tissue-dependent (Config T, exploratory) relaxation times. Bloch Config U and Original images agree to 0.3% NRMSE without motion and differ by 7.2–12.8% with motion (SSIM 0.910–0.966). Both pipelines agree on which ordering gives the larger error in four of four comparisons, one of them nearly tied, so criterion SC3 is met. Criterion SC4 has no verdict because one of its two conditions has no agreed limit. Signal-level checks, which do not yet cover the 64³ SoS or Config T scans, indicate that the remaining differences come mainly from how each pipeline moves the phantom, not from motion-dependent spin physics. Blinded rating (SC2) and the 18-scenario reproduction at 130³ (SC1) remain to be done, so the primary hypothesis is undecided.

**Keywords:** MRI simulation; motion artifacts; k-space sampling; Bloch equations; Stack-of-Stars; image reconstruction.

# Introduction
A 3D MRI scan fills k-space, the spatial-frequency domain of the image, through thousands of successive readouts. If the head moves during the scan, the readouts describe the object in different poses, and reconstruction turns this inconsistency into blurring, ghosting, streaking or noise-like patterns. The problem is practical, because pediatric patients in particular may move by large angles during a scan [@schauman].

The effect of a movement depends on which samples are acquired before and after it. The centre of k-space carries most of the image energy, and the periphery carries edges and fine detail. Two properties of the scan control this: the **trajectory**, the geometric path through k-space, and the **ordering**, the temporal sequence in which lines or spokes are acquired.

**Problem.** Schauman et al. [@schauman] examined 18 combinations of trajectory, ordering and motion by transforming a digital phantom for each motion frame and sampling its Fourier transform. Magnetization dynamics, relaxation and sequence timing are outside that model, and spin-history effects are ignored under the assumption of non-selective excitation. It is therefore not established how far the reported patterns and trends persist when signal formation follows the Bloch equations.

**Significance.** Simulation allows motion to be prescribed exactly and always provides a motion-free reference, but its value depends on knowing which simplifications matter. If both models give the same trends, the simpler one is supported for this class of question. If they differ, the cause may be spin physics, tissue contrast, the numerical motion model or reconstruction, and this study is designed to examine these separately. It is a digital-phantom study without human participants, and it makes no claim of clinical validity.

# Aim, research questions and objectives
**Aim.** To determine whether the motion-sampling interactions reported by Schauman et al. are reproduced by a Bloch-equation-based simulation of a 3D spoiled gradient-echo scan, and to characterize any differences.

- **RQ1.** Do the two simulations of the same scan agree when the object does not move?
- **RQ2.** With motion, do both pipelines rank smooth and non-smooth ordering in the same way?
- **RQ3.** How closely do the motion-corrupted images agree, and where do the remaining differences come from?
- **RQ4 (exploratory).** How do tissue-dependent relaxation times change contrast and measured artifact severity?

**Primary hypothesis (H1).** With the same motion profiles and trajectories applied during acquisition, the Bloch-based model reproduces the main qualitative artifact patterns and sampling-dependent trends of the reference study for the pilot scenarios. H1 is supported only if success criteria SC2, SC3 and SC4 (Section {S:criteria}) are all met. Table {T:objectives} gives the status of the objectives.

::table objectives|700,4400,3926|Project objectives and their status at the time of writing.
No.|Objective|Status
O1|Reproduce the 18 reference scenarios with the authors' code and extract motion profiles, trajectories and timing|**Partly complete.** Integrated and run for the 8 pilot scenarios at 64³. No record of the 18-scenario run at 130³ exists
O2|Confirm that MRzero Core can serve as the Bloch simulator|**Complete at 64³.** Runs at 96³ and 128³ were estimated, not performed
O3|Implement a 3D spoiled gradient-echo scan with Cartesian and SoS trajectories and synchronized motion|**Complete**
O4|Reconstruct both data sets with the same methods and compare them on the 8 pilot scenarios|**Partly complete.** NRMSE and SSIM are done. Blinded visual rating is outstanding
O5|Explore how Bloch-based modelling changes the artifacts; extend to Kooshball and realistic motion if time allows|**Partly complete.** Exploratory Config T runs are done at 64³. Extensions are not started
::end

# Related work
**Motion and sampling.** Ghosting is usually associated with Cartesian trajectories and streaking with radial ones, but the literature rarely goes beyond such general statements [@schauman]. Sampling strategies that reduce motion effects include repeated sampling of the k-space centre, golden-angle spoke ordering, and incoherent Cartesian ordering such as DISORDER [@schauman].

**The reference study.** Schauman et al. [@schauman] combined three trajectories (Cartesian, SoS, Kooshball), two orderings and three motion types (instantaneous, drift, realistic) on a 130³ Shepp-Logan phantom with 100 motion frames, and added in vivo scans. They identified nine artifact categories. They concluded that artifact type and severity depend strongly on how motion states are distributed in k-space, and that radial trajectories are not always more benign than Cartesian ones. The simulations were assessed visually, without quantitative image metrics.

**Bloch simulation.** MRzero [@mrzerocore] simulates complete pulse sequences, accepts the open Pulseq format [@pulseq], and allows the object to move during the sequence.

**Research gap.** In the literature reviewed for this proposal, we did not find a scenario-by-scenario comparison of the reference model with a Bloch simulation that uses the same phantom, motion, sampling and reconstruction.

# Methodology
## Overview and scenarios
Every scenario follows the same steps: phantom, scan with motion, reconstruction and comparison. The *Original* pipeline follows the paper's Fourier method and is the baseline. The *Bloch* pipeline gives the main results. Both use the same phantom, trajectory, readout order and motion. Two trajectories, two orders and two motion types give 2 × 2 × 2 = 8 scenarios (Table {T:scenarios}). Cartesian orderings share one motion-free reference scan (S9), and each SoS ordering has its own, because its spoke angles differ.

::table scenarios|3000,1900,1700,2426|Pilot scenarios at 64³ (±10° about x, 100 frames). All eleven scans were simulated in Config U and in Config T.
Trajectory and order|Instantaneous|Drift|Static reference
Cartesian, smooth|S1|S2|S9 Cartesian
Cartesian, non-smooth|S3|S4|S9 Cartesian
Stack-of-Stars, smooth|S5|S6|S9 SoS smooth
Stack-of-Stars, non-smooth|S7|S8|S9 SoS non-smooth
::end

## 3D phantom
The object is the 3D Shepp-Logan phantom, generated with the same SigPy [@sigpy] function as in the paper, which used 130³. Here a 49³ phantom is zero-padded to 64³ (field of view 0.2 m, 3.125 mm voxels). Every voxel has a tissue label with a proton density (PD), T~1~ and T~2~ (Table {T:tissue}, Figure {F:maps}). T~2~′ is 100 ms everywhere. Two configurations share the PD map:

- **Config U (uniform):** the same T~1~ and T~2~ in every tissue, so contrast comes from PD only, as in the reference model. It is the basis for SC4. Its values are provisional.
- **Config T (tissue-dependent, exploratory):** 3 T values from Stanisz et al. [@stanisz], so contrast also depends on relaxation. The outer shell uses their skeletal-muscle values, because that study reports no fat, bone-marrow or scalp values at 3 T.

::table tissue|2626,1200,1200,2000,2000|Tissue structures and relaxation times at 64³.
Structure|Voxels|PD|Config U: T~1~ / T~2~ (ms)|Config T: T~1~ / T~2~ (ms)
Skull / scalp|3,851|1.0|1000 / 100|1412 / 50
White matter|24,871|0.2|1000 / 100|1084 / 69
Gray matter|1,355|0.3|1000 / 100|1820 / 99
Ventricles (no signal)|1,594|0.0|–|–
::end

::figure maps|fig_phantom_maps.png|6.1|Phantom maps at 64³. PD is identical in both configurations. In Config U, T~1~ and T~2~ are flat (1000 and 100 ms).

## Bloch simulation and pulse sequence
PyPulseq builds a 3D spoiled gradient-echo (GRE) sequence (RF pulses, gradient waveforms and ADC events) in the Pulseq format [@pulseq]. MRzero Core [@mrzerocore] simulates it on the phantom and returns the k-space signal (Figure {F:sequence}). The main settings are TR = 8 ms, TE = 2 ms and a flip angle of 15°, as in the in vivo scans of the paper.

- **RF excitation:** a 100 µs non-selective rectangular pulse excites the whole volume.
- **RF spoiling:** the phase of pulse n follows Equation {E:rfphase}, with increment ψ = 117°.
- **Gradient spoiling:** a spoiler gradient follows each readout and dephases leftover transverse magnetization.
- **Dummy repetitions:** 300 repetitions (2.4 s) without acquisition bring the magnetization to steady state, with the head in its first pose.
- **Cartesian encoding:** G~x~ is the readout, G~y~ the phase encoding and G~z~ the partition encoding, giving parallel lines of 64 samples (20 µs dwell time).
- **SoS encoding:** G~x~ and G~y~ share the readout as sin θ and cos θ for a spoke at angle θ from the k~y~ axis, and G~z~ is the partition encoding. Each spoke has 181 samples (10 µs dwell time, twofold oversampling).

::eq rfphase

::figure sequence|copy_sequence_schematic.png|5.7|One repetition of the Cartesian (left) and SoS (right) sequences. The printed ADC durations (1.36 and 1.89 ms) are slightly longer than the windows in the code (1.28 and 1.81 ms), and the spoke angle is drawn from k~x~, whereas the code measures it from k~y~.

All results use *ideal* spoiling: the remaining transverse magnetization is set to zero before every pulse. The steady-state signal of a static voxel is then given by Equation {E:gre}, where E~1~ = exp(−TR/T~1~) and α is the flip angle. B~0~ and B~1~ are uniform, and there is one uniform receive coil and no noise.

::eq gre

## Motion model
The head moves as one rigid object. A pose has three translations and three rotations (t~x~, t~y~, t~z~, r~x~, r~y~, r~z~), with R = R~z~R~y~R~x~ about the volume centre. The array order is z, y, x, so rotation about x is stored in r~z~. Table {T:modes} lists the motion modes. The main runs use rotation only: θ = 10° about x (nodding) in F = 100 frames, with the jump at 0.5 of the frames and no time shift. The size and axis still need supervisor approval.

::table modes|1700,4726,2600|Motion modes of the project.
Mode|What the head does|Main 64³ runs
Static|No motion; the reference image|S9
Instantaneous|Holds −θ, then jumps to +θ (a change of 2θ)|S1, S3, S5, S7
Drift|Rotates steadily from −θ to +θ|S2, S4, S6, S8
Realistic|Rotations and translations from a JSON file|Not used
::end

The two profiles are given in Equation {E:motion} for frame f = 0, …, 99, and Figure {F:motion} shows them against readout number. A frame covers 41 Cartesian lines or 2 spokes (128 readouts), and the head is still within each frame. In S1, for example, the first 2,050 lines see −10° and the remaining 2,046 see +10°.

::eq motion

::figure motion|copy_motion_profiles.png|4.0|Motion profiles by motion frame (top) and by readout for Cartesian (middle) and SoS (bottom) sampling.

## How motion is applied: Original and Bloch
This is the essential difference between the pipelines (Figure {F:apply}, Table {T:pipelines}). **Original changes the values on a fixed grid. Bloch keeps the values and moves the voxels.** The two would therefore differ under rotation even without spin physics.

::figure apply|fig_motion_application.png|5.9|How motion enters each pipeline. The small images are schematic (coarse grid, exaggerated 20° rotation) and are not simulation results.

::table pipelines|2300,3363,3363|Original and Bloch pipelines. Both use the same rotation angles and readout order, and both apply motion before reconstruction.
Property|Original (authors' Fourier model)|Bloch (MRzero simulation)
What is rotated|The phantom image (PD only)|The voxel coordinates
PD values|Change (resampled)|Stay the same
Interpolation|Yes, cubic spline|No
When motion is applied|Before the Fourier transform, once per frame|During the simulation, at every readout
How k-space is formed|FFT or non-uniform FFT (NUFFT) of each rotated image|Sum of the signals from all voxels
TR, T~1~, T~2~ effects|Not included|Included
::end

Equation {E:original} gives the Original signal, where ρ is the PD image and T~f(j)~ the interpolated rotation in the frame of sample j. With ideal spoiling, the Bloch signal is expected to approach Equation {E:pointmodel}, where w~v~ is the steady-state signal of voxel v at rest position **r**~v~. Equation {E:pointmodel} does not generate the Bloch data. It is an independent prediction without spin dynamics, used in Section {S:signalcheck}.

::eq original

::eq pointmodel

## MRI acquisition and sampling order
Each readout is one line or spoke of k-space, acquired in one TR. For each one, the trajectory sets *where* it samples k-space, and the motion frame sets *which head pose* applies. Smooth and non-smooth orders read the same Cartesian lines, or the same number of spokes, in a different sequence:

- **Cartesian** (4,096 lines): regular line order, or a fixed shuffle (seed 0).
- **SoS** (200 spokes × 64 k~z~ levels = 12,800 readouts): +0.9° per spoke, or the tiny golden angle 180°/(1.618 + 2) ≈ 49.75° per spoke.

With motion, the order changes how head poses spread across k-space (Figure {F:order}). Smooth order gives large connected regions of one pose, and non-smooth order mixes the poses.

::figure order|fig_acquisition_order.png|5.3|Readout order (top) and head angle for instantaneous (middle) and drift motion (bottom) at each k-space position, drawn from the 64³ acquisition files. Cartesian: k~y~–k~z~ plane. SoS: k~x~–k~y~ plane at the central partition.

About 21% of SoS samples lie beyond the Cartesian k-space limit, where MRzero cannot represent the signal at this voxel size. They are marked *invalid*. SoS scans take about three times as long as Cartesian scans (102.4 s against 32.8 s), so trajectories are *not* compared at equal scan time.

## Reconstruction
Figure {F:recon} shows the steps. **Cartesian** data need one direct 3D inverse Fourier transform. **SoS** data are solved iteratively in each k~z~ partition by Equation {E:ls}, where A is the NUFFT operator, y the measured samples and λ = 10⁻⁶ (20 conjugate-gradient iterations from zero, oversampling 1.25, kernel width 4). An inverse Fourier transform along k~z~ completes the volume. This follows the authors' code and replaces the density-compensated gridding planned in the earlier proposal.

::eq ls

::figure recon|fig_reconstruction_flow.png|5.9|Reconstruction steps for both trajectories, and preparation of the images for evaluation.

Two protocols are kept separate. **Protocol F (faithful)** applies the authors' reconstruction to Original data only, with all samples, to check the baseline. **Protocol C (common)** applies one project reconstruction to both pipelines, with valid samples only, and is used for every Bloch-Original comparison. In tests at 16³ and 32³ the project's SoS reconstruction is recorded as identical to the authors' for identical coordinates, and within 3.8 × 10⁻⁴ of the image maximum for the stored single-precision coordinates.

# Evaluation
## Preparation and metrics
**Mask.** One mask is used for all images. It is built from the original phantom, never from reconstructions: the head region in all motion poses plus a one-voxel margin (37,653 voxels, 14.4% of the volume).

**Intensity scaling.** Within a pipeline, one factor from the static image (1 / 99th percentile inside the head) scales the static and motion images. Between pipelines, one least-squares factor from the static pair is reused for all motion images of that sampling. Motion images are never scaled individually.

**Metrics.** NRMSE (Equation {E:nrmse}) measures the numerical error between a magnitude image x and a reference r inside the mask Ω; lower is better. SSIM (Equation {E:ssim}) measures structural similarity from local means μ, variances σ² and covariance σ~xr~ (3D Gaussian window, σ = 1.5 voxels, C~1~ = 0.01², C~2~ = 0.03²); higher is better. NRMSE over the whole field of view is a secondary metric. *Artifact severity* compares a motion image with the static image of its own pipeline. *Cross-pipeline agreement* compares Bloch with Original for the same scenario.

::eq nrmse

::eq ssim

## Success criteria {#S:criteria}
The criteria in Table {T:criteria} were defined in the earlier project proposal, before the Bloch runs. Two decisions are open: no limit has been set for "not substantially lower" in SC4, and no tie tolerance has been set for SC3.

::table criteria|750,4476,3800|Success criteria and their present status.
No.|Criterion|Status
SC1|The authors' code reproduces the artifact patterns of the paper for all 18 reference scenarios at 130³, judged visually|**Not evaluated.** No record of the run or of a completed rating was found
SC2|In at least 7 of 8 pilot scenarios, the dominant artifact in the Bloch image matches the Original image, rated blind by two team members|**Not evaluated.** No blinded ratings have been recorded
SC3|For each trajectory and motion type, both pipelines agree on which ordering gives the higher artifact NRMSE (4 of 4 pairs)|**Met, 4 of 4** (Config U, Protocol C). One pair is nearly tied
SC4|Cross-pipeline SSIM for Config U is at least 0.85 (provisional) *and* not substantially lower than the static SSIM|**No verdict.** The first condition is satisfied in 8 of 8 scenarios; the second has no defined limit
H1|SC2, SC3 and SC4 are all met|**Not yet decided**
::end

# Results
All main results are from the completed 64³ runs with 100 motion frames under Protocol C (Table {T:key}). Tests at 16³ and 32³ are labelled.

::data key

## Validation and static agreement
On a 16³ phantom, MRzero matched analytical solutions for excitation, relaxation and the approach to steady state with a largest recorded error of 2 × 10⁻⁶ of the total PD. At 64³, static Bloch images match the image predicted by Equation {E:gre} to within 1% over the whole field (0.34–0.71% in Config U, 0.48–0.80% in Config T) and 0.32% inside the head.

Without motion, Bloch Config U and Original images are almost identical (NRMSE 0.28–0.30%, SSIM 1.000), which answers RQ1 for Config U. Config T differs from the Original by 10.5–10.6% NRMSE even without motion, because the tissue contrast differs. Gray matter has a higher PD than white matter but a longer T~1~, so the gray-to-white signal ratio falls from 1.50 in Config U to 0.97 in Config T, and the inner region almost blends into the tissue around it.

## Effect of motion on k-space
Figure {F:kspace} shows how much motion changes each k-space sample. With smooth order the changed samples form connected regions, and in S2 and S6 a band acquired near 0° stays almost unchanged. With non-smooth order, differently affected samples are interleaved. Rotation about x leaves the k~x~ axis in place, so SoS changes are small along k~y~ = 0.

::figure kspace|copy_kspace_difference.png|4.9|Relative change of k-space samples caused by motion (Bloch, Config U, 64³). Top: Cartesian, plane k~x~ = 0. Bottom: SoS, plane k~z~ = 0. The rows show different planes and should not be compared point by point.

## Motion artifacts in the images
Figure {F:grid} shows all scenarios, and Table {T:artifacts} lists the artifacts visible in the Bloch images. The motion artifacts look alike in the Original, Bloch U and Bloch T images. These observations are preliminary and unblinded, and they do not replace the rating required by SC2.

::figure grid|fig_all_scenarios.png|6.1|Central sagittal slices of all motion scenarios on a common intensity scale (Protocol C, 64³).

::table artifacts|1100,4326,3600|Artifacts expected from the reference study [@schauman] and team observations in the central sagittal Bloch images (unblinded).
Scenario|Expected categories|Observed in the Bloch images
S1|Superposition or blurring; lines at edges; ringing|Blurred edges, ripples
S2|Edge wobbles|Edge halo, mild ripples
S3|Noise-like in the phase-encoding plane; ghosting|Noise-like, blurred edges
S4|As S3|Noise-like, sharper edges
S5|Superposition; streaking; lines; distortion|Blurred edges, uneven dark spot
S6|Superposition; streaking; lines; distortion|Broken edges, streaks
S7|Superposition; noise-like; ghosting|Blurred edges, faint ripples
S8|Superposition; noise-like; ghosting|Slight edge blur, fine texture
::end

## Artifact severity and SC3
Four observations hold for Original, Config U and Config T data alike (Table {T:key}):

1. **Drift gives lower NRMSE than instantaneous motion** for the same sampling, by 18–30% in Config U.
2. **For SoS, non-smooth ordering gives lower NRMSE**, by 18% for instantaneous motion and 30% for drift in Config U. SSIM and whole-field NRMSE support this ranking.
3. **For Cartesian instantaneous motion, the orderings are nearly tied** in masked NRMSE.
4. **For Cartesian drift, the ranking depends on the metric.** Masked NRMSE favours non-smooth ordering, but SSIM and whole-field NRMSE (Table {T:extra}) favour smooth ordering.

Compared with the Original, NRMSE against the static image is 1.5–5.7% higher in Config U and 1.7–6.2% lower in Config T, and SSIM is 0.03–0.08 lower in both. Both pipelines identify the same ordering as worse in all four pairs (Table {T:sc3}), so **SC3 is met for Config U**. The Cartesian instantaneous pair needs caution, because its values differ by only 1.2% in the Original and 0.2% in Bloch.

::data sc3

Protocol F gives the same ranking on Original data. Excluding invalid samples in Protocol C raises the NRMSE by 0.029 (S5) and 0.027 (S6), and by less than 0.001 in S7 and S8. Cartesian results are identical (Table {T:extra}).

## Cross-pipeline agreement and SC4
With motion, Bloch Config U and Original images differ by 7.2–12.8% NRMSE, with SSIM of 0.910–0.966. All eight scenarios exceed the provisional 0.85 target, but they lie 0.034–0.090 below the static SSIM of 1.000. Whether this is "substantially lower" cannot be decided without an agreed limit, so **no verdict on SC4 is reported**. The differences are concentrated at the skull edge and in fine patterns around it (Figure {F:crossdiff}).

::figure crossdiff|fig_bloch_minus_original.png|6.0|Difference between Bloch and Original motion images on the common intensity scale (Protocol C, 64³).

**Config T (exploratory).** Config T gives lower artifact NRMSE than Config U in all eight scenarios, by 0.023–0.037, and agrees with the Original on ordering in four of four pairs. Its cross-pipeline SSIM is lower (0.877–0.946), but so is its static SSIM (0.944). Relative to that static value, SSIM changes by between −0.067 and +0.002. The SC4 target is not applied to Config T.

## Source of the pipeline differences {#S:signalcheck}
Simulated Bloch signals were compared with the moving-voxel Fourier prediction of Equation {E:pointmodel}, after fitting one complex scale factor per scan (Table {T:signal}). In every scan tested the residual is at most 0.27%, far below the 7.2–12.8% image difference between the pipelines. The 64³ SoS scans and all 64³ Config T scans have not been tested.

::table signal|3500,1800,1900,1826|Residual between simulated Bloch signals and the moving-voxel prediction (valid samples). The 16³ and 32³ scans used 8 motion frames.
Data|Scans tested|Readouts checked|Relative residual
16³ (Config U and T) and 32³ (Config U), both trajectories|33|All|0.09–0.27%
64³ Cartesian, Config U|5|128 per scan|0.16–0.17%
64³ SoS, Config U; all 64³ Config T|Not tested|–|–
::end

## Extra test: motion sweep
A quick test at 32³ (Config T, Cartesian, smooth) applied motion to a finished static Bloch image, so it does not re-run the Bloch simulation and is not part of the main runs. NRMSE grows with rotation size about every axis, and drift gives lower values than an instantaneous jump (Table {T:sweep}). For a 10° jump about x, changing the jump time (0.5 or 0.1 of the frames) and the time shift (0, 0.25 or 0.40) gives NRMSE of 0.526, 0.558 and 0.533, and of 0.558, 0.550 and 0.557.

::table sweep|1526,1250,1250,1250,1250,1250,1250|Motion sweep at 32³: whole-volume NRMSE against no motion. These values must not be compared with the 64³ masked results.
Rotation axis|Jump, 1.5°|Jump, 5°|Jump, 10°|Drift, 1.5°|Drift, 5°|Drift, 10°
x|0.193|0.475|0.526|0.133|0.343|0.441
y|0.174|0.462|0.578|0.092|0.271|0.433
z|0.190|0.490|0.589|0.127|0.341|0.485
::end

# Discussion
**Agreement with the reference study.** The Bloch images show artifact types that resemble those of Schauman et al. [@schauman], and both pipelines give the same ordering trends. This suggests that, under these conditions, the distribution of motion states in k-space shapes the artifacts more than the choice between the two signal models. The interpretation is preliminary until the blinded rating is complete. Both the highest error (S5) and the lowest (S8) belong to SoS scans, consistent with the reference study's caution that radial sampling is not always more benign.

**Ordering.** With smooth ordering each pose occupies a connected part of k-space, which gives coherent artifacts such as displaced edges. With non-smooth ordering the poses are interleaved and the error spreads into noise-like patterns. Because every spoke crosses the k-space centre, spreading the poses may also reduce the error there for SoS. These explanations fit the data but were not tested independently, and they should not be read as general principles of MRI.

**Source of the differences.** The evidence does not support interpreting the Bloch-Original differences as motion-dependent spin physics. The pipelines agree to 0.3% without motion, and the Bloch signals tested match a moving-voxel model without spin dynamics to within 0.27%. The most plausible source is the *numerical motion model*: interpolation on a grid against off-grid points. This is expected here, because with ideal spoiling, uniform fields, a non-selective pulse and a uniform coil, a voxel's steady-state signal does not depend on its position. The conclusion is limited by the untested 64³ SoS and Config T scans.

**Tissue contrast and metrics.** The static Config T difference (about 10.6% NRMSE) is close to its total difference with motion (11.9–15.1%), so lower agreement in Config T must not be read as a different motion artifact. The lower artifact NRMSE in Config T may reflect its lower skull-to-white-matter signal ratio (about 4.0 against 5.0), but this was not tested separately. Masked NRMSE is dominated by the bright skull, whole-field NRMSE includes the background, and SSIM is sensitive to local structure. SC3 should therefore be cited together with its metric.

# Limitations
- **Idealized physics.** B~0~ and B~1~ non-uniformity, coil sensitivities, noise and residual echo pathways are excluded. Motion-dependent spin physics is not expected under these conditions, so its absence is not evidence that it is unimportant in practice.
- **Digital phantom.** The phantom is piecewise constant with a thin, bright shell. Results may not transfer to anatomical images.
- **One motion setting and resolution.** Only ±10° about x at 64³ was tested. Other angles and axes, translation, realistic motion and the effect of resolution (the reference study uses 130³) were not.
- **No repeated runs.** Each scenario was simulated once, with one random permutation for non-smooth Cartesian ordering. No statistical uncertainty is reported, and small margins need caution.
- **Unequal sampling.** SoS and Cartesian scans differ in number of readouts and scan time.
- **Discrete motion.** The pose is constant within a readout and changes in 100 steps.
- **Mixed hardware.** In Config U, S6, S7, S8 and the non-smooth SoS reference ran on a GPU and the others on a CPU. All Config T scans ran on a GPU. CPU and GPU signals agreed to 7 × 10⁻⁶ in two scans at 16³, but no comparison was recorded at 64³.
- **Incomplete evidence.** SC1 and SC2 have not been evaluated, and SC4 lacks a defined limit.

# Expected contributions and future work
The project is expected to contribute:

- a controlled comparison of Fourier-domain and Bloch-based motion simulation *(completed for eight scenarios at 64³)*;
- a quantitative extension of the visually assessed reference study through NRMSE and SSIM *(completed for the pilot)*;
- evidence on the source of simulator differences *(preliminary; the 64³ SoS and Config T checks are outstanding)*;
- a reusable, documented software pipeline *(completed for the pilot scope)*;
- a blinded evaluation of artifact patterns *(planned)*.

Table {T:future} separates the work needed to complete the planned study from optional extensions.

::table future|1400,4500,3126|Remaining and future work.
Priority|Task|Purpose
Required|Supervisor decisions: motion magnitude and axis, Config U values, the SC4 limit, treatment of near ties in SC3|Finalize settings and criteria
Required|Blinded rating of the 8 scenarios by two team members|Evaluate SC2
Required|Run and rate the 18 reference scenarios at 130³ with the authors' code|Evaluate SC1
Required|Signal-level check of the 64³ SoS and Config T scans|Complete Section {S:signalcheck}
Recommended|Apply one common motion model in both pipelines|Test the proposed source of the differences
Recommended|Repeat at ±1.5° and ±5°, about y and z, and with several random orderings|Assess generality and uncertainty
Extension|Add B~0~ or B~1~ non-uniformity, coil sensitivities, or RF spoiling with echo pathways|Study motion-dependent physics
Extension|Kooshball sampling and realistic motion with translation|Cover the remaining scenarios
Extension|96³ and 128³ runs (estimated 2.3 h and 13 h of CPU time per static Cartesian scan)|Assess the effect of resolution
::end

# Conclusion
MRI MotionLab has implemented a Bloch-based counterpart to the Fourier simulation of Schauman et al. and compared the two on eight scenarios at 64³. In Config U the pipelines agree to 0.3% NRMSE without motion. With ±10° rotation about x, they agree on the worse ordering in four of four comparisons, one nearly tied, with SSIM of 0.910–0.966. Non-smooth ordering lowered the error for SoS sampling, while the Cartesian result was nearly tied or depended on the metric. The remaining differences are most plausibly explained by how each pipeline moves the phantom and do not demonstrate new motion-dependent spin physics. The results are consistent with using the simpler Fourier model to study ordering trends within the tested conditions, but H1 remains open until the blinded rating is complete and the SC4 limit is agreed.

# Data and code availability
Results are in the project repository under `recon/results/runs/`, in `C_files_U_n64_10deg_x`, `C_files_T_n64_10deg_x` and `F_original_n64_10deg_x_F100`. The reference code is available from its authors, and its data are on Zenodo [@schauman].

::references

# Appendix A. Additional results {#S:appA}
Table {T:extra} gives the secondary metric and the Protocol F check, and Figure {F:motiondiff} shows the change caused by motion in every scenario.

::data extra

::figure motiondiff|fig_motion_minus_static.png|5.1|Difference between motion and static magnitude images, Bloch Config U, 64³. Red means brighter with motion. The colour range is 2.5 times wider than in Figure {F:crossdiff}.
