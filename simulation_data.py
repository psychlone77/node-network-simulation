import json
import re
from pathlib import Path
from typing import Any, Dict, List

from classes.Node import Node
from classes.Position import Position
from classes.SimulationEngine import SimulationEngine


def parse_input_file(filepath: str) -> List[Node]:
    """Parses the (x, y, energy) triplets separated by commas."""
    nodes: List[Node] = []

    with open(filepath, "r", encoding="utf-8") as input_file:
        raw_data = input_file.read()

    triplets = re.findall(r"\(([^()]+)\)", raw_data)

    for node_id, triplet in enumerate(triplets):
        values = [value.strip() for value in triplet.split(",")]
        if len(values) != 3:
            continue

        x = float(values[0])
        y = float(values[1])
        energy = int(values[2])

        position = Position(x, y)
        nodes.append(Node(node_id, position, energy))

    return nodes


def serialize_node(node: Node) -> Dict[str, Any]:
    return {
        "id": node.id,
        "x": node.position.x,
        "y": node.position.y,
        "energy": node.energy,
        "group_id": node.group_id,
        "is_leader": node.is_leader,
        "leader_id": node.leader_id,
        "alive": node.is_alive,
        "heartbeat_timeout": (
            0
            if node.is_leader
            else (
                node.leader_heartbeat_timer
                if node.leader_heartbeat_timer != -1
                else None
            )
        ),
        "election_timer": node.election_timer if node.election_timer != -1 else None,
    }


def snapshot_nodes(engine: SimulationEngine) -> List[Dict[str, Any]]:
    return [
        serialize_node(node)
        for node in sorted(engine.nodes.values(), key=lambda n: n.id)
    ]


def build_initial_events(nodes: List[Dict[str, Any]]) -> List[str]:
    leaders = [node for node in nodes if node["is_leader"]]
    groups = sorted(
        {node["group_id"] for node in nodes if node["group_id"] is not None}
    )

    events = [
        f"Initial topology established with {len(groups)} groups and {len(leaders)} leaders."
    ]

    if leaders:
        leader_ids = ", ".join(f"Node {node['id']:02d}" for node in leaders)
        events.append(f"Leaders: {leader_ids}.")

    return events


def build_step_events(
    before: List[Dict[str, Any]], after: List[Dict[str, Any]]
) -> List[str]:
    events: List[str] = []

    before_by_id = {node["id"]: node for node in before}

    for node in after:
        previous = before_by_id[node["id"]]

        if previous["alive"] and not node["alive"]:
            events.append(f"Node {node['id']:02d} died.")

        if not previous["is_leader"] and node["is_leader"]:
            events.append(
                f"Node {node['id']:02d} became leader of group {node['group_id']}."
            )

        if (
            previous["is_leader"]
            and not node["is_leader"]
            and node["leader_id"] is not None
        ):
            events.append(
                f"Node {node['id']:02d} stepped down; Node {node['leader_id']:02d} is now the leader."
            )

        if (
            previous["election_timer"] is None
            and node["election_timer"] is not None
            and not node["is_leader"]
            and node["leader_id"] is not None
        ):
            events.append(
                f"Node {node['id']:02d} started an election after missing a heartbeat from Node {node['leader_id']:02d}."
            )

    return events


def run_simulation(input_path: str) -> Dict[str, Any]:
    initial_nodes = parse_input_file(input_path)
    engine = SimulationEngine(initial_nodes)

    steps: List[Dict[str, Any]] = []

    initial_before = snapshot_nodes(engine)
    engine.init_network()
    initial_after = snapshot_nodes(engine)

    steps.append(
        {
            "step": 0,
            "events": build_initial_events(initial_after),
            "nodes": initial_after,
        }
    )

    while True:
        step_before = snapshot_nodes(engine)
        should_continue = engine.run_step()
        step_after = snapshot_nodes(engine)

        if not should_continue:
            break

        steps.append(
            {
                "step": engine.current_step,
                "events": build_step_events(step_before, step_after),
                "nodes": step_after,
            }
        )

    return {
        "metadata": {
            "input_path": input_path,
            "steps_recorded": len(steps),
            "total_lifetime": engine.current_step,
            "total_groups": engine.total_groups,
        },
        "steps": steps,
    }


def write_simulation_data(output_path: str, simulation_data: Dict[str, Any]) -> None:
    Path(output_path).write_text(
        json.dumps(simulation_data, indent=2), encoding="utf-8"
    )


def _format_node_row(node: Dict[str, Any]) -> str:
    if not node["alive"]:
        return f"Node {node['id']:02d} | DEAD"

    role = "LEADER" if node["is_leader"] else "Follower"
    leader_id = (
        "Self"
        if node["is_leader"]
        else (f"{node['leader_id']:02d}" if node["leader_id"] is not None else "None")
    )
    heartbeat = node["heartbeat_timeout"]
    election = node["election_timer"] if node["election_timer"] is not None else "No"

    return (
        f"Node {node['id']:02d} | Pos: ({node['x']:05.1f}, {node['y']:05.1f}) | "
        f"Energy: {node['energy']:04d} | Grp: {node['group_id']} | "
        f"HB: {heartbeat} | Election: {election} | {role} ({leader_id})"
    )


def build_text_report(simulation_data: Dict[str, Any]) -> str:
    metadata = simulation_data.get("metadata", {})
    steps = simulation_data.get("steps", [])

    lines: List[str] = []
    lines.append("NODE NETWORK SIMULATION REPORT")
    lines.append("=" * 32)
    lines.append(f"Input file: {metadata.get('input_path', 'unknown')}")
    lines.append(f"Total lifetime: {metadata.get('total_lifetime', 0)} ticks")
    lines.append(f"Groups formed: {metadata.get('total_groups', 0)}")
    lines.append(f"Steps recorded: {metadata.get('steps_recorded', len(steps))}")
    lines.append("")

    for step in steps:
        lines.append(f"STEP {step['step']}")
        lines.append("-" * 32)

        if step.get("events"):
            lines.append("Events:")
            for event in step["events"]:
                lines.append(f"  - {event}")
        else:
            lines.append("Events: none")

        lines.append("Nodes:")
        for node in step.get("nodes", []):
            lines.append(f"  {_format_node_row(node)}")

        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def write_text_report(output_path: str, simulation_data: Dict[str, Any]) -> None:
    Path(output_path).write_text(build_text_report(simulation_data), encoding="utf-8")
