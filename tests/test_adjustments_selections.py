"""Behavioral checks for the tone/color adjustment and selection commands."""

import math
import types

import pytest
from test_plugin_runtime import runtime as runtime

NEW_TOOLS = (
    "auto_levels",
    "adjust_levels",
    "adjust_color_balance",
    "adjust_curves",
    "sharpen",
    "invert_colors",
    "select_by_color",
    "invert_selection",
    "modify_selection",
)


def setup_host(runtime, monkeypatch, *, changed=True, config_applies=True):
    """Mock the native drawable/Selection surface and record calls."""
    calls = {"methods": [], "context": [], "selection": []}
    state = {"processed": False}

    class Buffer:
        def get(self, rect, scale, fmt, abyss):
            base = bytes([1, 2, 3, 4])
            if changed and state["processed"]:
                base = bytes([200, 100, 50, 4])
            return base * 4

    buffer = Buffer()

    def record(name, *args):
        calls["methods"].append((name, args))
        state["processed"] = True
        return True

    class Config:
        def __init__(self):
            self.properties = {}

        def set_property(self, name, value):
            calls["methods"].append(("config.set_property", (name, value)))
            # PyGObject's set_property() returns None; values are read back via
            # get_property(). config_applies=False simulates GIMP clamping or
            # rejecting the requested values.
            if config_applies:
                self.properties[name] = value
            return None

        def get_property(self, name):
            return self.properties.get(name)

    class DrawableFilter:
        def __init__(self, drawable, operation, name):
            self.operation = operation

        @staticmethod
        def new(drawable, operation, name):
            return DrawableFilter(drawable, operation, name)

        def get_config(self):
            return Config()

        def update(self):
            return True

    # GIMP 3 has no drawable.flush() or image.update(). Mock only the real
    # drawable.update() refresh so a regression to the removed APIs fails loudly.
    layer = types.SimpleNamespace(
        is_group_layer=lambda: False,
        get_lock_content=lambda: False,
        get_id=lambda: 7,
        get_width=lambda: 2,
        get_height=lambda: 2,
        get_buffer=lambda: buffer,
        update=lambda *args: calls["methods"].append(("drawable.update", args)) or True,
        levels=lambda *args: record("levels", *args),
        levels_stretch=lambda: record("levels_stretch"),
        color_balance=lambda *args: record("color_balance", *args),
        curves_spline=lambda *args: record("curves_spline", *args),
        invert=lambda *args: record("invert", *args),
        merge_filter=lambda *args: record("merge_filter", *args),
    )
    image = types.SimpleNamespace(
        get_id=lambda: 1,
        get_layers=lambda: [layer],
        undo_group_start=lambda: calls["methods"].append(("undo_group_start", ())) or True,
        undo_group_end=lambda: calls["methods"].append(("undo_group_end", ())) or True,
        select_color=lambda *args: calls["selection"].append("select") or True,
    )

    glob = runtime["_execute_command"].__globals__
    monkeypatch.setitem(glob, "_resolve_image", lambda *_args: image)
    monkeypatch.setitem(glob, "_resolve_layer", lambda *_args: layer)
    monkeypatch.setitem(glob, "_color", lambda _value: object())
    gimp = glob["Gimp"]
    gimp.displays_flush = lambda: None
    gimp.context_push = lambda: calls["context"].append("push") or True
    gimp.context_pop = lambda: calls["context"].append("pop") or True
    gimp.context_set_sample_threshold_int = lambda *_a: True
    gimp.context_set_sample_merged = lambda *_a: True
    gimp.context_set_antialias = lambda *_a: True
    gimp.context_set_feather = lambda *_a: True
    gimp.Selection = types.SimpleNamespace(
        bounds=lambda _image: (True, 1, 2, 5, 6),
        invert=lambda _image: calls["selection"].append("invert") or True,
        grow=lambda _image, _r: calls["selection"].append("grow") or True,
        shrink=lambda _image, _r: calls["selection"].append("shrink") or True,
        feather=lambda _image, _r: calls["selection"].append("feather") or True,
        border=lambda _image, _r: calls["selection"].append("border") or True,
    )
    gimp.ChannelOps = types.SimpleNamespace(REPLACE=0, ADD=1, SUBTRACT=2, INTERSECT=3)
    gimp.HistogramChannel = types.SimpleNamespace(VALUE=0, RED=1, GREEN=2, BLUE=3)
    gimp.TransferMode = types.SimpleNamespace(SHADOWS=0, MIDTONES=1, HIGHLIGHTS=2)
    gimp.DrawableFilter = DrawableFilter
    # GIMP 3 has no MergeFilterMode enum; do not provide one, so any regression
    # to drawable.merge_filter(filter, mode) raises AttributeError.

    gegl = glob["Gegl"]
    gegl.Rectangle = types.SimpleNamespace(new=lambda *args: args)
    gegl.AbyssPolicy = types.SimpleNamespace(NONE=0)
    return image, layer, calls


