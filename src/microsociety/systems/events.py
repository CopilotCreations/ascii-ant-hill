"""
Event logging system for MicroSociety.

This module provides structured event logging for simulation events,
enabling replay, analysis, and display of simulation history.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from typing import Any, Optional
from collections import deque


class EventType(Enum):
    """Types of events that can occur in the simulation."""
    SIMULATION_START = auto()
    SIMULATION_END = auto()
    TICK_START = auto()
    TICK_END = auto()
    AGENT_SPAWN = auto()
    AGENT_DEATH = auto()
    AGENT_MOVE = auto()
    AGENT_GATHER = auto()
    AGENT_ATTACK = auto()
    COMBAT_RESULT = auto()
    MESSAGE_SENT = auto()
    ALLIANCE_FORMED = auto()
    ALLIANCE_DISSOLVED = auto()
    TRADE_COMPLETED = auto()
    STARVATION = auto()


@dataclass
class SimulationEvent:
    """
    Represents a single event in the simulation.
    
    Attributes:
        event_type: The category of event.
        tick: The simulation tick when this event occurred.
        timestamp: Real-world timestamp of the event.
        agent_id: ID of the primary agent involved (if any).
        target_id: ID of a secondary agent involved (if any).
        data: Additional event-specific data.
        description: Human-readable description.
    """
    event_type: EventType
    tick: int
    timestamp: datetime = field(default_factory=datetime.now)
    agent_id: Optional[int] = None
    target_id: Optional[int] = None
    data: dict[str, Any] = field(default_factory=dict)
    description: str = ""

    def __str__(self) -> str:
        """Return a formatted string representation."""
        return f"[Tick {self.tick}] {self.description}"

    def to_dict(self) -> dict[str, Any]:
        """Convert to a dictionary for serialization."""
        return {
            'event_type': self.event_type.name,
            'tick': self.tick,
            'timestamp': self.timestamp.isoformat(),
            'agent_id': self.agent_id,
            'target_id': self.target_id,
            'data': self.data,
            'description': self.description
        }


class EventLogger:
    """
    Logs and manages simulation events.
    
    The event logger maintains a history of all simulation events and
    provides methods for querying and filtering events. It also maintains
    a buffer of recent events for display purposes.
    """

    def __init__(self, max_history: int = 1000, max_recent: int = 10):
        """
        Initialize the event logger.
        
        Args:
            max_history: Maximum number of events to retain in full history.
            max_recent: Number of recent events to keep for display.
        """
        self._history: deque[SimulationEvent] = deque(maxlen=max_history)
        self._recent: deque[SimulationEvent] = deque(maxlen=max_recent)
        self._tick_events: list[SimulationEvent] = []

    def log(self, event: SimulationEvent) -> None:
        """
        Log an event.
        
        Args:
            event: The event to log.
        """
        self._history.append(event)
        self._recent.append(event)
        self._tick_events.append(event)

    def start_tick(self, tick: int) -> None:
        """
        Mark the start of a new tick.
        
        Args:
            tick: The tick number starting.
        """
        self._tick_events.clear()
        self.log(SimulationEvent(
            event_type=EventType.TICK_START,
            tick=tick,
            description=f"Tick {tick} begins"
        ))

    def end_tick(self, tick: int) -> list[SimulationEvent]:
        """
        Mark the end of a tick and return events from this tick.
        
        Args:
            tick: The tick number ending.
        
        Returns:
            List of events that occurred during this tick.
        """
        self.log(SimulationEvent(
            event_type=EventType.TICK_END,
            tick=tick,
            description=f"Tick {tick} ends"
        ))
        return list(self._tick_events)

    def log_agent_spawn(
        self,
        tick: int,
        agent_id: int,
        role: str,
        position: tuple[int, int]
    ) -> None:
        """Log an agent spawn event.

        Args:
            tick: The simulation tick when the agent spawned.
            agent_id: The unique identifier of the spawned agent.
            role: The role assigned to the agent (e.g., 'worker', 'soldier').
            position: The (x, y) coordinates where the agent spawned.
        """
        self.log(SimulationEvent(
            event_type=EventType.AGENT_SPAWN,
            tick=tick,
            agent_id=agent_id,
            data={'role': role, 'position': position},
            description=f"Agent {agent_id} ({role}) spawned at {position}"
        ))

    def log_agent_death(
        self,
        tick: int,
        agent_id: int,
        cause: str
    ) -> None:
        """Log an agent death event.

        Args:
            tick: The simulation tick when the agent died.
            agent_id: The unique identifier of the deceased agent.
            cause: The cause of death (e.g., 'starvation', 'combat').
        """
        self.log(SimulationEvent(
            event_type=EventType.AGENT_DEATH,
            tick=tick,
            agent_id=agent_id,
            data={'cause': cause},
            description=f"Agent {agent_id} died: {cause}"
        ))

    def log_agent_move(
        self,
        tick: int,
        agent_id: int,
        from_pos: tuple[int, int],
        to_pos: tuple[int, int]
    ) -> None:
        """Log an agent movement event.

        Args:
            tick: The simulation tick when the movement occurred.
            agent_id: The unique identifier of the moving agent.
            from_pos: The (x, y) coordinates the agent moved from.
            to_pos: The (x, y) coordinates the agent moved to.
        """
        self.log(SimulationEvent(
            event_type=EventType.AGENT_MOVE,
            tick=tick,
            agent_id=agent_id,
            data={'from': from_pos, 'to': to_pos},
            description=f"Agent {agent_id} moved from {from_pos} to {to_pos}"
        ))

    def log_agent_gather(
        self,
        tick: int,
        agent_id: int,
        amount: int
    ) -> None:
        """Log a resource gathering event.

        Args:
            tick: The simulation tick when the gathering occurred.
            agent_id: The unique identifier of the gathering agent.
            amount: The quantity of resources gathered.
        """
        self.log(SimulationEvent(
            event_type=EventType.AGENT_GATHER,
            tick=tick,
            agent_id=agent_id,
            data={'amount': amount},
            description=f"Agent {agent_id} gathered {amount} resources"
        ))

    def log_attack(
        self,
        tick: int,
        attacker_id: int,
        defender_id: int
    ) -> None:
        """Log an attack initiation event.

        Args:
            tick: The simulation tick when the attack occurred.
            attacker_id: The unique identifier of the attacking agent.
            defender_id: The unique identifier of the defending agent.
        """
        self.log(SimulationEvent(
            event_type=EventType.AGENT_ATTACK,
            tick=tick,
            agent_id=attacker_id,
            target_id=defender_id,
            description=f"Agent {attacker_id} attacked Agent {defender_id}"
        ))

    def log_combat_result(
        self,
        tick: int,
        attacker_id: int,
        defender_id: int,
        outcome: str,
        damage: dict[str, int]
    ) -> None:
        """Log a combat result event.

        Args:
            tick: The simulation tick when the combat resolved.
            attacker_id: The unique identifier of the attacking agent.
            defender_id: The unique identifier of the defending agent.
            outcome: The result of the combat (e.g., 'attacker_wins').
            damage: A dictionary mapping agent roles to damage dealt.
        """
        self.log(SimulationEvent(
            event_type=EventType.COMBAT_RESULT,
            tick=tick,
            agent_id=attacker_id,
            target_id=defender_id,
            data={'outcome': outcome, 'damage': damage},
            description=f"Combat: {outcome}"
        ))

    def log_message(
        self,
        tick: int,
        sender_id: int,
        receiver_id: int,
        message_type: str
    ) -> None:
        """Log a message sent event.

        Args:
            tick: The simulation tick when the message was sent.
            sender_id: The unique identifier of the sending agent.
            receiver_id: The unique identifier of the receiving agent.
            message_type: The type of message sent (e.g., 'greeting', 'threat').
        """
        self.log(SimulationEvent(
            event_type=EventType.MESSAGE_SENT,
            tick=tick,
            agent_id=sender_id,
            target_id=receiver_id,
            data={'message_type': message_type},
            description=f"Agent {sender_id} sent {message_type} to Agent {receiver_id}"
        ))

    def log_alliance_formed(
        self,
        tick: int,
        agent1_id: int,
        agent2_id: int,
        alliance_name: str
    ) -> None:
        """Log an alliance formation event.

        Args:
            tick: The simulation tick when the alliance was formed.
            agent1_id: The unique identifier of the first allied agent.
            agent2_id: The unique identifier of the second allied agent.
            alliance_name: The name of the newly formed alliance.
        """
        self.log(SimulationEvent(
            event_type=EventType.ALLIANCE_FORMED,
            tick=tick,
            agent_id=agent1_id,
            target_id=agent2_id,
            data={'alliance_name': alliance_name},
            description=f"Alliance formed: {alliance_name} "
                       f"(Agents {agent1_id} & {agent2_id})"
        ))

    def log_alliance_dissolved(
        self,
        tick: int,
        agent1_id: int,
        agent2_id: int,
        reason: str
    ) -> None:
        """Log an alliance dissolution event.

        Args:
            tick: The simulation tick when the alliance was dissolved.
            agent1_id: The unique identifier of the first agent.
            agent2_id: The unique identifier of the second agent.
            reason: The reason for the alliance dissolution.
        """
        self.log(SimulationEvent(
            event_type=EventType.ALLIANCE_DISSOLVED,
            tick=tick,
            agent_id=agent1_id,
            target_id=agent2_id,
            data={'reason': reason},
            description=f"Alliance between {agent1_id} & {agent2_id} "
                       f"dissolved: {reason}"
        ))

    def log_starvation(
        self,
        tick: int,
        agent_id: int,
        damage: int
    ) -> None:
        """Log a starvation damage event.

        Args:
            tick: The simulation tick when the starvation occurred.
            agent_id: The unique identifier of the starving agent.
            damage: The amount of damage taken from starvation.
        """
        self.log(SimulationEvent(
            event_type=EventType.STARVATION,
            tick=tick,
            agent_id=agent_id,
            data={'damage': damage},
            description=f"Agent {agent_id} took {damage} starvation damage"
        ))

    def get_recent_events(self) -> list[SimulationEvent]:
        """Get the most recent events for display.

        Returns:
            A list of the most recent simulation events, limited by max_recent.
        """
        return list(self._recent)

    def get_history(self) -> list[SimulationEvent]:
        """Get the full event history.

        Returns:
            A list of all logged simulation events, limited by max_history.
        """
        return list(self._history)

    def get_events_for_tick(self, tick: int) -> list[SimulationEvent]:
        """Get all events for a specific tick.

        Args:
            tick: The simulation tick to filter events by.

        Returns:
            A list of all events that occurred during the specified tick.
        """
        return [e for e in self._history if e.tick == tick]

    def get_events_by_type(self, event_type: EventType) -> list[SimulationEvent]:
        """Get all events of a specific type.

        Args:
            event_type: The type of events to filter by.

        Returns:
            A list of all events matching the specified type.
        """
        return [e for e in self._history if e.event_type == event_type]

    def get_events_for_agent(self, agent_id: int) -> list[SimulationEvent]:
        """Get all events involving a specific agent.

        Args:
            agent_id: The unique identifier of the agent to filter by.

        Returns:
            A list of all events where the agent is either the primary
            or target agent.
        """
        return [
            e for e in self._history
            if e.agent_id == agent_id or e.target_id == agent_id
        ]

    def clear(self) -> None:
        """Clear all logged events.

        Removes all events from history, recent events, and current tick events.
        """
        self._history.clear()
        self._recent.clear()
        self._tick_events.clear()
