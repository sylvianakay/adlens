import pytest

from app.loading.models import calculate_ctr

def test_ctr_is_a_fraction():
    # Meta, Sales | Running Shoes | Advantage+, 2026-11-16
    clicks = 476
    impressions = 20878
    meta_ctr_percent = 2.279912  # the file's own ctr column is a percentage

    assert calculate_ctr(clicks, impressions) == pytest.approx(meta_ctr_percent / 100)


def test_ctr_is_zero_without_impressions():
    # Meta, Sales | Kids Sportswear, 2026-11-27: the ad was not shown that day
    clicks = 0
    impressions = 0

    assert calculate_ctr(clicks, impressions) == 0.0