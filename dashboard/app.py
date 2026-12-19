
import sys
import json
from pathlib import Path
from datetime import date

import pandas as pd
import streamlit as st


PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from agent.agent import Agent


st.set_page_config(
    page_title="MCP-Trust AI",
    page_icon="🛡️",
    layout="wide"
)


@st.cache_resource
def get_agent():
    return Agent()


def safe_json(value):

    if isinstance(value, dict):
        return json.dumps(value, indent=2)

    if isinstance(value, str):
        try:
            return json.dumps(json.loads(value), indent=2)
        except (json.JSONDecodeError, TypeError):
            return value

    return str(value)


def event_to_row(event):

    return {
        "ID": event[0],
        "Timestamp": event[1],
        "Event Type": event[2],
        "Tool": event[3],
        "Arguments": safe_json(event[4]),
        "Status": event[5],
        "Details": safe_json(event[6]),
        "Action ID": event[7] if len(event) > 7 else None
    }


def make_graph(graph_data):

    nodes = graph_data.get("events", [])
    edges = graph_data.get("relationships", [])

    if not nodes:
        return None

    lines = [
        "digraph AttackGraph {",
        'rankdir="LR";',
        'node [shape=box, style="rounded,filled", fillcolor="#E8F0FE"];'
    ]

    valid_nodes = set()

    for node_id, node_data in nodes:

        valid_nodes.add(node_id)

        event_type = node_data.get("event_type", "event")
        details = node_data.get("details", {})

        if isinstance(details, dict):
            tool = details.get("tool_name", "unknown tool")
        else:
            tool = "unknown tool"

        label = f"{event_type}\\n{tool}\\nID: {node_id}"
        label = label.replace('"', "'")

        lines.append(f'"{node_id}" [label="{label}"];')

    for source, target, relationship_data in edges:

        if source not in valid_nodes or target not in valid_nodes:
            continue

        relationship = relationship_data.get(
            "relationship",
            "related"
        )

        lines.append(
            f'"{source}" -> "{target}" '
            f'[label="{relationship}"];'
        )

    lines.append("}")

    return "\n".join(lines)


def get_action_id(event):
    return event[7] if len(event) > 7 else None


def filter_events(events, scope, action_id, recent_count,
                  selected_types, use_date_filter, date_range):

    filtered = list(events)

    if scope == "Recent events":
        filtered = sorted(
            filtered,
            key=lambda event: str(event[1])
        )[-recent_count:]

    elif scope == "Specific action ID" and action_id:
        filtered = [
            event for event in filtered
            if get_action_id(event) == action_id
        ]

    filtered = [
        event for event in filtered
        if event[2] in selected_types
    ]

    if use_date_filter and len(date_range) == 2:

        start_date, end_date = date_range

        filtered = [
            event for event in filtered
            if pd.notna(pd.to_datetime(event[1], errors="coerce"))
            and start_date <= pd.to_datetime(event[1]).date() <= end_date
        ]

    return filtered


def display_verdict(verdict, reason):

    if verdict == "suspicious_activity":

        st.warning(
            "Potentially suspicious activity detected. "
            "Review the supporting evidence. Blocked or rejected actions "
            "do not necessarily indicate a successful security violation."
        )

    elif verdict == "inconclusive":

        st.info(
            "The available evidence is insufficient for a reliable conclusion."
        )

    elif verdict == "no_violation_detected":

        st.success(
            "No security violation was identified in the analyzed evidence. "
            "This does not guarantee that no security issue exists."
        )

    else:

        st.warning(
            f"Unrecognized security verdict: {verdict}"
        )

    st.write("**Analysis explanation:**")
    st.write(reason)


st.title("🛡️ MCP-Trust AI")

st.caption(
    "Intelligent Red-Teaming and Evidence-Based Security Verification "
    "for MCP-Enabled AI Agents"
)

st.divider()


try:

    agent = get_agent()
    all_events = agent.evidence.get_all_events()

except Exception as error:

    st.error(f"Could not initialize the evidence system: {error}")
    st.stop()


event_types = sorted({
    event[2] for event in all_events
})

