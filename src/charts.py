from __future__ import annotations
import math
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from data import df, work_labels
from data import feature_importance

INCOME_ORDER = ["Low", "Middle", "High"]

HOVERLABEL = dict(
    bgcolor="white", bordercolor="#C9CED6", font=dict(color="#222", size=13)
)

YLORRD = px.colors.sequential.YlOrRd
JOB_SERIES = [
    (0, "No part-time job", YLORRD[3]),
    (1, "Part-time job", YLORRD[7]),
]


def empty_figure(message: str) -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text=message, showarrow=False, font=dict(size=14, color="#667"))
    fig.update_layout(
        template="plotly_white",
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        margin=dict(l=20, r=20, t=20, b=20),
    )
    return fig


def income_job_bars(d: pd.DataFrame) -> go.Figure:
    if d.empty:
        return empty_figure("No students match the current filters")

    stats = (
        d.groupby(["family_income_level", "part_time_job"])["dropout"]
        .agg(rate="mean", n="size")
        .reset_index()
    )

    fig = go.Figure()
    for job, label, color in JOB_SERIES:
        s = (
            stats[stats["part_time_job"] == job]
            .set_index("family_income_level")
            .reindex(INCOME_ORDER)
            .dropna(subset=["rate"])
        )
        fig.add_bar(
            name=label,
            x=s.index,
            y=s["rate"] * 100,
            marker_color=color,
            text=[f"{r:.0%}" for r in s["rate"]],
            textposition="outside",
            customdata=s["n"],
            hovertemplate=(
                f"<b>%{{x}} income | {label}</b><br>"
                "Dropout rate: %{y:.1f}%<br>"
                "Students: %{customdata:,}<extra></extra>"
            ),
        )

    fig.update_layout(
        template="plotly_white",
        hoverlabel=HOVERLABEL,
        barmode="group",
        bargap=0.3,
        bargroupgap=0.05,
        margin=dict(l=50, r=20, t=20, b=50),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        xaxis=dict(
            title="Family income",
            categoryorder="array",
            categoryarray=INCOME_ORDER,
        ),
        yaxis=dict(
            title="Dropout rate (%)",
            rangemode="tozero",
            range=[0, max(stats["rate"].max() * 100 * 1.15, 10)],
            ticksuffix="%",
        ),
        uniformtext=dict(minsize=10, mode="hide"),
    )
    return fig


MAX_WORK_HOURS = int(df["weekly_work_hours"].max())
HOURS_BINS = [-1, 0, 10, 20, 30, math.inf]
HOURS_LABELS = ["0", "1-10", "11-20", "21-30", f"31-{MAX_WORK_HOURS}"]