def _methods(calls, name):
    return [args for method, args in calls["methods"] if method == name]


@pytest.mark.parametrize(
    "method,params,expected",
    [
        ("gimp.auto_levels", {}, "levels_stretch"),
        (
            "gimp.adjust_levels",
            {"low_input": 0.1, "gamma": 1.5, "high_input": 0.9},
            "levels",
        ),
        (
            "gimp.adjust_color_balance",
            {
                "cyan_red": [10, 20, -30],
                "magenta_green": [0, 0, 0],
                "yellow_blue": [-5, 0, 5],
                "preserve_luminosity": False,
            },
            "color_balance",
        ),
        ("gimp.sharpen", {"radius": 2.0, "amount": 0.8}, "merge_filter"),
        ("gimp.invert_colors", {}, "invert"),
    ],
)
def test_adjustment_runs_native_method_and_reports_pixel_change(
    runtime, monkeypatch, method, params, expected
):
    image, layer, calls = setup_host(runtime, monkeypatch)
    result = runtime["_execute_command"](method, {"image_id": 1, "layer_id": 7, **params})
    assert _methods(calls, expected)
    assert result["layer_id"] == 7
    assert result["pixels_changed"] is True
    assert len(result["sha256_before"]) == 64
    assert result["sha256_after"] != result["sha256_before"]


def test_sharpen_accepts_none_returning_set_property(runtime, monkeypatch):
    """PyGObject set_property() returns None; success is checked via get_property."""
    image, layer, calls = setup_host(runtime, monkeypatch)
    result = runtime["_execute_command"](
        "gimp.sharpen", {"image_id": 1, "layer_id": 7, "radius": 2.0, "amount": 0.8}
    )
    assert _methods(calls, "config.set_property") == [
        ("std-dev", 2.0),
        ("scale", 0.8),
    ]
    assert _methods(calls, "merge_filter")
    assert result["radius"] == 2.0
    assert result["amount"] == 0.8


def test_sharpen_rejects_when_config_does_not_apply_values(runtime, monkeypatch):
    """If GIMP clamps/ignores the requested values, sharpen fails cleanly."""
    image, layer, calls = setup_host(runtime, monkeypatch, config_applies=False)
    with pytest.raises(runtime["HostCommandError"], match="sharpen parameters"):
        runtime["_execute_command"](
            "gimp.sharpen", {"image_id": 1, "layer_id": 7, "radius": 2.0, "amount": 0.8}
        )
    assert not _methods(calls, "merge_filter")


def test_adjust_curves_uses_spline_points(runtime, monkeypatch):
    image, layer, calls = setup_host(runtime, monkeypatch)
    result = runtime["_execute_command"](
        "gimp.adjust_curves",
        {
            "image_id": 1,
            "layer_id": 7,
            "channel": "red",
            "points": [[0.0, 0.0], [0.5, 0.6], [1.0, 1.0]],
        },
    )
    spline = _methods(calls, "curves_spline")
    # PyGObject infers the array length: the native call takes (channel, points)
    # only, with no explicit coordinate count.
    assert spline and len(spline[0]) == 2
    assert spline[0][0] == 1  # Gimp.HistogramChannel.RED
    assert spline[0][1] == [0.0, 0.0, 0.5, 0.6, 1.0, 1.0]
    assert result["channel"] == "red"
    assert result["point_count"] == 3
    assert not _methods(calls, "levels")  # no identity levels fallback


