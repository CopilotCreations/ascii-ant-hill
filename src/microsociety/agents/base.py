"""
Base Agent class for MicroSociety.

This module defines the core Agent class that all agents in the simulation
inherit from. Agents are autonomous entities with local state, trust maps,
alliances, and message-based communication.
"""

from __future__ import annotations

import random
from collections import deque
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Optional

from ..constants import (
    ActionType,
    AgentRole,
    ALLIANCE_DISSOLVE_THRESHOLD,
    ALLIANCE_TRUST_THRESHOLD,
    ENERGY_COST_ATTACK,
    ENERGY_COST_COMMUNICATE,
    ENERGY_COST_GATHER,
    ENERGY_COST_IDLE,
    ENERGY_COST_MOVE,
    GATHER_RATE_DEFAULT,
    GATHER_RATE_FARMER,
    GRIEVANCE_DECAY_RATE,
    INITIAL_ENERGY,
    INITIAL_RESOURCES,
    INITIAL_TRUST,
    MAX_ENERGY,
    MAX_GRIEVANCE,
    MAX_INBOX_SIZE,
    MAX_RESOURCES,
    MAX_TRUST,
    MIN_TRUST,
    TRUST_DECAY_RATE,
    TRUST_GAIN_ALLIANCE_ACCEPT,
    TRUST_GAIN_HELP,
    TRUST_GAIN_TRADE,
    TRUST_LOSS_ATTACK,
    TRUST_LOSS_BETRAYAL,
    TRUST_LOSS_THREAT,
)
from ..messages import Message

if TYPE_CHECKING:
    from ..world import World


