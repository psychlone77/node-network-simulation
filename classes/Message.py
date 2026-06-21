from dataclasses import dataclass

from classes.Position import Position


@dataclass(frozen=True)
class Message:
    type: str
    sender_id: int
    sender_energy: int
    sender_position: Position
    group_id: int
