"""
Farmer role behavior module.

Farmers excel at gathering resources and prefer cooperative relationships.
They avoid conflict and focus on building stable trading partnerships.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from ..constants import (
    ActionType,
    AgentRole,
    GATHER_RATE_FARMER,
    MessageType,
    TRUST_GAIN_TRADE,
)
from ..messages import create_trade_offer, Message

if TYPE_CHECKING:
    from ..world import World
    from .base import Agent


class FarmerBehavior:
    """
    Behavior module for Farmer role agents.
    
    Farmers prioritize:
    1. Gathering resources efficiently
    2. Trading surplus resources for energy/alliances
    3. Avoiding conflict
    4. Building stable relationships
    """

    @staticmethod
    def decide_action(
        agent: Agent,
        world: World
    ) -> tuple[ActionType, Optional[dict]]:
        """
        Determine the farmer's action for this tick.
        
        Farmers follow a simple priority system:
        1. Flee if threatened by nearby warriors
        2. Gather if resources are not at maximum
        3. Trade if resources are high and allies are nearby
        4. Move to find better gathering positions
        
        Args:
            agent: The farmer agent making the decision.
            world: The simulation world for context.
        
        Returns:
            Tuple of (action_type, action_params).
        """
        if not agent.is_alive:
            return (ActionType.DO_NOTHING, None)
        
        # Priority 1: Flee from aggressive agents
        threat = FarmerBehavior._find_threat(agent, world)
        if threat and agent.can_afford_action(ActionType.MOVE):
            flee_dir = FarmerBehavior._get_flee_direction(agent, threat, world)
            if flee_dir:
                return (ActionType.MOVE, {'direction': flee_dir})
        
        # Priority 2: Gather resources if not full
        if agent.resources < 150 and agent.can_afford_action(ActionType.GATHER):
            return (ActionType.GATHER, None)
        
        # Priority 3: Offer trades to nearby agents with good trust
        if agent.resources > 80 and agent.can_afford_action(ActionType.COMMUNICATE):
            trade_target = FarmerBehavior._find_trade_partner(agent, world)
            if trade_target:
                return (ActionType.COMMUNICATE, {
                    'message_type': MessageType.TRADE_OFFER,
                    'target_id': trade_target.id,
                    'offer_amount': 20,
                    'request_amount': 10
                })
        
        # Priority 4: Move to find better positions
        if agent.can_afford_action(ActionType.MOVE):
            direction = FarmerBehavior._choose_safe_direction(agent, world)
            if direction:
                return (ActionType.MOVE, {'direction': direction})
        
        return (ActionType.DO_NOTHING, None)

    @staticmethod
    def _find_threat(agent: Agent, world: World) -> Optional[Agent]:
        """Find a nearby threatening agent (warrior with grievance).

        Scans a 5x5 area around the agent looking for warriors with high
        grievances or agents that have previously attacked this farmer.

        Args:
            agent: The farmer agent checking for threats.
            world: The simulation world for context.

        Returns:
            The threatening agent if found, None otherwise.
        """
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                if dx == 0 and dy == 0:
                    continue
                nx, ny = agent.x + dx, agent.y + dy
                if 0 <= nx < world.width and 0 <= ny < world.height:
                    other = world.get_agent_at(nx, ny)
                    if other and other.is_alive and other.id != agent.id:
                        # Consider warriors with grievances as threats
                        if other.role == AgentRole.WARRIOR:
                            if other.get_grievance(agent.id) > 20:
                                return other
                        # Also consider anyone who attacked us
                        if agent.get_grievance(other.id) > 40:
                            return other
        return None

    @staticmethod
    def _get_flee_direction(
        agent: Agent,
        threat: Agent,
        world: World
    ) -> Optional[tuple[int, int]]:
        """Calculate direction to flee from a threat.

        Attempts to find a valid direction away from the threatening agent.
        First tries the direct opposite direction, then tries other directions
        that lead away from the threat.

        Args:
            agent: The farmer agent fleeing.
            threat: The threatening agent to flee from.
            world: The simulation world for boundary and collision checks.

        Returns:
            A tuple (dx, dy) representing the flee direction, or None if
            no valid flee direction is available.
        """
        from ..constants import DIRECTIONS
        
        # Direction away from threat
        dx = agent.x - threat.x
        dy = agent.y - threat.y
        
        # Normalize to unit direction
        if dx != 0:
            dx = dx // abs(dx)
        if dy != 0:
            dy = dy // abs(dy)
        
        # Try the direct flee direction first
        nx, ny = agent.x + dx, agent.y + dy
        if world.is_valid_position(nx, ny) and not world.get_agent_at(nx, ny):
            return (dx, dy)
        
        # Try other directions away from threat
        for ddx, ddy in DIRECTIONS:
            if ddx * (threat.x - agent.x) >= 0 and ddy * (threat.y - agent.y) >= 0:
                continue  # Skip directions toward threat
            nx, ny = agent.x + ddx, agent.y + ddy
            if world.is_valid_position(nx, ny) and not world.get_agent_at(nx, ny):
                return (ddx, ddy)
        
        return None

    @staticmethod
    def _find_trade_partner(agent: Agent, world: World) -> Optional[Agent]:
        """Find a nearby agent suitable for trading.

        Searches a 7x7 area around the agent for potential trade partners.
        Prefers agents with higher trust scores, but will consider any agent
        with trust above -20.

        Args:
            agent: The farmer agent looking for trade partners.
            world: The simulation world for context.

        Returns:
            The best trade partner found, or None if no suitable partner exists.
        """
        best_partner = None
        best_trust = -100.0
        
        for dx in range(-3, 4):
            for dy in range(-3, 4):
                if dx == 0 and dy == 0:
                    continue
                nx, ny = agent.x + dx, agent.y + dy
                if 0 <= nx < world.width and 0 <= ny < world.height:
                    other = world.get_agent_at(nx, ny)
                    if other and other.is_alive and other.id != agent.id:
                        trust = agent.get_trust(other.id)
                        # Prefer trading with trusted agents
                        if trust > best_trust and trust > -20:
                            best_partner = other
                            best_trust = trust
        
        return best_partner

    @staticmethod
    def _choose_safe_direction(
        agent: Agent,
        world: World
    ) -> Optional[tuple[int, int]]:
        """Choose a safe direction to move, avoiding threats.

        Evaluates all possible movement directions and filters out those
        that would move toward threatening warriors. Falls back to any
        valid direction if no safe directions are available.

        Args:
            agent: The farmer agent choosing a direction.
            world: The simulation world for boundary and collision checks.

        Returns:
            A tuple (dx, dy) representing the chosen direction, or None if
            no valid direction is available.
        """
        from ..constants import DIRECTIONS
        
        valid_directions = []
        for dx, dy in DIRECTIONS:
            nx, ny = agent.x + dx, agent.y + dy
            if world.is_valid_position(nx, ny) and not world.get_agent_at(nx, ny):
                # Check if this direction moves toward a threat
                is_safe = True
                for ddx in range(-2, 3):
                    for ddy in range(-2, 3):
                        nnx, nny = nx + ddx, ny + ddy
                        if 0 <= nnx < world.width and 0 <= nny < world.height:
                            other = world.get_agent_at(nnx, nny)
                            if other and other.is_alive:
                                if other.role == AgentRole.WARRIOR:
                                    if other.get_grievance(agent.id) > 20:
                                        is_safe = False
                                        break
                    if not is_safe:
                        break
                if is_safe:
                    valid_directions.append((dx, dy))
        
        if valid_directions:
            return agent._rng.choice(valid_directions)
        
        # If no safe directions, try any valid direction
        for dx, dy in DIRECTIONS:
            nx, ny = agent.x + dx, agent.y + dy
            if world.is_valid_position(nx, ny) and not world.get_agent_at(nx, ny):
                return (dx, dy)
        
        return None

    @staticmethod
    def process_message(agent: Agent, message: Message, world: World) -> float:
        """
        Process a message with farmer-specific behavior.
        
        Farmers are more receptive to trade offers and alliance invites,
        and more scared of threats.
        """
        sender_id = message.sender_id
        trust_change = 0.0
        
        if message.message_type == MessageType.TRADE_OFFER:
            # Farmers love trade offers - increases trust more
            trust_change = TRUST_GAIN_TRADE * 0.5
            agent.modify_trust(sender_id, trust_change)
            
        elif message.message_type == MessageType.THREAT:
            # Farmers are very affected by threats
            trust_change = -20.0
            agent.modify_trust(sender_id, trust_change)
            agent.add_grievance(sender_id, 30.0)
            
        elif message.message_type == MessageType.ALLIANCE_INVITE:
            # Farmers welcome alliances
            trust_change = 5.0
            agent.modify_trust(sender_id, trust_change)
            
        elif message.message_type == MessageType.HELP_REQUEST:
            # Farmers are sympathetic to help requests
            trust_change = 2.0
            agent.modify_trust(sender_id, trust_change)
        
        return trust_change
