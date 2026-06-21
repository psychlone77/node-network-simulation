from typing import List, Optional

from classes.Message import Message
from classes.Position import Position
from classes.globals import (
    BASELINE_DRAIN,
    BROADCAST_RADIUS,
    ELECTION_WINDOW,
    HEARTBEAT_TIMEOUT,
    HEARTBEAT_DELAY,
    SUB_RADIUS_JOIN,
    TRANSMISSION_COST,
)


class Node:
    def __init__(self, id: int, position: Position, energy: int):
        self.id: int = id
        self.position: Position = position
        self.energy: int = energy
        self.initial_energy: int = energy
        self.is_leader: bool = False
        self.group_id: int | None = None

        self.leader_id: int | None = None
        self.leader_heartbeat_timer: int = -1
        self.heartbeat_delay_timer: int = 0

        self.election_timer: int = -1

    @property
    def is_alive(self) -> bool:
        return self.energy > 0

    def initialize_as_leader(self, group_id: int) -> Message:
        self.is_leader = True
        self.group_id = group_id
        self.leader_id = self.id
        self.leader_heartbeat_timer = -1
        self.heartbeat_delay_timer = 0

        self.energy = max(0, self.energy - TRANSMISSION_COST)

        return Message(
            type="GROUP_INVITE",
            sender_id=self.id,
            sender_energy=self.energy,
            sender_position=self.position,
            group_id=group_id,
        )

    def time_step(self) -> Optional[Message]:
        if not self.is_alive:
            return None

        self.energy -= BASELINE_DRAIN

        if not self.is_alive:
            return None

        if self.is_leader:
            if self.heartbeat_delay_timer > 0:
                self.heartbeat_delay_timer -= 1
                return None

            self.energy = max(0, self.energy - TRANSMISSION_COST)
            if not self.is_alive:
                return None

            self.heartbeat_delay_timer = max(0, HEARTBEAT_DELAY - 1)
            return Message(
                type="HEARTBEAT",
                sender_id=self.id,
                sender_energy=self.energy,
                sender_position=self.position,
                group_id=self.group_id,
            )

        if self.leader_id is not None:
            if self.leader_heartbeat_timer > 0:
                self.leader_heartbeat_timer -= 1

            if self.leader_heartbeat_timer <= 0:
                return self._process_election_tick()

        return None

    def process_inbox(self, inbox: List[Message]) -> None:
        if not self.is_alive:
            return

        audible_messages = [
            msg
            for msg in inbox
            if self.position.get_distance_to(msg.sender_position) <= BROADCAST_RADIUS
        ]

        if not audible_messages:
            return

        self._handle_group_invites(audible_messages)
        self._handle_heartbeats(audible_messages)
        self._handle_leader_elections(audible_messages)

    def _process_election_tick(self) -> Optional[Message]:
        if self.election_timer == -1:
            ratio = min(1.0, self.energy / max(1, self.initial_energy))
            self.election_timer = int((1.0 - ratio) * ELECTION_WINDOW)

        if self.election_timer <= 0:
            self.is_leader = True
            self.leader_id = self.id
            self.leader_heartbeat_timer = -1
            self.election_timer = -1
            self.energy = max(0, self.energy - TRANSMISSION_COST)

            if not self.is_alive:
                return None

            return Message(
                type="NEW_LEADER",
                sender_id=self.id,
                sender_energy=self.energy,
                sender_position=self.position,
                group_id=self.group_id,
            )

        self.election_timer -= 1
        return None

    def _handle_group_invites(self, audible_messages: List[Message]) -> None:
        if self.group_id is not None or self.is_leader:
            return

        valid_invites = [
            msg
            for msg in audible_messages
            if msg.type == "GROUP_INVITE"
            and self.position.get_distance_to(msg.sender_position) <= SUB_RADIUS_JOIN
        ]

        if valid_invites:
            best_invite = min(
                valid_invites,
                key=lambda msg: (
                    self.position.get_distance_to(msg.sender_position),
                    -msg.sender_energy,
                    msg.sender_id,
                ),
            )
            self.group_id = best_invite.group_id
            self.leader_id = best_invite.sender_id
            self.leader_heartbeat_timer = HEARTBEAT_TIMEOUT
            self.heartbeat_delay_timer = 0
            self.election_timer = -1

    def _handle_heartbeats(self, audible_messages: List[Message]) -> None:
        if self.group_id is None or self.is_leader:
            return

        heartbeats = [
            msg
            for msg in audible_messages
            if msg.type == "HEARTBEAT"
            and msg.group_id == self.group_id
            and msg.sender_id == self.leader_id
        ]

        if heartbeats:
            self.leader_heartbeat_timer = HEARTBEAT_TIMEOUT
            self.heartbeat_delay_timer = 0
            self.election_timer = -1

    def _handle_leader_elections(self, audible_messages: List[Message]) -> None:
        new_leaders = [
            msg
            for msg in audible_messages
            if msg.type == "NEW_LEADER" and msg.group_id == self.group_id
        ]

        if new_leaders:
            best_leader_msg = min(new_leaders, key=lambda msg: msg.sender_id)

            if self.is_leader and best_leader_msg.sender_id < self.id:
                self.is_leader = False
                self.leader_id = best_leader_msg.sender_id
                self.leader_heartbeat_timer = ELECTION_WINDOW
                self.heartbeat_delay_timer = 0
                self.election_timer = -1

            elif not self.is_leader:
                self.leader_id = best_leader_msg.sender_id
                self.leader_heartbeat_timer = ELECTION_WINDOW
                self.heartbeat_delay_timer = 0
                self.election_timer = -1

    def __repr__(self) -> str:
        status = "LEADER" if self.is_leader else "Follower"
        heartbeat = (
            self.leader_heartbeat_timer if self.leader_heartbeat_timer != -1 else "No"
        )
        return (
            f"Node_{self.id}(E={self.energy}, Grp={self.group_id}, Role={status}), "
            f"HB Timeout={heartbeat}, In Election={self.election_timer if self.election_timer != -1 else 'No'}"
        )
