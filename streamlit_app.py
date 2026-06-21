import json
from pathlib import Path

import matplotlib.pyplot as plt
import streamlit as st
from streamlit_autorefresh import st_autorefresh

DEFAULT_DATA_PATH = Path("simulation_data.json")


@st.cache_data
def load_simulation_data(file_path: str) -> dict:
    return json.loads(Path(file_path).read_text(encoding="utf-8"))


def load_uploaded_data(uploaded_file) -> dict:
    return json.loads(uploaded_file.read().decode("utf-8"))


def build_group_colors(steps: list[dict]) -> dict[int, str]:
    group_ids = sorted(
        {
            node["group_id"]
            for step in steps
            for node in step["nodes"]
            if node["group_id"] is not None
        }
    )

    palette = plt.get_cmap("tab20")
    return {
        group_id: palette(index % palette.N) for index, group_id in enumerate(group_ids)
    }


def render_network(step: dict, group_colors: dict[int, str]) -> None:
    nodes = step["nodes"]
    node_by_id = {node["id"]: node for node in nodes}

    fig, ax = plt.subplots(figsize=(10, 7))
    ax.set_title(f"Network Snapshot - Step {step['step']}")
    ax.set_xlabel("X")
    ax.set_ylabel("Y")
    ax.grid(True, alpha=0.2)

    for node in nodes:
        if not node["alive"]:
            ax.scatter(node["x"], node["y"], color="#888888", s=70, marker="x")
            ax.annotate(
                f"{node['id']}\n{node['energy']}",
                (node["x"], node["y"]),
                textcoords="offset points",
                xytext=(5, 5),
                fontsize=8,
                color="#555555",
            )
            continue

        group_id = node["group_id"]
        color = group_colors.get(group_id, "#999999")

        if not node["is_leader"] and node["leader_id"] in node_by_id:
            leader = node_by_id[node["leader_id"]]
            ax.plot(
                [node["x"], leader["x"]],
                [node["y"], leader["y"]],
                color=color,
                alpha=0.35,
                linewidth=1.2,
                linestyle="--",
            )

        marker = "*" if node["is_leader"] else "o"
        size = 260 if node["is_leader"] else 170
        edgecolor = "black" if node["is_leader"] else color
        linewidth = 2.0 if node["is_leader"] else 1.2

        ax.scatter(
            node["x"],
            node["y"],
            s=size,
            c=[color],
            marker=marker,
            edgecolors=edgecolor,
            linewidths=linewidth,
            zorder=3,
        )
        ax.annotate(
            f"{node['id']}\n{node['energy']}",
            (node["x"], node["y"]),
            textcoords="offset points",
            xytext=(5, 5),
            fontsize=8,
            color="#222222",
        )

    ax.set_aspect("equal", adjustable="datalim")
    st.pyplot(fig, clear_figure=True)


st.set_page_config(page_title="Node Network Simulation", layout="wide")
st.title("Node Network Simulation Viewer")

if "playing" not in st.session_state:
    st.session_state.playing = False

if "step_index" not in st.session_state:
    st.session_state.step_index = 0

if "playback_interval" not in st.session_state:
    st.session_state.playback_interval = 800

if DEFAULT_DATA_PATH.exists():
    data = load_simulation_data(str(DEFAULT_DATA_PATH))
else:
    st.info("Run `python main.py` first to generate simulation_data.json.")
    st.stop()

steps = data["steps"]
group_colors = build_group_colors(steps)

st.sidebar.header("Playback")
play_col, pause_col, reset_col = st.sidebar.columns(3)

if play_col.button("Play", use_container_width=True):
    st.session_state.playing = True

if pause_col.button("Pause", use_container_width=True):
    st.session_state.playing = False

if reset_col.button("Reset", use_container_width=True):
    st.session_state.playing = False
    st.session_state.step_index = 0

st.session_state.playback_interval = st.sidebar.slider(
    "Playback speed (ms)",
    min_value=250,
    max_value=3000,
    value=st.session_state.playback_interval,
    step=250,
)

if st.session_state.playing:
    st_autorefresh(interval=st.session_state.playback_interval, key="sim_autoplay")
    if st.session_state.step_index < len(steps) - 1:
        st.session_state.step_index += 1
    else:
        st.session_state.playing = False

metadata = data.get("metadata", {})
st.subheader("Run Summary")
summary_cols = st.columns(4)
summary_cols[0].metric("Total Lifetime", metadata.get("total_lifetime", 0))
summary_cols[1].metric("Groups", metadata.get("total_groups", 0))
summary_cols[2].metric("Recorded Steps", metadata.get("steps_recorded", len(steps)))
summary_cols[3].metric("Status", "Playing" if st.session_state.playing else "Paused")

selected_index = st.slider(
    "Step",
    min_value=0,
    max_value=len(steps) - 1,
    key="step_index",
)
selected_step = steps[selected_index]

left, right = st.columns([2, 1])

with left:
    st.subheader(f"Network at Step {selected_step['step']}")
    render_network(selected_step, group_colors)

with right:
    st.subheader("Event Log")
    log_messages = []
    for step in steps[: selected_index + 1]:
        log_messages.extend(f"Step {step['step']}: {event}" for event in step["events"])

    if log_messages:
        for message in log_messages:
            st.write(message)
    else:
        st.write("No notable events recorded yet.")

    st.subheader("Current Step Notes")
    if selected_step["events"]:
        for event in selected_step["events"]:
            st.write(event)
    else:
        st.write("No notable events at this step.")
