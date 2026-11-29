"""Offline checks for Mission 5 (classifier.py and m5_shift.py helpers)."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import classifier  # noqa: E402
from experiments.mission5 import m5_shift  # noqa: E402
from team_audio import CLASSES, clip_list  # noqa: E402


def test_split_is_stratified_two_thirds():
    labels = np.array([lab for _cid, lab in clip_list(5)])
    train, test = classifier.split_clips(labels, seed=5)
    assert len(train) == 96 and len(test) == 48
    assert not set(train) & set(test)
    for c in CLASSES:
        assert (labels[train] == c).sum() == 16 and (labels[test] == c).sum() == 8


def test_clip_vectors_are_mean_then_std():
    f = np.arange(2 * 3 * 4, dtype=float).reshape(2, 3, 4)
    v = classifier.clip_vectors(f)
    assert v.shape == (2, 8)
    assert np.allclose(v[:, :4], f.mean(axis=1)) and np.allclose(v[:, 4:], f.std(axis=1))


def test_nearest_centroid_uses_training_standardisation():
    rng = np.random.default_rng(0)
    x = np.vstack([rng.normal(0, 1, (20, 3)), rng.normal(5, 1, (20, 3))])
    x[:, 2] *= 1000.0                       # a large-scale dimension must not dominate after standardising
    y = np.array(["a"] * 20 + ["b"] * 20)
    m = classifier.NearestCentroid().fit(x, y)
    assert classifier.accuracy(y, m.predict(x)) == 1.0
    assert np.allclose(m.mu_, x.mean(axis=0))


def test_frames_per_clip_match_board_grid():
    for s in m5_shift.SETTINGS:
        assert s.fs % s.hop == 0            # every clip starts on the board's k*hop grid
        assert m5_shift.frames_per_clip(s) == 49
