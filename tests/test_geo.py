"""Polygon centroids for the IBGE municipal mesh (area-weighted, multipolygons included)."""
import pytest

from cix import geo


def test_square_and_multipolygon_centroids():
    sq = [[[0, 0], [2, 0], [2, 2], [0, 2], [0, 0]]]
    assert geo.centroid({"type": "Polygon", "coordinates": sq}) == pytest.approx((1.0, 1.0))
    big = [[[10, 10], [14, 10], [14, 14], [10, 14], [10, 10]]]  # area 16, centre (12, 12)
    mp = {"type": "MultiPolygon", "coordinates": [sq, big]}  # area 4 at (1, 1)
    x, y = geo.centroid(mp)
    assert x == pytest.approx((4 * 1 + 16 * 12) / 20) and y == pytest.approx((4 * 1 + 16 * 12) / 20)


def test_features_to_table():
    fc = {"features": [{"properties": {"codarea": "4104808"},
                        "geometry": {"type": "Polygon", "coordinates": [[[-53, -25], [-53.5, -25], [-53.5, -25.5], [-53, -25.5], [-53, -25]]]}}]}
    d = geo.table(fc)
    assert d.loc[0, "ibge"] == 4104808 and d.loc[0, "lon"] == pytest.approx(-53.25) and d.loc[0, "lat"] == pytest.approx(-25.25)
