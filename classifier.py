"""
classifier.py -- Nearest-centroid classifier for Module 2, Mission 5.

README recipe:
    * one vector per clip: the mean and the standard deviation of each band over the clip's frames
    * standardise every dimension with the TRAINING set's mean and spread
    * nearest centroid: average the training vectors of each class, label each test vector
      by the closest average (Euclidean distance)
    * train on two thirds of the clips, test on the other third
"""
from __future__ import annotations

import numpy as np


def clip_vectors(frames: np.ndarray) -> np.ndarray:
    """(clips, frames_per_clip, bands) -> (clips, 2*bands): per-band mean then per-band std."""
    f = np.asarray(frames, dtype=np.float64)
    if f.ndim != 3:
        raise ValueError(f"expected (clips, frames, bands), got shape {f.shape}")
    return np.concatenate([f.mean(axis=1), f.std(axis=1)], axis=1)


def split_clips(labels: np.ndarray, train_fraction: float = 2 / 3, seed: int = 5) -> tuple[np.ndarray, np.ndarray]:
    """Stratified split: the same fraction of every class goes to training. Returns index arrays."""
    labels = np.asarray(labels)
    rng = np.random.default_rng(seed)
    train, test = [], []
    for c in np.unique(labels):
        idx = np.flatnonzero(labels == c)
        idx = idx[rng.permutation(idx.size)]
        n_train = int(round(train_fraction * idx.size))
        train.extend(idx[:n_train].tolist())
        test.extend(idx[n_train:].tolist())
    return np.sort(np.array(train)), np.sort(np.array(test))


class NearestCentroid:
    """Standardise with the training set, then label by the closest class mean."""

    def fit(self, x: np.ndarray, y: np.ndarray) -> "NearestCentroid":
        x = np.asarray(x, dtype=np.float64)
        y = np.asarray(y)
        self.mu_ = x.mean(axis=0)
        sd = x.std(axis=0)
        self.sd_ = np.where(sd > 0, sd, 1.0)        # a constant dimension carries no information
        z = (x - self.mu_) / self.sd_
        self.classes_ = np.unique(y)
        self.centroids_ = np.stack([z[y == c].mean(axis=0) for c in self.classes_])
        return self

    def predict(self, x: np.ndarray) -> np.ndarray:
        z = (np.asarray(x, dtype=np.float64) - self.mu_) / self.sd_
        d = ((z[:, None, :] - self.centroids_[None, :, :]) ** 2).sum(axis=2)
        return self.classes_[np.argmin(d, axis=1)]


def accuracy(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    y_true = np.asarray(y_true)
    return float((y_true == np.asarray(y_pred)).mean()) if y_true.size else float("nan")
