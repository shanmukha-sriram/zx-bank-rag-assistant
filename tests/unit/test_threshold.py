import pytest

from app.evaluation.threshold import pick_threshold


def test_picks_a_value_between_the_two_groups_when_separable():
    t = pick_threshold(answerable_scores=[2.0, 4.5, 7.0], unsupported_scores=[-9.0, -7.5, -3.0])
    assert -3.0 < t <= 2.0


def test_requires_both_groups():
    with pytest.raises(ValueError):
        pick_threshold([1.0, 2.0], [])


def test_overlapping_groups_still_return_a_threshold():
    t = pick_threshold([-4.0, 1.0, 5.0], [-6.0, -1.0, 0.5])
    assert isinstance(t, float)
