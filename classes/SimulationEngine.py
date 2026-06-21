from typing import Dict, List, Set


from classes.Node import Node
from classes.Message import Message
from classes.globals import SUB_RADIUS_JOIN


class SimulationEngine:
    def __init__(self, nodes: List[Node]):
        self.nodes: Dict[int, Node] = {node.id: node for node in nodes}
        self.current_step: int = 0
        self.total_groups: int = 0

    def init_network(self) -> None:
        unassigned_ids: Set[int] = set(self.nodes.keys())
        initial_broadcasts: List[Message] = []

        while unassigned_ids:
            best_leader_id = None
            best_score = -1.0
            covered_in_this_pass: List[int] = []

            for node_id in unassigned_ids:
                node = self.nodes[node_id]

                neighbors = [
                    i
                    for i in unassigned_ids
                    if i != node_id
                    and node.position.get_distance_to(self.nodes[i].position)
                    <= SUB_RADIUS_JOIN
                ]

                score = (len(neighbors) + 1) * node.energy

                if score > best_score:
                    best_score = score
                    best_leader_id = node_id
                    covered_in_this_pass = neighbors

            if best_leader_id is None:
                break

            self.total_groups += 1
            group_id = self.total_groups
            leader = self.nodes[best_leader_id]

            invite_msg = leader.initialize_as_leader(group_id)
            initial_broadcasts.append(invite_msg)

            unassigned_ids.remove(best_leader_id)
            for i in covered_in_this_pass:
                unassigned_ids.remove(i)

        self._deliver_messages(initial_broadcasts)

    def run_step(self) -> bool:
        self.current_step += 1

        alive_nodes = [node for node in self.nodes.values() if node.is_alive]

        if not alive_nodes:
            return False

        step_messages: List[Message] = []

        for node in alive_nodes:
            msg = node.time_step()
            if msg:
                step_messages.append(msg)

        if step_messages:
            self._deliver_messages(step_messages)

        return True

    def _deliver_messages(self, messages: List[Message]) -> None:
        alive_nodes = [node for node in self.nodes.values() if node.is_alive]
        for node in alive_nodes:
            node.process_inbox(messages)

    # Helper method to get report
    def get_report(self) -> str:
        alive_count = sum(1 for node in self.nodes.values() if node.is_alive)
        report = [
            f"--- STEP {self.current_step} | ALIVE: {alive_count}/{len(self.nodes)} ---"
        ]

        for node in sorted(self.nodes.values(), key=lambda n: n.id):
            if not node.is_alive:
                report.append(f"Node {node.id:02d} | DEAD")
            role = "LEADER" if node.is_leader else "Follower"
            target = f"LdrID:{node.leader_id}" if not node.is_leader else "Self"
            heartbeat_state = (
                0
                if node.is_leader
                else (
                    node.leader_heartbeat_timer
                    if node.leader_heartbeat_timer != -1
                    else "No Leader"
                )
            )
            election_state = node.election_timer if node.election_timer != -1 else "No"
            report.append(
                f"Node {node.id:02d} | Pos: ({node.position.x:05.1f}, {node.position.y:05.1f}) | "
                f"Energy: {node.energy:04d} | Grp: {node.group_id} | "
                f"HB Timeout: {heartbeat_state} | In Election: {election_state} | "
                f"{role} ({target})"
            )

        return "\n".join(report)
