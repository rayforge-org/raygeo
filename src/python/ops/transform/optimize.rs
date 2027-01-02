use pyo3::prelude::*;
use pyo3_stub_gen::derive::{
    gen_stub_pyclass, gen_stub_pyfunction, gen_stub_pymethods,
};

use crate::ops::callbacks::NoCallbacks;
use crate::ops::transform::optimize::{
    kdtree_order_segments, optimize_travel, segment_predecessors, two_opt,
    OptimizeSpec as CoreOptimizeSpec,
};
use crate::ops::Ops;
use crate::python::ops::transform::merge_scanlines::MergeScanlinesSpec;
use crate::python::ops::transform::PyCallableCallbacks;
use crate::python::ops::PyOps;

pub(crate) fn register(transform_mod: &Bound<'_, PyModule>) -> PyResult<()> {
    let opt_mod = PyModule::new(transform_mod.py(), "optimize")?;
    opt_mod
        .add_function(wrap_pyfunction!(optimize_travel_py, opt_mod.clone())?)?;
    opt_mod.add_function(wrap_pyfunction!(
        segment_predecessors_py,
        opt_mod.clone()
    )?)?;
    opt_mod.add_function(wrap_pyfunction!(
        kdtree_order_segments_py,
        opt_mod.clone()
    )?)?;
    opt_mod.add_function(wrap_pyfunction!(two_opt_py, opt_mod.clone())?)?;
    opt_mod.add_class::<OptimizeSpec>()?;
    transform_mod.add_submodule(&opt_mod)?;

    let sys_modules = transform_mod.py().import("sys")?.getattr("modules")?;
    sys_modules.set_item("raygeo.ops.transform.optimize", &opt_mod)?;

    Ok(())
}

#[allow(clippy::too_many_arguments)]
#[pyfunction(name = "optimize_travel")]
#[pyo3(signature = (ops, allow_flip=true, preserve_first=false, preserve_order=Vec::new(), progress_cb=None, best_start_point=false, prefer_corners=false, reorder_scanlines=false))]
fn optimize_travel_py(
    ops: &mut crate::python::ops::PyOps,
    allow_flip: bool,
    preserve_first: bool,
    preserve_order: Vec<String>,
    progress_cb: Option<&Bound<'_, PyAny>>,
    best_start_point: bool,
    prefer_corners: bool,
    reorder_scanlines: bool,
) -> PyResult<()> {
    let py_callbacks =
        PyCallableCallbacks::new(progress_cb.map(|b| b.clone().unbind()));
    optimize_travel(
        &mut ops.inner,
        allow_flip,
        preserve_first,
        preserve_order,
        &py_callbacks,
        best_start_point,
        prefer_corners,
        reorder_scanlines,
    );
    Ok(())
}

#[gen_stub_pyfunction(
    python = r#"
    import typing

    from raygeo.ops import Ops

    def segment_predecessors(
        segments: typing.Sequence[ops.Ops],
    ) -> list[list[int]]:
        """Compute nested-contour ordering constraints for subpaths.

        Compares the bounding boxes of the segments. For every nested
        pair, the segment that must be cut later waits for the one that
        appears earlier in *segments*, preserving the assembler's cut
        order (inside-outside or outside-inside) during travel
        optimization.

        :param segments: Path segments (contours) to analyze.
        :returns: For each segment, the indices of segments that must be
            emitted before it.
        :complexity: O(n²) where n = number of segments
        """
    "#,
    module = "raygeo.ops.transform.optimize"
)]
#[pyfunction(name = "segment_predecessors")]
fn segment_predecessors_py(
    segments: Vec<Bound<'_, PyOps>>,
) -> PyResult<Vec<Vec<usize>>> {
    let inner: Vec<Ops> =
        segments.iter().map(|s| s.borrow().inner.clone()).collect();
    Ok(segment_predecessors(&inner))
}

#[gen_stub_pyfunction(
    python = r#"
    import typing

    from raygeo.ops import Ops

    def kdtree_order_segments(
        segments: typing.Sequence[ops.Ops],
        allow_flip: bool = True,
        best_start_point: bool = False,
        prefer_corners: bool = False,
    ) -> tuple[list[ops.Ops], list[int]]:
        """Reorder path segments by nearest-neighbor travel.

        Walks from the first ready segment, repeatedly choosing the
        closest entry point among segments whose nested-contour
        predecessors have already been placed.

        :param segments: Path segments (contours) to reorder.
        :param allow_flip: Whether open/closed segments may be reversed.
        :param best_start_point: Enter closed paths at their nearest
            vertex instead of their drawn start.
        :param prefer_corners: With *best_start_point*, restrict entry
            vertices of closed paths to corners.
        :returns: ``(ordered_segments, original_indices)`` where
            ``original_indices[i]`` is the input index of
            ``ordered_segments[i]``.
        :complexity: O(n² · v)
        """
    "#,
    module = "raygeo.ops.transform.optimize"
)]
#[pyfunction(name = "kdtree_order_segments")]
#[pyo3(signature = (segments, allow_flip=true, best_start_point=false, prefer_corners=false))]
fn kdtree_order_segments_py(
    segments: Vec<Bound<'_, PyOps>>,
    allow_flip: bool,
    best_start_point: bool,
    prefer_corners: bool,
) -> PyResult<(Vec<PyOps>, Vec<usize>)> {
    let mut inner: Vec<Ops> =
        segments.iter().map(|s| s.borrow().inner.clone()).collect();
    let (ordered, idx) = kdtree_order_segments(
        &mut inner,
        allow_flip,
        best_start_point,
        prefer_corners,
    );
    let ordered = ordered
        .into_iter()
        .map(|ops| PyOps { inner: ops })
        .collect();
    Ok((ordered, idx))
}

