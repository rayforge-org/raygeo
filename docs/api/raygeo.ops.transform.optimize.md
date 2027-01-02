---
title: raygeo.ops.transform.optimize
sidebar_label: raygeo.ops.transform.optimize
---

## OptimizeSpec

Parameters for the `Optimize` (travel optimization) transformer.

### `allow_flip`

```python
allow_flip: bool
```

Whether flipping subpaths is allowed.

### `best_start_point`

```python
best_start_point: bool
```

When set, closed paths are rotated so they are entered at the vertex nearest the current head
position.

### `merge_scanlines`

```python
merge_scanlines: Optional[merge_scanlines.MergeScanlinesSpec]
```

When set, acceleration-aware scanline merging runs before the travel optimization.

### `prefer_corners`

```python
prefer_corners: bool
```

With *best_start_point*, restrict the candidate start vertices of a closed path to its corners.

### `preserve_first`

```python
preserve_first: bool
```

Keep the first workpiece in place.

### `preserve_order`

```python
preserve_order: list[str]
```

Workpiece UIDs whose order to preserve.

### `reorder_scanlines`

```python
reorder_scanlines: bool
```

When true, raster scan-line runs participate in the travel-optimizing reorder like ordinary cut
segments. Defaults to false: raster rows keep their emission order, because reordering them makes
the machine reverse and hop its Y axis between rows, and the backlash of every reversal displaces
the rows enough to show up as banding on the material.

## Functions

### `kdtree_order_segments()`

```python
kdtree_order_segments(
    segments: Sequence[ops.Ops],
    allow_flip: bool = True,
    best_start_point: bool = False,
    prefer_corners: bool = False,
) -> tuple[list[ops.Ops], list[int]]
```

Reorder path segments by nearest-neighbor travel.

Walks from the first ready segment, repeatedly choosing the closest entry point among segments whose
nested-contour predecessors have already been placed.

| Parameter          | Type                              | Description                                                                                                     |
| ------------------ | --------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| `segments`         | `Sequence[ops.Ops]`               | Path segments (contours) to reorder.                                                                            |
| `allow_flip`       | `bool = True`                     | Whether open/closed segments may be reversed.                                                                   |
| `best_start_point` | `bool = False`                    | Enter closed paths at their nearest vertex instead of their drawn start.                                        |
| `prefer_corners`   | `bool = False`                    | With *best_start_point*, restrict entry vertices of closed paths to corners.                                    |
| _Returns_          | `tuple[list[ops.Ops], list[int]]` | `(ordered_segments, original_indices)` where `original_indices[i]` is the input index of `ordered_segments[i]`. |
| _Complexity_       |                                   | O(n² · v)                                                                                                       |

### `segment_predecessors()`

```python
segment_predecessors(segments: Sequence[ops.Ops]) -> list[list[int]]
```

Compute nested-contour ordering constraints for subpaths.

Compares the bounding boxes of the segments. For every nested pair, the segment that must be cut
later waits for the one that appears earlier in *segments*, preserving the assembler's cut order
(inside-outside or outside-inside) during travel optimization.

| Parameter    | Type                | Description                                                               |
| ------------ | ------------------- | ------------------------------------------------------------------------- |
| `segments`   | `Sequence[ops.Ops]` | Path segments (contours) to analyze.                                      |
| _Returns_    | `list[list[int]]`   | For each segment, the indices of segments that must be emitted before it. |
| _Complexity_ |                     | O(n²) where n = number of segments                                        |

### `two_opt()`

```python
two_opt(
    ordered: Sequence[ops.Ops],
    ordered_idx: Sequence[int],
    allow_flip: bool = True,
    predecessors: Optional[Sequence[Sequence[int]]] = None,
) -> tuple[list[ops.Ops], list[int]]
```

Refine a segment order with 2-opt local search.

Reverses stretches of the route while that shortens travel, but never reverses a stretch that would
invert a nested-contour precedence relation.

| Parameter      | Type                                       | Description                                                                           |
| -------------- | ------------------------------------------ | ------------------------------------------------------------------------------------- |
| `ordered`      | `Sequence[ops.Ops]`                        | Segments in their current order.                                                      |
| `ordered_idx`  | `Sequence[int]`                            | Original input index for each segment in *ordered*.                                   |
| `allow_flip`   | `bool = True`                              | Whether segments may be flipped when a stretch is reversed.                           |
| `predecessors` | `Optional[Sequence[Sequence[int]]] = None` | Precedence lists from **segment_predecessors**; computed from *ordered* when omitted. |
| _Returns_      | `tuple[list[ops.Ops], list[int]]`          | `(ordered_segments, original_indices)` after local refinement.                        |
| _Complexity_   |                                            | O(n² · i)                                                                             |