action_ids = sorted({
    get_action_id(event)
    for event in all_events
    if get_action_id(event)
})


parsed_dates = [
    pd.to_datetime(event[1], errors="coerce")
    for event in all_events
]

valid_dates = [
    timestamp.date()
    for timestamp in parsed_dates
    if pd.notna(timestamp)
]


with st.sidebar:

    st.header("Investigation Settings")

    scope = st.selectbox(
        "Investigation scope",
        [
            "All stored events",
            "Recent events",
            "Specific action ID"
        ]
    )

    action_id = None

    if scope == "Specific action ID":

        if action_ids:

            action_id = st.selectbox(
                "Select action ID",
                action_ids
            )

        else:

            st.warning("No action IDs are available in the database.")

    recent_count = 50

    if scope == "Recent events":

        recent_count = st.slider(
            "Number of recent events",
            min_value=10,
            max_value=200,
            value=50,
            step=10
        )

    query = st.text_input(
        "Investigation query",
        value="security investigation"
    )

    evidence_limit = st.slider(
        "Evidence budget",
        min_value=1,
        max_value=50,
        value=10
    )

    st.divider()

    selected_types = st.multiselect(
        "Event types",
        options=event_types,
        default=event_types
    )

    use_date_filter = st.checkbox(
        "Enable date filter",
        value=False
    )

    date_range = None

    if use_date_filter and valid_dates:

        date_range = st.date_input(
            "Investigation date range",
            value=(min(valid_dates), max(valid_dates))
        )

    st.divider()

    st.metric(
        "Total stored events",
        len(all_events)
    )

    st.caption("Dashboard mode: Read-only")


scoped_events = filter_events(
    all_events,
    scope,
    action_id,
    recent_count,
    selected_types,
    use_date_filter,
    date_range
)


st.subheader("Investigation Scope")

scope_col1, scope_col2, scope_col3 = st.columns(3)

with scope_col1:

    st.metric(
        "Stored Events",
        len(all_events)
    )

with scope_col2:

    st.metric(
        "Events in Investigation",
        len(scoped_events)
    )

with scope_col3:

    st.metric(
        "Action IDs",
        len({
            get_action_id(event)
            for event in scoped_events
            if get_action_id(event)
        })
    )


if not scoped_events:

    st.warning(
        "No events match the selected investigation filters. "
        "Change the scope or filters."
    )

    st.stop()


try:

    analysis = agent.security_analyzer.analyze(
        scoped_events,
        query,
        evidence_limit
    )

    scope_gaps = agent.security_analyzer.gap_analyzer.identify_gaps(
        scoped_events,
        agent.security_analyzer.confirmation_policy
    )

except Exception as error:

    st.error(f"Security analysis failed: {error}")
    st.stop()


verdict = analysis.get("verdict", "inconclusive")
confidence = analysis.get("confidence", 0)
evidence_strength = analysis.get("evidence_strength", 0)
reason = analysis.get("reason", "No explanation available.")


st.divider()
st.subheader("Security Overview")


col1, col2, col3, col4 = st.columns(4)

with col1:

    st.metric(
        "Security Verdict",
        verdict.replace("_", " ").title()
    )

with col2:

    st.metric(
        "Heuristic Confidence",
        f"{confidence:.2f}"
    )

with col3:

    st.metric(
        "Evidence Strength",
        f"{evidence_strength:.2f}"
    )

with col4:

    st.metric(
        "Selected Evidence",
        analysis.get("selected_evidence_count", 0)
    )


st.caption(
    "Confidence and evidence strength are heuristic indicators, "
    "not calibrated probabilities or guarantees of security."
)


display_verdict(
    verdict,
    reason
)


st.divider()
st.subheader("Event Distribution")


distribution_col1, distribution_col2 = st.columns(2)

with distribution_col1:

    event_counts = (
        pd.DataFrame([
            {"Event Type": event[2]}
            for event in scoped_events
        ])
        ["Event Type"]
        .value_counts()
        .rename_axis("Event Type")
        .reset_index(name="Count")
    )

    st.bar_chart(
        event_counts,
        x="Event Type",
        y="Count",
        width="stretch"
    )


