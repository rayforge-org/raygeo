"""Tests for contour cut ordering with open paths."""

from raygeo.geo import Geometry
from raygeo.ops.assembly.contour import contour
from raygeo.ops.part import Part


def _part_with_inner_open() -> Part:
    """Outer rectangle with two vertical open lines inside it."""
    geo = Geometry()
    geo.extend(Geometry.from_points([(0, 0), (100, 0), (100, 50), (0, 50)]))
    geo.move_to(30, 5)
    geo.line_to(30, 45)
    geo.move_to(60, 5)
    geo.line_to(60, 45)
    return Part(geometry=geo, size_mm=(100.0, 50.0))


def _part_with_outer_open() -> Part:
    """Outer rectangle with an open line outside it."""
    geo = Geometry()
    geo.extend(Geometry.from_points([(0, 0), (10, 0), (10, 10), (0, 10)]))
    geo.move_to(40, 40)
    geo.line_to(50, 50)
    return Part(geometry=geo, size_mm=(50.0, 50.0))


def _contours(part, **kwargs):
    result = contour(part, **kwargs)
    return result.ops.to_geometry().split_into_contours()


def test_inside_open_paths_cut_before_outline_inside_outside():
    part = _part_with_inner_open()
    contours = _contours(part, cut_order="inside_outside")

    # The two open lines must come before the closed rectangle.
    assert not contours[0].is_closed()
    assert not contours[1].is_closed()
    assert contours[2].is_closed()


def test_inner_open_paths_cut_after_outline_outside_inside():
    part = _part_with_inner_open()
    contours = _contours(part, cut_order="outside_inside")

    # The closed rectangle comes first, then the inner open lines.
    assert contours[0].is_closed()
    assert not contours[1].is_closed()
    assert not contours[2].is_closed()


def test_outer_open_paths_stay_at_end_inside_outside():
    part = _part_with_outer_open()
    contours = _contours(part, cut_order="inside_outside")

    # Closed contour first, open (outside) last.
    assert contours[0].is_closed()
    assert not contours[1].is_closed()


def test_outer_open_paths_stay_at_end_outside_inside():
    part = _part_with_outer_open()
    contours = _contours(part, cut_order="outside_inside")

    assert contours[0].is_closed()
    assert not contours[1].is_closed()


def test_mixed_inner_and_outer_open_ordering():
    geo = Geometry()
    geo.extend(Geometry.from_points([(0, 0), (100, 0), (100, 50), (0, 50)]))
    # inner open
    geo.move_to(30, 5)
    geo.line_to(30, 45)
    # outer open
    geo.move_to(200, 200)
    geo.line_to(210, 210)
    part = Part(geometry=geo, size_mm=(220.0, 220.0))

    contours = _contours(part, cut_order="inside_outside")
    # inner open, then closed outline, then outer open
    assert not contours[0].is_closed()  # inner open
    assert contours[1].is_closed()     # outline
    assert not contours[2].is_closed()  # outer open