def hours_income_rates(d: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    hours = pd.cut(d["weekly_work_hours"], HOURS_BINS, labels=HOURS_LABELS)
    stats = d.groupby([hours, d["family_income_level"]], observed=False)["dropout"].agg(
        rate="mean", n="size"
    )
    rate = (
        stats["rate"].unstack().reindex(index=HOURS_LABELS, columns=INCOME_ORDER) * 100
    )
    n = stats["n"].unstack().reindex(index=HOURS_LABELS, columns=INCOME_ORDER).fillna(0)
    return rate, n


def full_data_range(step: int = 5) -> tuple[int, int]:
    rate, _ = hours_income_rates(df)
    lo = math.floor(rate.min().min() / step) * step
    hi = math.ceil(rate.max().max() / step) * step
    return lo, hi


HEATMAP_RANGE = full_data_range()


def hours_income_heatmap(d: pd.DataFrame) -> go.Figure:
    if d.empty:
        return empty_figure("No students match the current filters")

    rate, n = hours_income_rates(d)
    labels = [
        ["" if pd.isna(v) else f"{v:.0f}%" for v in row_v] for row_v in rate.values
    ]

    fig = go.Figure(
        go.Heatmap(
            z=rate.values,
            x=INCOME_ORDER,
            y=HOURS_LABELS,
            text=labels,
            texttemplate="%{text}",
            customdata=n.values,
            zmin=HEATMAP_RANGE[0],
            zmax=HEATMAP_RANGE[1],
            colorscale="YlOrRd",
            xgap=2,
            ygap=2,
            hoverongaps=False,
            colorbar=dict(
                title=dict(text="Dropout %", side="right"), ticksuffix="%", thickness=12
            ),
            hovertemplate=(
                "<b>%{x} income | %{y} h/week</b><br>"
                "Dropout rate: %{z:.1f}%<br>"
                "Students: %{customdata:,}<extra></extra>"
            ),
        )
    )
    fig.update_layout(
        template="plotly_white",
        hoverlabel=HOVERLABEL,
        margin=dict(l=50, r=20, t=20, b=50),
        xaxis=dict(title="Family income"),
        yaxis=dict(title="Work hours / week"),
    )
    return fig


def rgba(rgb: str, alpha: float) -> str:
    # adds transparency by rewriting "rgb(r,g,b)" to "rgba(r,g,b,alpha)"
    return rgb.replace("rgb(", "rgba(").replace(")", f",{alpha})")


# label -> (column, is_rate, value format, unit suffix)
metrics = {
    "Dropout rate": ("dropout", True, ".1f", "%"),
    "Avg. stress": ("stress_level", False, ".2f", ""),
    "Avg. sleep (h)": ("sleep_hours", False, ".1f", " h"),
}

groups = [
    (1, "First generation", YLORRD[7], rgba(YLORRD[7], 0.15)),
    (0, "Not first generation", YLORRD[3], rgba(YLORRD[3], 0.25)),
]


def work_hours_chart(d, metric_label="Dropout rate"):
    if d.empty:
        return empty_figure("No students match the current filters")

    col, is_rate, fmt, unit = metrics[metric_label]
    scale = 100 if is_rate else 1
    value_name = metric_label.removeprefix("Avg. ").split(" (")[0].capitalize()
    fig = go.Figure()

    for flag, name, line_col, band_col in groups:
        sub = d[d["first_generation"] == flag]
        g = (
            sub.groupby("work_bin", observed=False)[col]
            .agg(["mean", "std", "count"])
            .reindex(work_labels)
        )
        if is_rate:
            se = np.sqrt(g["mean"] * (1 - g["mean"]) / g["count"])
        else:
            se = g["std"] / np.sqrt(g["count"])

        y = g["mean"] * scale
        lo = (g["mean"] - 1.96 * se) * scale
        hi = (g["mean"] + 1.96 * se) * scale

        fig.add_trace(
            go.Scatter(
                x=work_labels,
                y=hi,
                mode="lines",
                line=dict(width=0),
                showlegend=False,
                hoverinfo="skip",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=work_labels,
                y=lo,
                mode="lines",
                line=dict(width=0),
                fill="tonexty",
                fillcolor=band_col,
                showlegend=False,
                hoverinfo="skip",
            )
        )

        fig.add_trace(
            go.Scatter(
                x=work_labels,
                y=y,
                name=name,
                mode="lines+markers",
                line=dict(color=line_col, width=2.5),
                marker=dict(size=7),
                customdata=np.column_stack([lo, hi, g["count"]]),
                hovertemplate=(
                    f"<b>%{{x}} h/week | {name}</b><br>"
                    f"{value_name}: %{{y:{fmt}}}{unit}<br>"
                    f"Likely range (95%):%{{customdata[0]:{fmt}}}-%{{customdata[1]:{fmt}}}{unit}<br>"
                    "Students: %{customdata[2]:,}<extra></extra>"
                ),
            )
        )

    fig.update_layout(
        template="plotly_white",
        hoverlabel=HOVERLABEL,
        margin=dict(l=50, r=20, t=20, b=50),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        xaxis_title="Work hours / week",
        yaxis=dict(
            title=metric_label + (" (%)" if is_rate else ""),
            ticksuffix="%" if is_rate else "",
        ),
    )
    return fig


def importance_chart(d):
    if d.empty:
        return empty_figure("No students match the current filters")

    s = feature_importance(d)
    if s is None:
        return empty_figure("Not enough data for this selection")

    s = s.reindex(s.abs().sort_values(ascending=False).index)
    colors = [YLORRD[7] if v > 0 else YLORRD[3] for v in s]
    direction = ["Raises dropout risk" if v > 0 else "Lowers dropout risk" for v in s]
    fig = go.Figure(
        go.Bar(
            x=s.values,
            y=s.index,
            orientation="h",
            marker_color=colors,
            customdata=direction,
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Standardized effect: %{x:+.2f}<br>"
                "%{customdata}<extra></extra>"
            ),
        )
    )
    fig.update_layout(
        template="plotly_white",
        hoverlabel=HOVERLABEL,
        margin=dict(l=10, r=20, t=20, b=50),
        xaxis=dict(
            title="Standardized effect on dropout risk",
            zeroline=True,
            zerolinecolor="gray",
        ),
        yaxis=dict(autorange="reversed"),
    )
    return fig