def test_color_balance_runs_three_ranges_in_one_undo_group(runtime, monkeypatch):
    image, layer, calls = setup_host(runtime, monkeypatch)
    runtime["_execute_command"](
        "gimp.adjust_color_balance",
        {"image_id": 1, "layer_id": 7, "cyan_red": [10, 20, -30]},
    )
    assert len(_methods(calls, "color_balance")) == 3
    assert _methods(calls, "undo_group_start")
    assert _methods(calls, "undo_group_end")


def test_color_balance_passes_percentage_values_undivided(runtime, monkeypatch):
    """GIMP divides color-balance percentages by 100 internally."""
    image, layer, calls = setup_host(runtime, monkeypatch)
    runtime["_execute_command"](
        "gimp.adjust_color_balance",
        {
            "image_id": 1,
            "layer_id": 7,
            "cyan_red": [10, 20, -30],
            "magenta_green": [40, 50, -60],
            "yellow_blue": [-70, 80, 90],
        },
    )
    # Each call is (mode, preserve_lum, cyan_red, magenta_green, yellow_blue).
    balances = _methods(calls, "color_balance")
    assert [call[2] for call in balances] == [10, 20, -30]
    assert [call[3] for call in balances] == [40, 50, -60]
    assert [call[4] for call in balances] == [-70, 80, 90]


def test_auto_levels_uses_native_histogram_stretch(runtime, monkeypatch):
    """auto_levels must not call levels() with identity defaults (a no-op)."""
    image, layer, calls = setup_host(runtime, monkeypatch)
    runtime["_execute_command"]("gimp.auto_levels", {"image_id": 1, "layer_id": 7})
    assert len(_methods(calls, "levels_stretch")) == 1
    assert not _methods(calls, "levels")


def test_adjustments_refresh_drawable_not_removed_apis(runtime, monkeypatch):
    """In-place edits call drawable.update(), never flush()/image.update()."""
    image, layer, calls = setup_host(runtime, monkeypatch)
    runtime["_execute_command"]("gimp.invert_colors", {"image_id": 1, "layer_id": 7})
    assert _methods(calls, "drawable.update") == [(0, 0, 2, 2)]
    assert not hasattr(layer, "flush")
    assert not hasattr(image, "update")


def test_sharpen_merges_filter_with_single_argument(runtime, monkeypatch):
    """GIMP 3 has no MergeFilterMode; merge_filter takes only the filter."""
    image, layer, calls = setup_host(runtime, monkeypatch)
    runtime["_execute_command"](
        "gimp.sharpen", {"image_id": 1, "layer_id": 7, "radius": 2.0, "amount": 0.8}
    )
    merged = _methods(calls, "merge_filter")
    assert len(merged) == 1
    assert len(merged[0]) == 1  # only the filter object


@pytest.mark.parametrize("changed", [True, False])
def test_pixel_change_flag_reflects_digest(runtime, monkeypatch, changed):
    image, layer, calls = setup_host(runtime, monkeypatch, changed=changed)
    result = runtime["_execute_command"]("gimp.invert_colors", {"image_id": 1, "layer_id": 7})
    assert result["pixels_changed"] is changed


@pytest.mark.parametrize(
    "method,params",
    [
        ("gimp.adjust_levels", {"high_input": 0.0, "low_input": 0.5}),
        ("gimp.adjust_levels", {"high_output": 0.2, "low_output": 0.5}),
        ("gimp.adjust_levels", {"gamma": math.nan}),
        ("gimp.adjust_color_balance", {"cyan_red": [0, 0]}),
        ("gimp.adjust_color_balance", {"cyan_red": [0, 0, 101]}),
        ("gimp.adjust_curves", {"points": [[0, 0], [0, 1]]}),
        ("gimp.adjust_curves", {"points": [[0, 0], [1, 1]], "channel": "luma"}),
        ("gimp.sharpen", {"amount": 11}),
    ],
)
def test_invalid_adjustment_arguments_are_rejected(runtime, monkeypatch, method, params):
    image, layer, calls = setup_host(runtime, monkeypatch)
    with pytest.raises(runtime["HostCommandError"]):
        runtime["_execute_command"](method, {"image_id": 1, "layer_id": 7, **params})
    assert calls["methods"] == []


