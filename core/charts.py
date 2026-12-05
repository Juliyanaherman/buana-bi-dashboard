"""Fungsi pembuat grafik Plotly. Semua grafik memakai gaya yang seragam."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from . import config as C
from . import fmt

FONT = "Inter, Segoe UI, system-ui, sans-serif"
RP_HOVER = "Rp %{y:,.0f}"


def style(fig: go.Figure, height: int = 340, legend: bool = True, hover: str | None = "x unified") -> go.Figure:
    fig.update_layout(
        template="plotly_white", height=height, margin=dict(l=4, r=4, t=10, b=4),
        font=dict(family=FONT, size=12, color=C.TEXT), colorway=C.COLORWAY,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", separators=",.",
        hoverlabel=dict(bgcolor="white", bordercolor=C.GREY_LIGHT, font=dict(family=FONT, size=12)),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, title=None) if legend else None,
        showlegend=legend,
    )
    if hover:
        fig.update_layout(hovermode=hover)
    fig.update_xaxes(showgrid=False, linecolor=C.GREY_LIGHT, title=None)
    fig.update_yaxes(gridcolor="#EEF1F6", zeroline=False, title=None)
    return fig


def _empty(msg: str = "Tidak ada data") -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text=msg, showarrow=False, font=dict(color=C.GREY, size=14))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return style(fig, 200, legend=False, hover=None)


# ----------------------------------------------------------------------- tren waktu
def trend(ts: pd.DataFrame, y: str, name: str, money: bool = True, ma: int | None = None, area: bool = True) -> go.Figure:
    if ts.empty:
        return _empty()
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=ts["period"], y=ts[y], name=name, mode="lines+markers" if len(ts) <= 40 else "lines",
        line=dict(color=C.NAVY, width=2.2), marker=dict(size=5),
        fill="tozeroy" if area else None, fillcolor="rgba(11,37,69,.07)",
        hovertemplate=(RP_HOVER if money else "%{y:,.0f}") + "<extra>" + name + "</extra>",
    ))
    if ma and len(ts) >= ma:
        fig.add_trace(go.Scatter(
            x=ts["period"], y=ts[y].rolling(ma, min_periods=ma).mean(), name=f"Rata-rata {ma} periode",
            mode="lines", line=dict(color=C.BLUE, width=2, dash="dash"),
            hovertemplate=(RP_HOVER if money else "%{y:,.0f}") + f"<extra>MA {ma}</extra>",
        ))
    fig.update_yaxes(tickformat=",.0f")
    return style(fig)


def bar_period(ts: pd.DataFrame, ys: dict[str, str], money: bool = True, barmode: str = "group", labels: bool = True) -> go.Figure:
    """ys: {kolom: label}."""
    if ts.empty:
        return _empty()
    fig = go.Figure()
    for i, (col, lab) in enumerate(ys.items()):
        fig.add_trace(go.Bar(
            x=ts["period"], y=ts[col], name=lab, marker_color=C.COLORWAY[i % len(C.COLORWAY)],
            text=[fmt.rp_short(v) if money else fmt.num(v) for v in ts[col]] if labels and len(ts) <= 12 else None,
            textposition="outside", cliponaxis=False,
            hovertemplate=(RP_HOVER if money else "%{y:,.0f}") + f"<extra>{lab}</extra>",
        ))
    fig.update_layout(barmode=barmode, bargap=0.28)
    fig.update_yaxes(tickformat=",.0f")
    return style(fig)


def month_bar(m: pd.DataFrame, col: str, label: str, money: bool = True) -> go.Figure:
    if m.empty:
        return _empty()
    x = [f"{C.MONTH_ID[d.month]} {d.year}" for d in m["month"]]
    fig = go.Figure(go.Bar(
        x=x, y=m[col], marker_color=C.NAVY, name=label,
        text=[fmt.rp_short(v) if money else fmt.num(v) for v in m[col]], textposition="outside", cliponaxis=False,
        hovertemplate=(RP_HOVER if money else "%{y:,.0f}") + f"<extra>{label}</extra>",
    ))
    fig.update_layout(bargap=0.4)
    fig.update_yaxes(tickformat=",.0f")
    return style(fig, legend=False)


# ----------------------------------------------------------------------- kategori / produk
def hbar(df: pd.DataFrame, x: str, y: str, label: str, money: bool = False, color: str = C.NAVY, height: int | None = None) -> go.Figure:
    if df.empty:
        return _empty()
    d = df.iloc[::-1]
    fig = go.Figure(go.Bar(
        x=d[x], y=d[y], orientation="h", marker_color=color, name=label,
        text=[fmt.rp_short(v) if money else fmt.num(v) for v in d[x]], textposition="outside", cliponaxis=False,
        hovertemplate="%{y}<br>" + ("Rp %{x:,.0f}" if money else "%{x:,.0f}") + f"<extra>{label}</extra>",
    ))
    fig.update_xaxes(showgrid=True, gridcolor="#EEF1F6", tickformat=",.0f", range=[0, float(d[x].max()) * 1.22 if d[x].max() > 0 else 1])
    fig.update_yaxes(showgrid=False)
    return style(fig, height or max(260, 30 * len(d) + 60), legend=False, hover="closest")


def donut(df: pd.DataFrame, names: str, values: str, hole_label: str = "") -> go.Figure:
    if df.empty:
        return _empty()
    fig = go.Figure(go.Pie(
        labels=df[names], values=df[values], hole=0.62, sort=False, marker=dict(colors=C.COLORWAY, line=dict(color="white", width=2)),
        textinfo="percent", hovertemplate="%{label}<br>%{value:,.0f} (%{percent})<extra></extra>",
    ))
    fig.add_annotation(text=hole_label, showarrow=False, font=dict(size=12, color=C.GREY))
    return style(fig, 320, legend=True, hover=None).update_layout(legend=dict(orientation="v", x=1.0, y=0.5))


def grouped_by_category(df: pd.DataFrame, cols: dict[str, str], money: bool = True) -> go.Figure:
    """df punya kolom 'category'. cols: {kolom: label}."""
    if df.empty:
        return _empty()
    fig = go.Figure()
    for i, (c, lab) in enumerate(cols.items()):
        fig.add_trace(go.Bar(x=df["category"], y=df[c], name=lab, marker_color=C.COLORWAY[i % len(C.COLORWAY)],
                             hovertemplate=(RP_HOVER if money else "%{y:,.0f}") + f"<extra>{lab}</extra>"))
    fig.update_layout(barmode="group", bargap=0.3)
    fig.update_yaxes(tickformat=",.0f")
    return style(fig)


def stacked_category_month(df: pd.DataFrame, value_label: str, money: bool = True) -> go.Figure:
    """df: kolom month, category, value."""
    if df.empty:
        return _empty()
    d = df.copy()
    d["bulan"] = [f"{C.MONTH_ID[m.month]} {m.year}" for m in d["month"]]
    order = d.sort_values("month")["bulan"].unique().tolist()
    fig = px.bar(d, x="bulan", y="value", color="category", category_orders={"bulan": order}, color_discrete_sequence=C.COLORWAY)
    fig.update_traces(hovertemplate=(RP_HOVER if money else "%{y:,.0f}") + "<extra>%{fullData.name}</extra>")
    fig.update_layout(barmode="stack", bargap=0.35)
    fig.update_yaxes(tickformat=",.0f")
    return style(fig)


def heatmap(pivot: pd.DataFrame, money: bool = True, fmt_z: str | None = None) -> go.Figure:
    if pivot.empty:
        return _empty()
    cols = [f"{C.MONTH_ID[c.month]} {c.year}" if hasattr(c, "month") else str(c) for c in pivot.columns]
    z = pivot.values
    fig = go.Figure(go.Heatmap(
        z=z, x=cols, y=pivot.index.tolist(), colorscale=[[0, "#F1F4F9"], [0.5, "#8DA9C4"], [1, C.NAVY]],
        hovertemplate="%{y} · %{x}<br>" + ("Rp %{z:,.0f}" if money else "%{z:,.0f}") + "<extra></extra>",
        colorbar=dict(thickness=10, len=0.8, outlinewidth=0),
        text=[[fmt.rp_short(v) if money else fmt.num(v) for v in row] for row in z], texttemplate="%{text}", textfont=dict(size=11),
    ))
    fig.update_yaxes(autorange="reversed", showgrid=False)
    return style(fig, max(240, 44 * len(pivot) + 60), legend=False, hover="closest")


def weekday_bar(w: pd.DataFrame, col: str, label: str, money: bool = True) -> go.Figure:
    if w.empty:
        return _empty()
    names = [C.DAY_ID[i] for i in w["weekday"]]
    vals = w[col]
    colors = [C.NAVY if v == vals.max() else C.SKY for v in vals]
    fig = go.Figure(go.Bar(
        x=names, y=vals, marker_color=colors,
        text=[fmt.rp_short(v) if money else fmt.num(v, 1) for v in vals], textposition="outside", cliponaxis=False,
        hovertemplate=(RP_HOVER if money else "%{y:,.1f}") + f"<extra>{label}</extra>",
    ))
    fig.update_layout(bargap=0.35)
    fig.update_yaxes(tickformat=",.0f")
    return style(fig, 300, legend=False)


# ------------------------------------------------------------------------ revenue & profit
def revenue_profit_lines(ts: pd.DataFrame) -> go.Figure:
    if ts.empty:
        return _empty()
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=ts["period"], y=ts["revenue"], name="Revenue", mode="lines", line=dict(color=C.NAVY, width=2.4),
                             hovertemplate=RP_HOVER + "<extra>Revenue</extra>"))
    fig.add_trace(go.Scatter(x=ts["period"], y=ts["profit"], name="Profit", mode="lines", line=dict(color=C.BLUE, width=2.4),
                             fill="tozeroy", fillcolor="rgba(47,109,181,.10)", hovertemplate=RP_HOVER + "<extra>Profit</extra>"))
    fig.update_yaxes(tickformat=",.0f")
    return style(fig)


def margin_trend(ts: pd.DataFrame, overall: float | None) -> go.Figure:
    if ts.empty:
        return _empty()
    fig = go.Figure(go.Scatter(x=ts["period"], y=ts["margin"], mode="lines+markers", name="Margin", line=dict(color=C.NAVY, width=2.2),
                               marker=dict(size=5), hovertemplate="%{y:.1f}%<extra>Margin</extra>"))
    if overall is not None and not np.isnan(overall):
        fig.add_hline(y=overall, line_dash="dot", line_color=C.GREY, annotation_text=f"Rata-rata {fmt.pct(overall)}", annotation_position="top left")
    fig.update_yaxes(ticksuffix="%")
    return style(fig, legend=False)


def waterfall(revenue: float, cost: float, profit: float) -> go.Figure:
    fig = go.Figure(go.Waterfall(
        x=["Revenue", "Biaya (HPP)", "Profit"], measure=["absolute", "relative", "total"], y=[revenue, -cost, 0],
        connector=dict(line=dict(color=C.GREY_LIGHT)), increasing=dict(marker=dict(color=C.NAVY)),
        decreasing=dict(marker=dict(color=C.GREY)), totals=dict(marker=dict(color=C.BLUE)),
        text=[fmt.rp_short(revenue), fmt.rp_short(-cost), fmt.rp_short(profit)], textposition="outside",
        hovertemplate="%{x}<br>Rp %{y:,.0f}<extra></extra>",
    ))
    fig.update_yaxes(tickformat=",.0f")
    return style(fig, 320, legend=False, hover="closest")


def product_scatter(df: pd.DataFrame) -> go.Figure:
    """Qty (x) vs margin (y), ukuran = revenue."""
    if df.empty:
        return _empty()
    d = df.dropna(subset=["margin"])
    fig = px.scatter(d, x="qty", y="margin", size="revenue", color="category", hover_name="product",
                     color_discrete_sequence=C.COLORWAY, size_max=42,
                     custom_data=["revenue", "profit"])
    fig.update_traces(hovertemplate="<b>%{hovertext}</b><br>Qty: %{x:,.0f}<br>Margin: %{y:.1f}%<br>Revenue: Rp %{customdata[0]:,.0f}<br>Profit: Rp %{customdata[1]:,.0f}<extra></extra>")
    fig.add_hline(y=float(np.average(d["margin"], weights=d["revenue"])), line_dash="dot", line_color=C.GREY)
    fig.add_vline(x=float(d["qty"].median()), line_dash="dot", line_color=C.GREY)
    fig.update_yaxes(ticksuffix="%")
    return style(fig, 420, hover="closest")


# ----------------------------------------------------------------------------- pelanggan
def histogram(values: pd.Series, xlabel: str, nbins: int = 20) -> go.Figure:
    if values.empty:
        return _empty()
    fig = px.histogram(values.to_frame("v"), x="v", nbins=nbins, color_discrete_sequence=[C.NAVY])
    fig.update_traces(hovertemplate=xlabel + ": %{x}<br>Jumlah: %{y}<extra></extra>", marker_line_color="white", marker_line_width=1)
    fig.update_layout(bargap=0.05)
    fig.update_xaxes(title=xlabel)
    fig.update_yaxes(title="Frekuensi")
    return style(fig, 300, legend=False, hover="closest")


def new_vs_returning(nv: pd.DataFrame) -> go.Figure:
    if nv.empty:
        return _empty()
    d = nv.copy()
    d["bulan"] = [f"{C.MONTH_ID[m.month]} {m.year}" for m in d["month"]]
    order = d.sort_values("month")["bulan"].unique().tolist()
    fig = px.bar(d, x="bulan", y="customers", color="segment", category_orders={"bulan": order, "segment": ["Baru", "Lama"]},
                 color_discrete_map={"Baru": C.BLUE, "Lama": C.NAVY})
    fig.update_layout(barmode="stack", bargap=0.4)
    return style(fig)


# ----------------------------------------------------------------------------- rules
def rules_scatter(r: pd.DataFrame) -> go.Figure:
    if r.empty:
        return _empty()
    fig = px.scatter(r, x="support", y="confidence", color="lift", size="lift", hover_name="Rule",
                     color_continuous_scale=[[0, "#B8C4D6"], [1, C.NAVY]], size_max=16)
    fig.update_traces(hovertemplate="<b>%{hovertext}</b><br>Support: %{x:.3f}<br>Confidence: %{y:.3f}<br>Lift: %{marker.color:.2f}<extra></extra>")
    fig.update_coloraxes(colorbar=dict(title="Lift", thickness=10, outlinewidth=0))
    fig.update_xaxes(title="Support")
    fig.update_yaxes(title="Confidence")
    return style(fig, 380, legend=False, hover="closest")
