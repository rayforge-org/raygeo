"""Generate SVG parsing example images."""

import math

import matplotlib.pyplot as plt
from matplotlib.colors import to_hex

from raygeo.formats.svg import (
    filter_svg_by_shape,
    parse_svg_path_data,
    svg_string_to_geometries,
    svg_string_to_group_tree,
)
from tools.plot import auto_limits, plot_geometry


def generate_parsing():
    n_circle = 48
    circle_pts = " ".join(
        f"L {50 + 20 * math.cos(2 * math.pi * i / n_circle):.1f}"
        f" {50 + 20 * math.sin(2 * math.pi * i / n_circle):.1f}"
        for i in range(1, n_circle + 1)
    )
    rect_circle = f"M 10 10 L 90 10 L 90 90 L 10 90 Z M 50 50 {circle_pts} Z"

    star = (
        "M 50 5 L 61 35 L 95 35 L 68 57 L 79 91"
        " L 50 70 L 21 91 L 32 57 L 5 35 L 39 35 Z"
    )

    fig, axes = plt.subplots(1, 2, figsize=(14, 6))

    for ax, (title, path_data) in enumerate(
        [
            ("Rectangle + Circle", rect_circle),
            ("Star path", star),
        ]
    ):
        ax = axes[ax]
        geoms = parse_svg_path_data(path_data)
        cmap = plt.get_cmap("tab10")
        colors = [to_hex(cmap(i / 10)) for i in range(10)]
        for i, g in enumerate(geoms):
            plot_geometry(
                ax, g, color=colors[i % len(colors)], label=f"Path {i}"
            )
        xmin, xmax, ymin, ymax = (
            auto_limits(geoms) if geoms else (0, 100, 0, 100)
        )
        ax.set_xlim(xmin, xmax)
        ax.set_ylim(ymin, ymax)
        ax.set_aspect("equal")
        ax.grid(True, alpha=0.3)
        ax.legend()
        ax.set_title(title)

    fig.tight_layout()
    return fig


LAYER_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" '
    'xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape">'
    '<g id="cut" inkscape:label="Cut">'
    '<g id="frame" inkscape:label="Frame">'
    '<rect x="5" y="5" width="90" height="90"/>'
    "</g>"
    '<g id="hole" inkscape:label="Hole">'
    '<circle cx="50" cy="50" r="14"/>'
    "</g>"
    "</g>"
    '<g id="engrave" inkscape:label="Engrave">'
    '<g id="title" inkscape:label="Title">'
    '<path d="M 25 80 L 40 65 L 50 80 L 60 65 L 75 80"/>'
    "</g>"
    "</g>"
    "</svg>"
)


def generate_group_tree():
    """Read an SVG whose layers hold groups."""
    _, groups = svg_string_to_group_tree(LAYER_SVG)

    fig, ax = plt.subplots(figsize=(7, 7.6))
    layer_colors = ["tomato", "steelblue"]
    for group, color in zip(groups, layer_colors):
        for child in group.children:
            for _, shapes in child.buckets:
                for shape in shapes:
                    plot_geometry(
                        ax, shape.geometry, color=color, linewidth=2.5
                    )
            name = f"{group.label} / {child.label}"
            ax.plot([], [], color=color, linewidth=2.5, label=name)

    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.set_aspect("equal")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.06), ncol=3)
    ax.set_title("Two layers, each holding its own groups")
    fig.tight_layout()
    return fig


FILTER_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" '
    'xmlns:xlink="http://www.w3.org/1999/xlink">'
    '<g id="cut">'
    '<rect id="frame" x="5" y="5" width="90" height="90"/>'
    '<circle id="hole" cx="50" cy="50" r="14"/>'
    "</g>"
    '<use xlink:href="#hole" x="30" y="30"/>'
    "</svg>"
)


def generate_filter_by_shape():
    """Keep one shape at a time, a clone included."""
    standalone, groups = svg_string_to_group_tree(FILTER_SVG)
    shapes = [shape for _, bucket in standalone for shape in bucket]
    for _, bucket in groups[0].buckets:
        shapes.extend(bucket)
    shapes.sort(key=lambda shape: shape.key)

    fig, axes = plt.subplots(
        1, len(shapes), figsize=(4 * len(shapes), 4.4), squeeze=False
    )
    for ax, shape in zip(axes[0], shapes):
        filtered = filter_svg_by_shape(FILTER_SVG, shape.key)
        for geometry in svg_string_to_geometries(filtered):
            plot_geometry(ax, geometry, color="steelblue", linewidth=2.5)
        ax.set_xlim(0, 100)
        ax.set_ylim(0, 100)
        ax.set_aspect("equal")
        ax.grid(True, alpha=0.3)
        ax.set_title(shape.key)

    fig.suptitle("filter_svg_by_shape keeps the shape its key names")
    fig.tight_layout()
    return fig


__docs_target__ = ["raygeo.formats.svg.md"]
__images__ = [
    {
        "heading": None,
        "caption": "SVG path data parsed into geometries",
        "function": generate_parsing,
    },
    {
        "heading": "svg_string_to_group_tree",
        "caption": "Layers that hold groups: each keeps the shapes inside it",
        "function": generate_group_tree,
    },
    {
        "heading": "filter_svg_by_shape",
        "caption": "One shape at a time, including the shape a clone draws",
        "function": generate_filter_by_shape,
    },
]
