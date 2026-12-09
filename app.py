"""SteelPlan: an interactive decision-support portfolio for steel production."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import threading

import pandas as pd
import plotly.express as px
import pulp
import streamlit as st

from src.data_loader import load_data
from src.model import solve_model
from src.validation import validate_orders

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="SteelPlan · Production intelligence", page_icon="◈", layout="wide")
st.markdown("""<style>
.block-container{max-width:1400px;padding-top:2.8rem}
h1{font-size:3rem!important;letter-spacing:-1.7px;font-weight:750!important}
h2,h3{letter-spacing:-.5px}
[data-testid="stMetric"]{background:white;border:1px solid #e1e7ef;border-radius:14px;padding:20px}
[data-testid="stMetricLabel"]{color:#64748b}
[data-testid="stSidebar"]{border-right:1px solid #e1e7ef}
.eyebrow{font-size:12px;letter-spacing:2px;color:#087f70;font-weight:700}
.hero-note{color:#64748b;font-size:17px;max-width:800px;line-height:1.6}
</style>""", unsafe_allow_html=True)


@st.cache_data
def input_data():
    return load_data(ROOT / "Donnees_MaghrebSteel.xlsx")


@st.cache_data
def archived(name):
    return pd.read_csv(ROOT / "outputs" / f"{name}.csv")


@st.cache_resource
def solver_lock():
    return threading.Lock()


def chart(fig):
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font_color="#172a46", margin=dict(l=10, r=10, t=35, b=10),
                      legend_title_text="", colorway=["#087f70", "#244b78", "#70baa9", "#e5ae5a", "#8495b0"])
    st.plotly_chart(fig, use_container_width=True)


data = input_data()
with st.sidebar:
    st.markdown("## ◈ SteelPlan")
    st.caption("OPERATIONS RESEARCH / CASE STUDY")
    st.divider()
    st.markdown("### Scenario lab")
    st.caption("Adjust assumptions, then solve a new four-week plan.")
    hrc = st.slider("HRC price multiplier", 0.8, 1.3, 1.0, 0.05)
    outage = st.slider("Extra LGB downtime · week 2 (days)", 0.0, 5.0, 0.0, 0.5)
    campaigns = st.checkbox("One product campaign per line / week")
    seconds = st.select_slider("Solver budget (seconds)", options=[10, 30, 60], value=30)
    run = st.button("Optimize scenario →", type="primary", use_container_width=True)
    if st.button("Restore reference results", use_container_width=True):
        st.session_state.pop("result", None)
        st.session_state.pop("scenario_label", None)
    st.divider()
    st.markdown("**Python · PuLP · CBC**")
    st.caption("Academic case study inspired by Maghreb Steel. No company affiliation or production deployment is implied.")
    st.link_button("Explore the source ↗", "https://github.com/adam1861/Projet-de-Recherche-Op-rationnelle")

st.markdown('<div class="eyebrow">DECISION SCIENCE / STEEL MANUFACTURING</div>', unsafe_allow_html=True)
st.title("Turn capacity into opportunity.")
st.markdown('<p class="hero-note">Choose the right orders. Route production across seven process lines. Explore the trade-offs between contribution margin, material availability and delivery commitments.</p>', unsafe_allow_html=True)

with st.expander("Edit the order book", expanded=False):
    st.caption("Modify quantities, prices and due weeks. Apply changes with Optimize scenario. Workbook column names are preserved for reproducibility.")
    edited = st.data_editor(data.orders, num_rows="fixed", hide_index=True, use_container_width=True,
        disabled=[c for c in data.orders.columns if c not in ["Tonnage", "Prix", "DueWeek"]],
        column_config={"Tonnage": st.column_config.NumberColumn(min_value=0.01),
                       "Prix": st.column_config.NumberColumn(min_value=0.0),
                       "DueWeek": st.column_config.NumberColumn(min_value=1, max_value=4, step=1)})

if run:
    errors = validate_orders(edited, data)
    if errors:
        st.error(" ".join(errors))
    elif not solver_lock().acquire(blocking=False):
        st.warning("The shared demo solver is busy. Please try again shortly.")
    else:
        try:
            with st.spinner("Allocating orders and production capacity…"):
                result = solve_model(replace(data, orders=edited.copy()), hrc_multiplier=hrc,
                                     extra_lgb_stop_week2=outage, campaigns=campaigns, time_limit=seconds)
            st.session_state.result = result
            st.session_state.scenario_label = f"HRC ×{hrc:.2f} · LGB outage {outage:g}d · campaigns {'on' if campaigns else 'off'}"
        except (ValueError, RuntimeError, pulp.PulpSolverError) as exc:
            st.error(f"The scenario could not produce a usable plan: {exc}")
        finally:
            solver_lock().release()

result = st.session_state.get("result")
if result is None:
    orders, capacity, hrc_table = archived("base_orders"), archived("base_capacity"), archived("base_hrc")
    objective = float(archived("summary").iloc[0].objective_mad)
    st.caption("REFERENCE RUN · Archived feasible plan · Optimality not independently certified · Change assumptions in the scenario lab to run CBC live.")
else:
    orders, capacity, hrc_table, objective = result.orders, result.capacity, result.hrc, result.objective
    st.caption(f"LIVE SCENARIO · {st.session_state.scenario_label} · {result.status} · {result.runtime_s:.1f}s")
    if result.status != "Optimal":
        st.info("A feasible plan was found within the solve budget. A better plan may exist.")

served = orders.loc[orders.accepted, "tonnage"].sum()
total = orders.tonnage.sum()
a, b, c, d = st.columns(4)
a.metric("Contribution margin", f"{objective / 1e6:.2f} MMAD")
b.metric("Demand served · by tonnes", f"{served / total:.1%}" if total else "0%")
c.metric("Orders accepted", f"{int(orders.accepted.sum())} / {len(orders)}")
d.metric("Scheduled deliveries", f"{served:,.0f} t")
st.write("")
plan_tab, orders_tab, material_tab, scenarios_tab, method_tab = st.tabs(["Capacity overview", "Order decisions", "Raw materials", "Scenario comparison", "Model & assumptions"])
with plan_tab:
    left, right = st.columns([1.5, 1])
    with left:
        st.subheader("Where the plan meets its limits")
        st.caption("Peak utilization across product families for each line and week; these are family-specific capacity constraints.")
        heat = capacity.pivot_table(index="line", columns="week", values="utilization", aggfunc="max").reindex(["PK", "CRMA", "CRMB", "BAF", "SKP", "LGA", "LGB"])
        chart(px.imshow(heat * 100, text_auto=".0f", aspect="auto", color_continuous_scale=["#edf6f3", "#087f70"], zmin=0, zmax=100, labels=dict(x="Week", y="Process line", color="Utilization %")))
    with right:
        st.subheader("Accepted volume by product")
        volume = orders[orders.accepted].groupby("family", as_index=False).tonnage.sum()
        chart(px.bar(volume, x="tonnage", y="family", orientation="h", labels={"tonnage": "Delivered tonnes", "family": ""}, color_discrete_sequence=["#087f70"]))
    with st.expander("Inspect capacity constraints"):
        st.dataframe(capacity, hide_index=True, use_container_width=True)
with orders_tab:
    st.subheader("An auditable decision for every order")
    filter_value = st.radio("Show", ["All orders", "Accepted", "Declined"], horizontal=True)
    view = orders if filter_value == "All orders" else orders[orders.accepted == (filter_value == "Accepted")]
    st.dataframe(view, hide_index=True, use_container_width=True)
    st.download_button("Download order decisions · CSV", orders.to_csv(index=False).encode("utf-8-sig"), "steelplan-orders.csv", "text/csv")
    if result is not None:
        st.download_button("Download production schedule · CSV", result.decisions.to_csv(index=False).encode("utf-8-sig"), "steelplan-schedule.csv", "text/csv")
with material_tab:
    st.subheader("Hot-rolled coil availability")
    chart(px.bar(hrc_table, x="grade", y=["used_t", "available_t"], barmode="group", labels={"value": "Tonnes", "grade": "Steel grade"}))
    st.dataframe(hrc_table, hide_index=True, use_container_width=True)
with scenarios_tab:
    st.subheader("How resilient is the reference plan?")
    st.caption("Archived experiments on the original workbook; these do not reflect your edits. Time-limited MIP values are feasible incumbents, not certified optima. LP is an upper bound, not an executable order plan.")
    summary = archived("summary")
    comparison = summary[summary.scenario.isin(["base", "hrc_plus_10", "lgb_panne_s2", "commande_urgente"])].copy()
    comparison["Margin (MMAD)"] = comparison.objective_mad / 1e6
    comparison["Scenario"] = comparison.scenario.map({"base": "Reference", "hrc_plus_10": "HRC price +10%", "lgb_panne_s2": "LGB outage +2 days", "commande_urgente": "Urgent order"})
    chart(px.bar(comparison, x="Scenario", y="Margin (MMAD)", color="Scenario"))
    st.dataframe(comparison[["Scenario", "Margin (MMAD)", "accepted_orders", "service_rate", "runtime_s"]], hide_index=True, use_container_width=True)
with method_tab:
    st.subheader("From industrial constraints to a decision model")
    st.markdown("""A mixed-integer linear program chooses whether to accept each order, its route and its production weeks over a four-week horizon. The objective maximizes contribution margin after material, processing, delay and storage costs.

- **Feasibility:** order uniqueness, route eligibility, weekly capacity, HRC availability and inventory bounds.
- **Process network:** pickling → cold rolling → annealing / skin pass / galvanizing, with product-dependent routes.
- **Routing rule:** thickness below 0.6 mm uses LGA; above 0.6 mm uses LGB. Exactly 0.6 mm has no downstream galvanizing route in this implementation. PPGI is LGA-only; Quarto is excluded.
- **Scope:** deterministic demand and costs, aggregated interprocess stocks, family-specific line capacities. Priority labels are descriptive; they do not enforce acceptance.
- **Interpretation:** a finite time budget may return a feasible incumbent. LP shadow prices describe the continuous relaxation and are not exact marginal values for the integer problem.

The workbook and original French report are included as academic source material. Reported margins are model outputs, not measured business savings.""")
    st.link_button("Read the model documentation ↗", "https://github.com/adam1861/Projet-de-Recherche-Op-rationnelle/blob/main/docs/METHODOLOGY.md")
st.divider()
st.caption("SteelPlan · A reproducible operations research case study by Adam Lachkar · Built with Python, PuLP/CBC, Streamlit & Plotly")