#[gen_stub_pyfunction(
    python = r#"
    import typing

    from raygeo.ops import Ops

    def two_opt(
        ordered: typing.Sequence[ops.Ops],
        ordered_idx: typing.Sequence[int],
        allow_flip: bool = True,
        predecessors: typing.Optional[typing.Sequence[typing.Sequence[int]]] = None,
    ) -> tuple[list[ops.Ops], list[int]]:
        """Refine a segment order with 2-opt local search.

        Reverses stretches of the route while that shortens travel, but
        never reverses a stretch that would invert a nested-contour
        precedence relation.

        :param ordered: Segments in their current order.
        :param ordered_idx: Original input index for each segment in
            *ordered*.
        :param allow_flip: Whether segments may be flipped when a
            stretch is reversed.
        :param predecessors: Precedence lists from
            :func:`segment_predecessors`; computed from *ordered* when
            omitted.
        :returns: ``(ordered_segments, original_indices)`` after local
            refinement.
        :complexity: O(n² · i)
        """
    "#,
    module = "raygeo.ops.transform.optimize"
)]
#[pyfunction(name = "two_opt")]
#[pyo3(signature = (ordered, ordered_idx, allow_flip=true, predecessors=None))]
fn two_opt_py(
    ordered: Vec<Bound<'_, PyOps>>,
    ordered_idx: Vec<usize>,
    allow_flip: bool,
    predecessors: Option<Vec<Vec<usize>>>,
) -> PyResult<(Vec<PyOps>, Vec<usize>)> {
    let mut inner: Vec<Ops> =
        ordered.iter().map(|s| s.borrow().inner.clone()).collect();
    let preds = predecessors.unwrap_or_else(|| segment_predecessors(&inner));
    let mut idx = ordered_idx;
    two_opt(&mut inner, &mut idx, allow_flip, &preds, &NoCallbacks);
    let ordered = inner.into_iter().map(|ops| PyOps { inner: ops }).collect();
    Ok((ordered, idx))
}

/// Parameters for the ``Optimize`` (travel optimization) transformer.
#[gen_stub_pyclass]
#[pyclass(
    module = "raygeo.ops.transform.optimize",
    name = "OptimizeSpec",
    frozen,
    eq,
    from_py_object
)]
#[derive(Clone, PartialEq)]
pub struct OptimizeSpec {
    /// Whether flipping subpaths is allowed.
    #[pyo3(get)]
    pub allow_flip: bool,
    /// Keep the first workpiece in place.
    #[pyo3(get)]
    pub preserve_first: bool,
    /// Workpiece UIDs whose order to preserve.
    #[pyo3(get)]
    pub preserve_order: Vec<String>,
    /// When set, acceleration-aware scanline merging runs before the
    /// travel optimization.
    #[pyo3(get)]
    pub merge_scanlines: Option<MergeScanlinesSpec>,
    /// When set, closed paths are rotated so they are entered at the
    /// vertex nearest the current head position.
    #[pyo3(get)]
    pub best_start_point: bool,
    /// With *best_start_point*, restrict the candidate start vertices
    /// of a closed path to its corners.
    #[pyo3(get)]
    pub prefer_corners: bool,
    /// When true, raster scan-line runs participate in the
    /// travel-optimizing reorder like ordinary cut segments. Defaults
    /// to false: raster rows keep their emission order, because
    /// reordering them makes the machine reverse and hop its Y axis
    /// between rows, and the backlash of every reversal displaces the
    /// rows enough to show up as banding on the material.
    #[pyo3(get)]
    pub reorder_scanlines: bool,
}

impl OptimizeSpec {
    /// Convert into the core-layer spec.
    pub fn into_core(self) -> CoreOptimizeSpec {
        CoreOptimizeSpec {
            allow_flip: self.allow_flip,
            preserve_first: self.preserve_first,
            preserve_order: self.preserve_order,
            merge_scanlines: self.merge_scanlines.map(|m| m.into_core()),
            best_start_point: self.best_start_point,
            prefer_corners: self.prefer_corners,
            reorder_scanlines: self.reorder_scanlines,
        }
    }
}

#[gen_stub_pymethods]
#[pymethods]
impl OptimizeSpec {
    #[pyo3(signature = (allow_flip, preserve_first, preserve_order, merge_scanlines=None, best_start_point=false, prefer_corners=false, reorder_scanlines=false))]
    #[new]
    fn new(
        allow_flip: bool,
        preserve_first: bool,
        preserve_order: Vec<String>,
        merge_scanlines: Option<MergeScanlinesSpec>,
        best_start_point: bool,
        prefer_corners: bool,
        reorder_scanlines: bool,
    ) -> Self {
        Self {
            allow_flip,
            preserve_first,
            preserve_order,
            merge_scanlines,
            best_start_point,
            prefer_corners,
            reorder_scanlines,
        }
    }
}
