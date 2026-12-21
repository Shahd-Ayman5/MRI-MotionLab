"""Plots (matplotlib, saved as PNG)."""
import numpy as np

_LABELS = ["tx (vox)", "ty (vox)", "tz (vox)", "rx (deg)", "ry (deg)", "rz (deg)"]


def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


def _plot_poses(x, poses, xlabel, title, path):
    plt = _plt()
    fig, axs = plt.subplots(2, 1, sharex=True, figsize=(7, 5))
    for k in range(6):
        if np.any(poses[:, k] != 0):
            axs[0 if k < 3 else 1].plot(x, poses[:, k], label=_LABELS[k])
    axs[0].set_ylabel("translation (voxels)")
    axs[1].set_ylabel("rotation (deg)")
    axs[1].set_xlabel(xlabel)
    for a in axs:
        a.grid(alpha=.3)
        if a.get_legend_handles_labels()[0]:
            a.legend()
    axs[0].set_title(title)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_profile(profile, path):
    _plot_poses(np.arange(profile.F), profile.poses, "motion frame", f"{profile.kind} {profile.meta}", path)


def plot_pose_vs_readout(engine, acq_position, readouts_per_frame, path):
    poses = engine.pose_per_readout(acq_position, readouts_per_frame)
    _plot_poses(np.asarray(acq_position), poses, "acquisition position (readout)", engine.profile.kind, path)


def plot_phantom_poses(vol, profile, frames, path):
    """Central slice (axis 0) of the phantom at the chosen frames."""
    from .transforms import apply_pose_volume
    plt = _plt()
    fig, axs = plt.subplots(1, len(frames), figsize=(3 * len(frames), 3), squeeze=False)
    for ax, f in zip(axs[0], frames):
        img = apply_pose_volume(vol, profile.poses[f])
        ax.imshow(img[img.shape[0] // 2], cmap="gray")
        ax.set_title(f"frame {f}")
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