@dataclass
class Agent:
    """
    Base class for all agents in the MicroSociety simulation.
    
    Agents are autonomous entities that exist on a 2D grid. They have
    local state including energy, resources, trust relationships, and
    alliances. Agents communicate via message passing and make decisions
    based solely on local information.
    
    Attributes:
        id: Unique identifier for this agent.
        role: The agent's role (Farmer, Trader, Warrior, Leader).
        x: Horizontal position on the grid.
        y: Vertical position on the grid.
        energy: Current energy level (depletes with actions).
        resources: Current resource count (used for trading/survival).
        trust_map: Dictionary mapping agent IDs to trust scores.
        alliances: Set of agent IDs this agent is allied with.
        grievances: Dictionary mapping agent IDs to grievance scores.
        inbox: Queue of unprocessed messages.
        is_alive: Whether this agent is still active in the simulation.
    """
    id: int
    role: AgentRole
    x: int = 0
    y: int = 0
    energy: int = field(default=INITIAL_ENERGY)
    resources: int = field(default=INITIAL_RESOURCES)
    trust_map: dict[int, float] = field(default_factory=dict)
    alliances: set[int] = field(default_factory=set)
    grievances: dict[int, float] = field(default_factory=dict)
    inbox: deque[Message] = field(default_factory=lambda: deque(maxlen=MAX_INBOX_SIZE))
    is_alive: bool = True
    _rng: random.Random = field(default_factory=random.Random, repr=False)

    def set_rng(self, rng: random.Random) -> None:
        """Set the random number generator for deterministic behavior.

        Args:
            rng: The random number generator instance to use.
        """
        self._rng = rng

    @property
    def position(self) -> tuple[int, int]:
        """Return the agent's current position as a tuple.

        Returns:
            A tuple of (x, y) coordinates.
        """
        return (self.x, self.y)

    @position.setter
    def position(self, pos: tuple[int, int]) -> None:
        """Set the agent's position from a tuple.

        Args:
            pos: A tuple of (x, y) coordinates.
        """
        self.x, self.y = pos

    def get_symbol(self) -> str:
        """Return the ASCII symbol representing this agent.

        Returns:
            'X' if dead, otherwise the role-specific symbol.
        """
        if not self.is_alive:
            return 'X'
        return self.role.get_symbol()

    # =========================================================================
    # Trust Management
    # =========================================================================

    def get_trust(self, agent_id: int) -> float:
        """
        Get the trust score for another agent.
        
        Args:
            agent_id: The ID of the agent to check trust for.
        
        Returns:
            The trust score, or INITIAL_TRUST if unknown.
        """
        return self.trust_map.get(agent_id, INITIAL_TRUST)

    def modify_trust(self, agent_id: int, delta: float) -> float:
        """
        Modify the trust score for another agent.
        
        Args:
            agent_id: The ID of the agent to modify trust for.
            delta: The amount to add to the trust score.
        
        Returns:
            The new trust score after modification.
        """
        current = self.get_trust(agent_id)
        new_trust = max(MIN_TRUST, min(MAX_TRUST, current + delta))
        self.trust_map[agent_id] = new_trust
        return new_trust

    def decay_trust(self) -> None:
        """Apply trust decay to all known agents.

        Trust scores gradually move toward zero over time. Positive trust
        decreases and negative trust increases by TRUST_DECAY_RATE.
        """
        for agent_id in list(self.trust_map.keys()):
            if self.trust_map[agent_id] > 0:
                self.trust_map[agent_id] = max(
                    0, self.trust_map[agent_id] - TRUST_DECAY_RATE
                )
            elif self.trust_map[agent_id] < 0:
                self.trust_map[agent_id] = min(
                    0, self.trust_map[agent_id] + TRUST_DECAY_RATE
                )

    # =========================================================================
    # Grievance Management
    # =========================================================================

    def get_grievance(self, agent_id: int) -> float:
        """Get the grievance score against another agent.

        Args:
            agent_id: The ID of the agent to check grievance for.

        Returns:
            The grievance score, or 0.0 if none exists.
        """
        return self.grievances.get(agent_id, 0.0)

    def add_grievance(self, agent_id: int, amount: float) -> float:
        """
        Add to the grievance score against another agent.
        
        Args:
            agent_id: The ID of the offending agent.
            amount: The grievance amount to add.
        
        Returns:
            The new grievance score.
        """
        current = self.get_grievance(agent_id)
        new_grievance = min(MAX_GRIEVANCE, current + amount)
        self.grievances[agent_id] = new_grievance
        return new_grievance

    def decay_grievances(self) -> None:
        """Apply grievance decay to all held grievances.

        Grievances decrease by GRIEVANCE_DECAY_RATE each tick. Grievances
        that reach zero are removed entirely.
        """
        for agent_id in list(self.grievances.keys()):
            self.grievances[agent_id] = max(
                0, self.grievances[agent_id] - GRIEVANCE_DECAY_RATE
            )
            if self.grievances[agent_id] <= 0:
                del self.grievances[agent_id]

    # =========================================================================
    # Alliance Management
    # =========================================================================

    def is_allied_with(self, agent_id: int) -> bool:
        """Check if this agent is allied with another.

        Args:
            agent_id: The ID of the agent to check alliance with.

        Returns:
            True if allied, False otherwise.
        """
        return agent_id in self.alliances

    def can_form_alliance(self, agent_id: int) -> bool:
        """Check if trust is high enough to form an alliance.

        Args:
            agent_id: The ID of the agent to potentially ally with.

        Returns:
            True if trust meets ALLIANCE_TRUST_THRESHOLD, False otherwise.
        """
        return self.get_trust(agent_id) >= ALLIANCE_TRUST_THRESHOLD

    def form_alliance(self, agent_id: int) -> bool:
        """
        Form an alliance with another agent.
        
        Args:
            agent_id: The ID of the agent to ally with.
        
        Returns:
            True if alliance was formed, False if trust too low.
        """
        if self.can_form_alliance(agent_id):
            self.alliances.add(agent_id)
            self.modify_trust(agent_id, TRUST_GAIN_ALLIANCE_ACCEPT)
            return True
        return False

    def dissolve_alliance(self, agent_id: int) -> bool:
        """
        Dissolve an alliance with another agent.
        
        Args:
            agent_id: The ID of the agent to break alliance with.
        
        Returns:
            True if alliance existed and was dissolved.
        """
        if agent_id in self.alliances:
            self.alliances.remove(agent_id)
            return True
        return False

    def check_alliance_status(self) -> list[int]:
        """
        Check all alliances and dissolve those where trust is too low.
        
        Returns:
            List of agent IDs whose alliances were dissolved.
        """
        dissolved = []
        for ally_id in list(self.alliances):
            if self.get_trust(ally_id) < ALLIANCE_DISSOLVE_THRESHOLD:
                self.dissolve_alliance(ally_id)
                dissolved.append(ally_id)
        return dissolved

    # =========================================================================
    # Message Handling
    # =========================================================================

    def receive_message(self, message: Message) -> bool:
        """
        Receive a message into the inbox.
        
        Args:
            message: The message to receive.
        
        Returns:
            True if message was added, False if inbox full.
        """
        if len(self.inbox) < MAX_INBOX_SIZE:
            self.inbox.append(message)
            return True
        return False

    def get_unread_messages(self) -> list[Message]:
        """Get all unread messages from the inbox.

        Returns:
            List of messages that have not been marked as read.
        """
        return [msg for msg in self.inbox if not msg.read]

    def clear_read_messages(self) -> int:
        """
        Remove all read messages from the inbox.
        
        Returns:
            Number of messages removed.
        """
        original_count = len(self.inbox)
        self.inbox = deque(
            [msg for msg in self.inbox if not msg.read],
            maxlen=MAX_INBOX_SIZE
        )
        return original_count - len(self.inbox)

    # =========================================================================
    # Resource Management
    # =========================================================================

    def spend_energy(self, amount: int) -> bool:
        """
        Spend energy on an action.
        
        Args:
            amount: Energy to spend.
        
        Returns:
            True if had enough energy, False otherwise.
        """
        if self.energy >= amount:
            self.energy -= amount
            return True
        return False

    def gain_energy(self, amount: int) -> int:
        """
        Gain energy (capped at maximum).
        
        Args:
            amount: Energy to gain.
        
        Returns:
            Actual amount gained.
        """
        old_energy = self.energy
        self.energy = min(MAX_ENERGY, self.energy + amount)
        return self.energy - old_energy

    def spend_resources(self, amount: int) -> bool:
        """
        Spend resources.
        
        Args:
            amount: Resources to spend.
        
        Returns:
            True if had enough resources, False otherwise.
        """
        if self.resources >= amount:
            self.resources -= amount
            return True
        return False

    def gain_resources(self, amount: int) -> int:
        """
        Gain resources (capped at maximum).
        
        Args:
            amount: Resources to gain.
        
        Returns:
            Actual amount gained.
        """
        old_resources = self.resources
        self.resources = min(MAX_RESOURCES, self.resources + amount)
        return self.resources - old_resources

    def take_damage(self, amount: int) -> bool:
        """
        Take damage, reducing energy.
        
        Args:
            amount: Damage to take.
        
        Returns:
            True if still alive, False if died.
        """
        self.energy -= amount
        if self.energy <= 0:
            self.energy = 0
            self.is_alive = False
            return False
        return True

    # =========================================================================
    # Action Cost Helpers
    # =========================================================================

    def can_afford_action(self, action: ActionType) -> bool:
        """Check if the agent has enough energy for an action.

        Args:
            action: The action type to check affordability for.

        Returns:
            True if the agent has sufficient energy, False otherwise.
        """
        costs = {
            ActionType.MOVE: ENERGY_COST_MOVE,
            ActionType.COMMUNICATE: ENERGY_COST_COMMUNICATE,
            ActionType.GATHER: ENERGY_COST_GATHER,
            ActionType.ATTACK: ENERGY_COST_ATTACK,
            ActionType.FORM_ALLIANCE: ENERGY_COST_COMMUNICATE,
            ActionType.DO_NOTHING: ENERGY_COST_IDLE,
        }
        return self.energy >= costs.get(action, 0)

    def pay_action_cost(self, action: ActionType) -> bool:
        """Pay the energy cost for an action.

        Args:
            action: The action type to pay for.

        Returns:
            True if payment succeeded, False if insufficient energy.
        """
        costs = {
            ActionType.MOVE: ENERGY_COST_MOVE,
            ActionType.COMMUNICATE: ENERGY_COST_COMMUNICATE,
            ActionType.GATHER: ENERGY_COST_GATHER,
            ActionType.ATTACK: ENERGY_COST_ATTACK,
            ActionType.FORM_ALLIANCE: ENERGY_COST_COMMUNICATE,
            ActionType.DO_NOTHING: ENERGY_COST_IDLE,
        }
        return self.spend_energy(costs.get(action, 0))

    def get_gather_rate(self) -> int:
        """Get the resource gathering rate based on role.

        Returns:
            GATHER_RATE_FARMER for farmers, GATHER_RATE_DEFAULT for others.
        """
        if self.role == AgentRole.FARMER:
            return GATHER_RATE_FARMER
        return GATHER_RATE_DEFAULT

    # =========================================================================
    # Decision Making (Template Methods - Override in Subclasses)
    # =========================================================================

    def process_inbox(self, world: World) -> list[tuple[int, float]]:
        """
        Process all unread messages and update internal state.
        
        This method should be called each tick before deciding on an action.
        It updates trust and grievances based on received messages.
        
        Args:
            world: The simulation world (for context).
        
        Returns:
            List of (agent_id, trust_change) tuples from processing.
        """
        trust_changes = []
        
        for message in self.get_unread_messages():
            change = self._process_message(message, world)
            if change != 0:
                trust_changes.append((message.sender_id, change))
            message.mark_read()
        
        return trust_changes

    def _process_message(self, message: Message, world: World) -> float:
        """Process a single message and return trust change.

        Override this in subclasses for role-specific behavior.

        Args:
            message: The message to process.
            world: The simulation world for context.

        Returns:
            The trust change resulting from processing this message.
        """
        from ..constants import MessageType
        
        sender_id = message.sender_id
        trust_change = 0.0
        
        if message.message_type == MessageType.TRADE_OFFER:
            # Receiving a trade offer slightly increases trust
            trust_change = TRUST_GAIN_TRADE * 0.25
            self.modify_trust(sender_id, trust_change)
            
        elif message.message_type == MessageType.HELP_REQUEST:
            # Help requests don't change trust, but are noted
            pass
            
        elif message.message_type == MessageType.THREAT:
            # Threats decrease trust and add grievance
            trust_change = TRUST_LOSS_THREAT
            self.modify_trust(sender_id, trust_change)
            self.add_grievance(sender_id, abs(trust_change))
            
        elif message.message_type == MessageType.ALLIANCE_INVITE:
            # Invites slightly increase trust
            trust_change = TRUST_GAIN_ALLIANCE_ACCEPT * 0.1
            self.modify_trust(sender_id, trust_change)
            
        elif message.message_type == MessageType.RUMOR:
            # Process rumors about third parties
            content = message.content
            subject_id = content.get('subject_id')
            modifier = content.get('trust_modifier', 0)
            if subject_id is not None and subject_id != self.id:
                # Partially believe rumors based on trust in sender
                sender_trust = self.get_trust(sender_id)
                belief_factor = max(0.1, min(0.9, (sender_trust + 50) / 100))
                self.modify_trust(subject_id, modifier * belief_factor)
        
        return trust_change

    def decide_action(self, world: World) -> tuple[ActionType, Optional[dict]]:
        """
        Decide what action to take this tick.
        
        This is the main decision-making method. Subclasses should override
        this with role-specific behavior patterns.
        
        Args:
            world: The simulation world for context.
        
        Returns:
            Tuple of (action_type, action_params) where params contains
            additional information needed to execute the action.
        """
        # Base implementation: simple survival behavior
        # If low on resources, gather. If low on energy, rest. Otherwise move.
        
        if not self.is_alive:
            return (ActionType.DO_NOTHING, None)
        
        # Check for threats and potential attacks
        nearby_enemies = self._get_nearby_enemies(world)
        if nearby_enemies and self.can_afford_action(ActionType.ATTACK):
            # Attack if we have grievances against a nearby agent
            for enemy in nearby_enemies:
                if self.get_grievance(enemy.id) > 30:
                    return (ActionType.ATTACK, {'target_id': enemy.id})
        
        # Gather resources if running low
        if self.resources < 30 and self.can_afford_action(ActionType.GATHER):
            return (ActionType.GATHER, None)
        
        # Move towards resources or away from threats
        if self.can_afford_action(ActionType.MOVE):
            direction = self._choose_move_direction(world)
            if direction:
                return (ActionType.MOVE, {'direction': direction})
        
        # Default: do nothing to conserve energy
        return (ActionType.DO_NOTHING, None)

    def _get_nearby_enemies(self, world: World) -> list[Agent]:
        """Find agents within 1 cell that we have grievances against.

        Args:
            world: The simulation world to search in.

        Returns:
            List of nearby agents with positive grievance scores.
        """
        enemies = []
        for dx in range(-1, 2):
            for dy in range(-1, 2):
                if dx == 0 and dy == 0:
                    continue
                nx, ny = self.x + dx, self.y + dy
                if 0 <= nx < world.width and 0 <= ny < world.height:
                    other = world.get_agent_at(nx, ny)
                    if other and other.id != self.id and other.is_alive:
                        if self.get_grievance(other.id) > 0:
                            enemies.append(other)
        return enemies

    def _choose_move_direction(self, world: World) -> Optional[tuple[int, int]]:
        """Choose a direction to move based on current state.

        Args:
            world: The simulation world for checking valid positions.

        Returns:
            A tuple (dx, dy) direction, or None if no valid moves.
        """
        from ..constants import DIRECTIONS
        
        valid_directions = []
        for dx, dy in DIRECTIONS:
            nx, ny = self.x + dx, self.y + dy
            if world.is_valid_position(nx, ny) and not world.get_agent_at(nx, ny):
                valid_directions.append((dx, dy))
        
        if valid_directions:
            return self._rng.choice(valid_directions)
        return None

    def tick_update(self) -> None:
        """
        Perform end-of-tick maintenance.
        
        This applies decay to trust and grievances, and handles starvation.
        """
        self.decay_trust()
        self.decay_grievances()
        self.check_alliance_status()
        self.clear_read_messages()

    def __hash__(self) -> int:
        """Make agents hashable by their ID.

        Returns:
            Hash of the agent's ID.
        """
        return hash(self.id)

    def __eq__(self, other: object) -> bool:
        """Two agents are equal if they have the same ID.

        Args:
            other: The object to compare with.

        Returns:
            True if other is an Agent with the same ID, False otherwise.
        """
        if isinstance(other, Agent):
            return self.id == other.id
        return False