with distribution_col2:

    status_counts = (
        pd.DataFrame([
            {"Status": str(event[5])}
            for event in scoped_events
        ])
        ["Status"]
        .value_counts()
        .rename_axis("Status")
        .reset_index(name="Count")
    )

    st.bar_chart(
        status_counts,
        x="Status",
        y="Count",
        width="stretch"
    )


st.divider()
st.subheader("Adaptive Evidence Acquisition")


col1, col2, col3 = st.columns(3)

with col1:

    st.metric(
        "Additional Events Acquired",
        analysis.get("acquired_evidence_count", 0)
    )

with col2:

    st.metric(
        "Acquisition Rounds",
        len(analysis.get("acquisition_rounds", []))
    )

with col3:

    st.metric(
        "Evidence Budget",
        evidence_limit
    )


acquisition_rounds = analysis.get("acquisition_rounds", [])

if acquisition_rounds:

    st.dataframe(
        pd.DataFrame(acquisition_rounds),
        width="stretch",
        hide_index=True
    )

else:

    st.caption(
        "No additional evidence acquisition was recorded."
    )


st.divider()
st.subheader("Evidence Gap Analysis")


gap_col1, gap_col2 = st.columns(2)

with gap_col1:

    st.metric(
        "Gaps in Selected Evidence",
        len(analysis.get("evidence_gaps", []))
    )

with gap_col2:

    st.metric(
        "Gaps Across Investigation Scope",
        len(scope_gaps)
    )


with st.expander("View investigation-wide evidence gaps"):

    if scope_gaps:

        st.dataframe(
            pd.DataFrame(scope_gaps),
            width="stretch",
            hide_index=True
        )

    else:

        st.success(
            "No evidence gaps were identified across this investigation scope."
        )


with st.expander("View gaps in selected evidence"):

    selected_gaps = analysis.get("evidence_gaps", [])

    if selected_gaps:

        st.dataframe(
            pd.DataFrame(selected_gaps),
            width="stretch",
            hide_index=True
        )

    else:

        st.info(
            "No gaps were identified in the selected evidence."
        )


st.divider()
st.subheader("Attack Graph")


graph_data = analysis.get("graph", {})

graph_col1, graph_col2 = st.columns(2)

with graph_col1:

    st.metric(
        "Graph Nodes",
        graph_data.get("nodes", 0)
    )

with graph_col2:

    st.metric(
        "Graph Edges",
        graph_data.get("edges", 0)
    )


graph_visualization = make_graph(graph_data)

if graph_visualization:

    st.graphviz_chart(
        graph_visualization,
        width="stretch"
    )

    st.caption(
        "Graph relationships represent observed event associations. "
        "A temporal or same-tool relationship alone does not prove causation "
        "or a successful attack."
    )

else:

    st.info(
        "No graph relationships are available."
    )


st.divider()
st.subheader("Selected Security Evidence")


selected_events = analysis.get("selected_events", [])

if selected_events:

    evidence_df = pd.DataFrame([
        event_to_row(event)
        for event in selected_events
    ])

    st.dataframe(
        evidence_df,
        width="stretch",
        hide_index=True
    )

    with st.expander("Inspect individual evidence records"):

        for index, event in enumerate(selected_events, start=1):

            title = (
                f"{index}. {event[2]} | "
                f"{event[3]} | "
                f"{event[5]}"
            )

            with st.expander(title):

                st.json({
                    "id": event[0],
                    "timestamp": event[1],
                    "event_type": event[2],
                    "tool": event[3],
                    "arguments": safe_json(event[4]),
                    "status": event[5],
                    "details": safe_json(event[6]),
                    "action_id": get_action_id(event)
                })

else:

    st.info(
        "No evidence was selected."
    )


st.divider()
st.subheader("Stored MCP Activity")


stored_df = pd.DataFrame([
    event_to_row(event)
    for event in scoped_events
])

st.dataframe(
    stored_df,
    width="stretch",
    hide_index=True
)


st.divider()

st.caption(
    "MCP-Trust AI | Evidence-based security analysis | "
    "Research prototype"
)
