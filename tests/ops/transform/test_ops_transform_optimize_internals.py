"""Direct tests for the internal travel-optimizer functions.

These tests exercise the Rust helpers via their Python bindings:
``segment_predecessors``, ``kdtree_order_segments`` and ``two_opt``.
"""

from raygeo.ops import Ops
from raygeo.ops.transform.optimize import (
    kdtree_order_segments,
    segment_predecessors,
    two_opt,
)


def _loop(points):
    ops = Ops()
    ops.move_to(*points[0])
    for pt in points[1:]:
        ops.line_to(*pt)
    ops.line_to(*points[0])
    return ops


def _seg(start, end):
    ops = Ops()
    ops.move_to(*start)
    ops.line_to(*end)
    return ops


OUTER = [(0.0, 0.0), (100.0, 0.0), (100.0, 50.0), (0.0, 50.0)]
HOLE_1 = [(5.0, 5.0), (10.0, 5.0), (10.0, 15.0), (5.0, 15.0)]
HOLE_2 = [(90.0, 5.0), (95.0, 5.0), (95.0, 15.0), (90.0, 15.0)]


class TestSegmentPredecessors:
    def test_inside_outside_puts_holes_before_outer(self):
        holes = [_loop(HOLE_1), _loop(HOLE_2)]
        outer = _loop(OUTER)

        preds = segment_predecessors([*holes, outer])

        assert preds[0] == []
        assert preds[1] == []
        assert sorted(preds[2]) == [0, 1]

    def test_outside_inside_puts_outer_before_holes(self):
        args = [_loop(OUTER), _loop(HOLE_1), _loop(HOLE_2)]

        preds = segment_predecessors(args)

        assert preds[0] == []
        assert preds[1] == [0]
        assert preds[2] == [0]

    def test_non_nested_segments_have_no_predecessors(self):
        args = [
            _seg((0.0, 0.0), (1.0, 0.0)),
            _seg((10.0, 0.0), (11.0, 0.0)),
        ]

        assert segment_predecessors(args) == [[], []]


class TestKdtreeOrderSegments:
    def test_orders_nearest_neighbor(self):
        segments = [
            _seg((0.0, 0.0), (0.0, 1.0)),
            _seg((10.0, 0.0), (10.0, 1.0)),
            _seg((5.0, 0.0), (5.0, 1.0)),
        ]

        _, order = kdtree_order_segments(segments, allow_flip=False)

        assert order == [0, 2, 1]

    def test_respects_nested_predecessors(self):
        holes = [_loop(HOLE_1), _loop(HOLE_2)]
        outer = _loop(OUTER)

        _, order = kdtree_order_segments([*holes, outer])

        assert order[-1] == 2

    def test_returns_segments_matching_order(self):
        segments = [
            _seg((0.0, 0.0), (0.0, 1.0)),
            _seg((10.0, 0.0), (10.0, 1.0)),
            _seg((5.0, 0.0), (5.0, 1.0)),
        ]

        ordered, order = kdtree_order_segments(segments, allow_flip=False)

        assert len(ordered) == 3
        assert order == [0, 2, 1]
        assert ordered[1].endpoint(0)[:2] == (5.0, 0.0)


class TestTwoOpt:
    def _segments(self):
        return [
            _seg((10.0, 0.0), (0.0, 0.0)),
            _seg((100.0, 0.0), (100.0, 10.0)),
            _seg((200.0, 0.0), (200.0, 10.0)),
            _seg((300.0, 0.0), (1.0, 0.0)),
        ]

    def test_reverses_route_when_predecessors_allow(self):
        _, order = two_opt(
            self._segments(),
            [0, 1, 2, 3],
            allow_flip=True,
            predecessors=[[], [], [], []],
        )

        assert order.index(3) < order.index(1)

    def test_does_not_invert_nested_precedence(self):
        _, order = two_opt(
            self._segments(),
            [0, 1, 2, 3],
            allow_flip=True,
            predecessors=[[], [], [], [1]],
        )

        assert order.index(1) < order.index(3)
