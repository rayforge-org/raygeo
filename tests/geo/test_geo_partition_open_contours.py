"""Tests for partition_open_contours in the geo layer."""

from raygeo.geo import Geometry


def test_partition_open_contours_inner_and_tail():
    geo = Geometry()
    geo.extend(Geometry.from_points([(0, 0), (100, 0), (100, 50), (0, 50)]))
    geo.move_to(30, 5)
    geo.line_to(30, 45)
    geo.move_to(200, 200)
    geo.line_to(210, 210)

    inner, tail = geo.partition_open_contours()

    assert len(inner) == 1
    assert len(tail) == 1
    # inner line is vertical at x=30
    assert inner[0].rect()[0] == 30.0
    # tail line is outside
    assert tail[0].rect()[0] == 200.0


def test_partition_open_contours_no_closed():
    geo = Geometry()
    geo.move_to(0, 0)
    geo.line_to(10, 10)

    inner, tail = geo.partition_open_contours()

    assert len(inner) == 0
    assert len(tail) == 1


def test_partition_open_contours_all_inner():
    geo = Geometry()
    geo.extend(Geometry.from_points([(0, 0), (10, 0), (10, 10), (0, 10)]))
    geo.move_to(2, 2)
    geo.line_to(8, 8)

    inner, tail = geo.partition_open_contours()

    assert len(inner) == 1
    assert len(tail) == 0
