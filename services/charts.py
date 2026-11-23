import math
import plotly.graph_objects as go
from typing import List, Dict, Any


def build_scouting_scatter(
    players: List[Dict[str, Any]],
    median_val_m: float,
    median_output: float
) -> str:
    """
    Generates a full-width, clean Plotly scatter plot matching the ScoutBoard mockup.
    """
    valid_players = [
        p for p in players
        if p.get("market_value_in_eur") is not None
        and p["market_value_in_eur"] > 0
        and p.get("contrib_per_90") is not None
    ]

    if not valid_players:
        return "<div class='text-muted text-center py-5'>No player valuation data available for this filter.</div>"

    undervalued = [p for p in valid_players if p.get("is_undervalued")]
    regular = [p for p in valid_players if not p.get("is_undervalued")]

    fig = go.Figure()

    # 1. Other players (muted slate dots)
    fig.add_trace(go.Scatter(
        x=[round(p["market_value_in_eur"] / 1e6, 2) for p in regular],
        y=[p["contrib_per_90"] for p in regular],
        mode="markers",
        name="Other players",
        customdata=[[p["name"], p.get("current_club_name", "Unknown"), p["total_minutes"]] for p in regular],
        marker=dict(color="#8c9691", size=8, opacity=0.75, line=dict(width=0.8, color="#ffffff")),
        hovertemplate="<b>%{customdata[0]}</b><br>Club: %{customdata[1]}<br>Value: €%{x}M<br>G+A/90: %{y} (%{customdata[2]} mins)<extra></extra>"
    ))

    # 2. Possibly undervalued players (amber dots)
    fig.add_trace(go.Scatter(
        x=[round(p["market_value_in_eur"] / 1e6, 2) for p in undervalued],
        y=[p["contrib_per_90"] for p in undervalued],
        mode="markers",
        name="Possibly undervalued",
        customdata=[[p["name"], p.get("current_club_name", "Unknown"), p["total_minutes"]] for p in undervalued],
        marker=dict(color="#d97706", size=9.5, opacity=0.92, line=dict(width=1, color="#ffffff")),
        hovertemplate="<b>%{customdata[0]}</b> ★ Undervalued<br>Club: %{customdata[1]}<br>Value: €%{x}M<br>G+A/90: %{y} (%{customdata[2]} mins)<extra></extra>"
    ))

    y_vals = [p["contrib_per_90"] for p in valid_players]
    min_y = max(0, min(y_vals) - 0.06)
    max_y = max(y_vals) + 0.08

    x_vals = [p["market_value_in_eur"] / 1e6 for p in valid_players]
    min_x = max(0.2, min(x_vals) * 0.85)
    max_x = max(x_vals) * 1.15

    # Shaded top-left undervalued quadrant + properly positioned median lines
    if median_val_m > 0 and median_output > 0:
        fig.add_shape(
            type="rect",
            x0=min_x, x1=median_val_m,
            y0=median_output, y1=max_y,
            fillcolor="rgba(254, 243, 199, 0.55)",
            line=dict(width=0),
            layer="below"
        )
        # Vertical median line + properly log-positioned label
        fig.add_shape(
            type="line",
            x0=median_val_m, x1=median_val_m,
            y0=min_y, y1=max_y,
            line=dict(color="#94a3b8", width=1.2, dash="dot")
        )
        fig.add_annotation(
            x=math.log10(median_val_m),
            y=max_y,
            text=f" median value (€{median_val_m}M)",
            showarrow=False,
            xanchor="left",
            yanchor="top",
            font=dict(size=10.5, color="#64748b")
        )

        # Horizontal median line + right-aligned label
        fig.add_shape(
            type="line",
            x0=min_x, x1=max_x,
            y0=median_output, y1=median_output,
            line=dict(color="#94a3b8", width=1.2, dash="dot")
        )
        fig.add_annotation(
            x=math.log10(max_x),
            y=median_output,
            text=f"median output ({median_output})",
            showarrow=False,
            xanchor="right",
            yanchor="bottom",
            font=dict(size=10.5, color="#64748b")
        )

    fig.update_layout(
        autosize=True,
        margin=dict(l=50, r=20, t=15, b=45),
        height=340,
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
        xaxis=dict(
            title="Market value, € millions",
            type="log",
            range=[math.log10(min_x), math.log10(max_x)],
            tickvals=[0.5, 2, 5, 15, 50, 150],
            ticktext=["€0.5M", "€2M", "€5M", "€15M", "€50M", "€150M"],
            tickangle=0,
            gridcolor="#f1f5f9",
            zeroline=False
        ),
        yaxis=dict(
            title="Goal contributions per 90",
            range=[min_y, max_y],
            gridcolor="#f1f5f9",
            zeroline=False
        ),
        legend=dict(orientation="h", yanchor="top", y=-0.22, xanchor="left", x=0)
    )

    return fig.to_html(
        full_html=False,
        include_plotlyjs="cdn",
        config={"displayModeBar": False, "responsive": True}
    )


def build_valuation_line_chart(valuations: List[Dict[str, Any]], player_name: str) -> str:
    """
    Generates a forest-green Plotly line chart tracking a player's market value over time.
    """
    fig = go.Figure()

    if valuations:
        dates = [v["date"] for v in valuations]
        values_m = [round(v["market_value_in_eur"] / 1e6, 2) for v in valuations]

        fig.add_trace(go.Scatter(
            x=dates,
            y=values_m,
            mode="lines+markers",
            name=player_name,
            line=dict(color="#21714b", width=2.5),
            marker=dict(color="#21714b", size=7),
            hovertemplate="Date: %{x}<br>Market Value: €%{y}M<extra></extra>"
        ))

    fig.update_layout(
        autosize=True,
        margin=dict(l=45, r=20, t=15, b=35),
        height=300,
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
        showlegend=False,
        xaxis=dict(showgrid=False),
        yaxis=dict(
            rangemode="tozero",
            tickprefix="€",
            ticksuffix="M",
            gridcolor="#f1f5f9"
        )
    )

    return fig.to_html(
        full_html=False,
        include_plotlyjs="cdn",
        config={"displayModeBar": False, "responsive": True}
    )