def test_adjustment_rejects_group_and_locked_layers(runtime, monkeypatch):
    for flag, value in (("is_group_layer", True), ("get_lock_content", True)):
        image, layer, calls = setup_host(runtime, monkeypatch)
        setattr(layer, flag, lambda value=value: value)
        with pytest.raises(runtime["HostCommandError"], match="unlocked non-group drawable"):
            runtime["_execute_command"]("gimp.invert_colors", {"image_id": 1, "layer_id": 7})
        assert calls["methods"] == []


@pytest.mark.parametrize(
    "method,params,expected",
    [
        ("gimp.select_by_color", {"color": [255, 0, 0], "threshold": 20}, "select"),
        ("gimp.invert_selection", {}, "invert"),
        ("gimp.modify_selection", {"mode": "grow", "radius": 5}, "grow"),
        ("gimp.modify_selection", {"mode": "shrink", "radius": 5}, "shrink"),
        ("gimp.modify_selection", {"mode": "feather", "radius": 5}, "feather"),
        ("gimp.modify_selection", {"mode": "border", "radius": 5}, "border"),
    ],
)
def test_selection_commands_return_bounded_bounds(runtime, monkeypatch, method, params, expected):
    image, layer, calls = setup_host(runtime, monkeypatch)
    result = runtime["_execute_command"](method, {"image_id": 1, **params})
    assert calls["selection"] == [expected]
    assert result["selection_non_empty"] is True
    assert result["bounds"] == {"x": 1, "y": 2, "width": 4, "height": 4}
    assert result["changed"] is True


def test_select_by_color_restores_context_on_failure(runtime, monkeypatch):
    image, layer, calls = setup_host(runtime, monkeypatch)
    image.select_color = lambda *_args: False
    with pytest.raises(runtime["HostCommandError"], match="select by color"):
        runtime["_execute_command"](
            "gimp.select_by_color", {"image_id": 1, "color": [255, 0, 0]}
        )
    assert calls["context"] == ["push", "pop"]


def test_select_by_color_restores_context_when_setter_fails(runtime, monkeypatch):
    """A failed context setter after push must still pop (no context leak)."""
    image, layer, calls = setup_host(runtime, monkeypatch)
    glob = runtime["_execute_command"].__globals__["Gimp"]
    glob.context_set_antialias = lambda *_a: False
    with pytest.raises(runtime["HostCommandError"], match="configure color selection"):
        runtime["_execute_command"](
            "gimp.select_by_color", {"image_id": 1, "color": [255, 0, 0]}
        )
    assert calls["context"] == ["push", "pop"]
    assert calls["selection"] == []


@pytest.mark.parametrize(
    "method,params",
    [
        ("gimp.select_by_color", {"color": [255, 0, 0], "threshold": 256}),
        ("gimp.select_by_color", {"color": [255, 0, 0], "operation": "union"}),
        ("gimp.modify_selection", {"mode": "invert"}),
        ("gimp.modify_selection", {"mode": "grow", "radius": -1}),
    ],
)
def test_invalid_selection_arguments_are_rejected(runtime, monkeypatch, method, params):
    image, layer, calls = setup_host(runtime, monkeypatch)
    with pytest.raises(runtime["HostCommandError"]):
        runtime["_execute_command"](method, {"image_id": 1, **params})
    assert calls["selection"] == []


def test_new_tool_scripts_delegate_through_bridge(monkeypatch):
    """Every new native tool has a typed skill entry point."""
    import runpy
    from pathlib import Path

    import dcc_mcp_core.skill

    import dcc_mcp_gimp.skill_tools

    sent = []
    sentinel = object()
    monkeypatch.setattr(dcc_mcp_gimp.skill_tools, "bridge_main", lambda *_args: sentinel)
    monkeypatch.setattr(dcc_mcp_core.skill, "run_main", lambda function: sent.append(function))
    scripts = Path(__file__).resolve().parents[1] / "src/dcc_mcp_gimp/skills/gimp-session/scripts"
    for tool in NEW_TOOLS:
        runpy.run_path(str(scripts / (tool + ".py")), run_name="__main__")
    assert sent == [sentinel] * len(NEW_TOOLS)
