from __future__ import annotations

import plotly.graph_objects as go


def render_radar(score: dict[str, int]) -> go.Figure:
    axes = [
        ("complexity", "복잡도"),
        ("ambiguity", "모호도"),
        ("failure_cost", "실패 비용"),
        ("novelty", "신규성"),
        ("quality_requirement", "품질 요구"),
    ]
    values = [score.get(k, 0) for k, _ in axes]
    labels = [label for _, label in axes]
    # close the polygon
    values_closed = values + [values[0]]
    labels_closed = labels + [labels[0]]
    fig = go.Figure(
        data=go.Scatterpolar(
            r=values_closed,
            theta=labels_closed,
            fill="toself",
            name="risk",
        )
    )
    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 2], dtick=1)),
        showlegend=False,
        height=320,
        margin=dict(l=20, r=20, t=20, b=20),
    )
    return fig
