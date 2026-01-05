"""
Trader role behavior module.

Traders focus on communication, negotiation, and building networks.
They seek profitable exchanges and spread information through rumors.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from ..constants import (
    ActionType,
    ALLIANCE_TRUST_THRESHOLD,
    MessageType,
    TRADE_RESOURCE_MAX,
    TRADE_RESOURCE_MIN,
    TRUST_GAIN_TRADE,
)
from ..messages import create_trade_offer, create_rumor, Message

if TYPE_CHECKING:
    from ..world import World
    from .base import Agent


class TraderBehavior:
    """
    Behavior module for Trader role agents.
    
    Traders prioritize:
    1. Finding profitable trade opportunities
    2. Building a network of trusted partners
    3. Spreading rumors to influence the social landscape
    4. Avoiding combat at all costs
    """

    @staticmethod
    def decide_action(
        agent: Agent,
        world: World
    ) -> tuple[ActionType, Optional[dict]]:
        """
        Determine the trader's action for this tick.
        
        Traders follow a priority system focused on communication:
        1. Flee from any combat
        2. Propose trades to nearby agents
        3. Spread rumors about other agents
        4. Propose alliances to highly trusted agents
        5. Move to find new trading partners
        
        Args:
            agent: The trader agent making the decision.
            world: The simulation world for context.
        
        Returns:
            Tuple of (action_type, action_params).
        """
        if not agent.is_alive:
            return (ActionType.DO_NOTHING, None)
        
        # Priority 1: Flee from any nearby combat-ready agents
        threat = TraderBehavior._find_threat(agent, world)
        if threat and agent.can_afford_action(ActionType.MOVE):
            flee_dir = TraderBehavior._get_flee_direction(agent, threat, world)
            if flee_dir:
                return (ActionType.MOVE, {'direction': flee_dir})
        
        # Priority 2: Initiate trades if we have resources
        if agent.resources > 30 and agent.can_afford_action(ActionType.COMMUNICATE):
            trade_target = TraderBehavior._find_best_trade_target(agent, world)
            if trade_target:
                offer, request = TraderBehavior._calculate_trade_offer(
                    agent, trade_target
                )
                return (ActionType.COMMUNICATE, {
                    'message_type': MessageType.TRADE_OFFER,
                    'target_id': trade_target.id,
                    'offer_amount': offer,
                    'request_amount': request
                })
        
        # Priority 3: Spread rumors to influence trust networks
        if agent.can_afford_action(ActionType.COMMUNICATE):
            rumor_params = TraderBehavior._generate_rumor(agent, world)
            if rumor_params:
                return (ActionType.COMMUNICATE, rumor_params)
        
        # Priority 4: Propose alliances to highly trusted agents
        if agent.can_afford_action(ActionType.FORM_ALLIANCE):
            alliance_target = TraderBehavior._find_alliance_candidate(agent, world)
            if alliance_target:
                return (ActionType.COMMUNICATE, {
                    'message_type': MessageType.ALLIANCE_INVITE,
                    'target_id': alliance_target.id,
                    'alliance_name': f"Trade Guild {agent.id}"
                })
        
        # Priority 5: Gather some resources if low
        if agent.resources < 20 and agent.can_afford_action(ActionType.GATHER):
            return (ActionType.GATHER, None)
        
        # Priority 6: Move to find new partners
        if agent.can_afford_action(ActionType.MOVE):
            direction = TraderBehavior._find_networking_direction(agent, world)
            if direction:
                return (ActionType.MOVE, {'direction': direction})
        
        return (ActionType.DO_NOTHING, None)

    @staticmethod
    def _find_threat(agent: Agent, world: World) -> Optional[Agent]:
        """Find any nearby threatening agent.

        Scans adjacent cells for warriors or agents with high grievance
        scores that may pose a threat to the trader.

        Args:
            agent: The trader agent looking for threats.
            world: The simulation world for context.

        Returns:
            The first threatening agent found, or None if no threats nearby.
        """
        from ..constants import AgentRole
        
        for dx in range(-1, 2):
            for dy in range(-1, 2):
                if dx == 0 and dy == 0:
                    continue
                nx, ny = agent.x + dx, agent.y + dy
                if 0 <= nx < world.width and 0 <= ny < world.height:
                    other = world.get_agent_at(nx, ny)
                    if other and other.is_alive and other.id != agent.id:
                        # Traders are scared of warriors or anyone aggressive
                        if other.role == AgentRole.WARRIOR:
                            return other
                        if agent.get_grievance(other.id) > 20:
                            return other
        return None

    @staticmethod
    def _get_flee_direction(
        agent: Agent,
        threat: Agent,
        world: World
    ) -> Optional[tuple[int, int]]:
        """Calculate direction to flee from a threat.

        Attempts to move directly away from the threat. If that direction
        is blocked, tries any valid direction.

        Args:
            agent: The trader agent fleeing.
            threat: The threatening agent to flee from.
            world: The simulation world for context.

        Returns:
            A tuple (dx, dy) representing the flee direction, or None if
            no valid escape route exists.
        """
        from ..constants import DIRECTIONS
        
        dx = agent.x - threat.x
        dy = agent.y - threat.y
        
        if dx != 0:
            dx = dx // abs(dx)
        if dy != 0:
            dy = dy // abs(dy)
        
        nx, ny = agent.x + dx, agent.y + dy
        if world.is_valid_position(nx, ny) and not world.get_agent_at(nx, ny):
            return (dx, dy)
        
        for ddx, ddy in DIRECTIONS:
            nx, ny = agent.x + ddx, agent.y + ddy
            if world.is_valid_position(nx, ny) and not world.get_agent_at(nx, ny):
                return (ddx, ddy)
        
        return None

    @staticmethod
    def _find_best_trade_target(agent: Agent, world: World) -> Optional[Agent]:
        """Find the best trading partner based on trust and resources.

        Searches within a 4-cell radius for potential trade partners and
        scores them based on trust level and available resources.

        Args:
            agent: The trader agent seeking a trade partner.
            world: The simulation world for context.

        Returns:
            The best candidate agent for trading, or None if no suitable
            partners are found.
        """
        candidates = []
        
        for dx in range(-4, 5):
            for dy in range(-4, 5):
                if dx == 0 and dy == 0:
                    continue
                nx, ny = agent.x + dx, agent.y + dy
                if 0 <= nx < world.width and 0 <= ny < world.height:
                    other = world.get_agent_at(nx, ny)
                    if other and other.is_alive and other.id != agent.id:
                        trust = agent.get_trust(other.id)
                        # Score based on trust and their resources
                        score = trust + (other.resources * 0.5)
                        candidates.append((other, score))
        
        if candidates:
            # Sort by score descending and pick best
            candidates.sort(key=lambda x: x[1], reverse=True)
            return candidates[0][0]
        
        return None

    @staticmethod
    def _calculate_trade_offer(
        agent: Agent,
        target: Agent
    ) -> tuple[int, int]:
        """Calculate a trade offer based on trust levels.

        Determines offer and request amounts based on the agent's trust
        in the target. Higher trust leads to more generous offers.

        Args:
            agent: The trader agent making the offer.
            target: The agent receiving the trade offer.

        Returns:
            A tuple (offer_amount, request_amount) representing the
            resources to offer and request in the trade.
        """
        trust = agent.get_trust(target.id)
        
        # More generous offers to trusted partners
        if trust > 30:
            offer = min(agent.resources // 3, TRADE_RESOURCE_MAX)
            request = offer // 2
        elif trust > 0:
            offer = min(agent.resources // 4, TRADE_RESOURCE_MAX)
            request = offer
        else:
            # Less trusted - request more than we offer
            offer = TRADE_RESOURCE_MIN
            request = TRADE_RESOURCE_MIN * 2
        
        return (max(TRADE_RESOURCE_MIN, offer), max(TRADE_RESOURCE_MIN, request))

    @staticmethod
    def _generate_rumor(agent: Agent, world: World) -> Optional[dict]:
        """Generate a rumor to spread about another agent.

        Creates a rumor message based on the trader's trust in a subject
        agent. Positive rumors are spread about trusted agents, negative
        rumors about distrusted ones.

        Args:
            agent: The trader agent generating the rumor.
            world: The simulation world for context.

        Returns:
            A dict with rumor parameters for the COMMUNICATE action, or
            None if not enough agents are in range to gossip.
        """
        # Find agents to gossip about and to
        agents_in_range = []
        for dx in range(-5, 6):
            for dy in range(-5, 6):
                if dx == 0 and dy == 0:
                    continue
                nx, ny = agent.x + dx, agent.y + dy
                if 0 <= nx < world.width and 0 <= ny < world.height:
                    other = world.get_agent_at(nx, ny)
                    if other and other.is_alive and other.id != agent.id:
                        agents_in_range.append(other)
        
        if len(agents_in_range) < 2:
            return None
        
        # Pick a recipient and a subject
        agent._rng.shuffle(agents_in_range)
        recipient = agents_in_range[0]
        subject = agents_in_range[1]
        
        # Rumor content based on our trust in the subject
        subject_trust = agent.get_trust(subject.id)
        if subject_trust > 20:
            rumor_type = 'positive'
            trust_modifier = 10.0
        elif subject_trust < -20:
            rumor_type = 'negative'
            trust_modifier = -15.0
        else:
            rumor_type = 'neutral'
            trust_modifier = 0.0
        
        return {
            'message_type': MessageType.RUMOR,
            'target_id': recipient.id,
            'subject_id': subject.id,
            'rumor_type': rumor_type,
            'trust_modifier': trust_modifier
        }

    @staticmethod
    def _find_alliance_candidate(agent: Agent, world: World) -> Optional[Agent]:
        """Find an agent suitable for alliance formation.

        Searches within a 3-cell radius for agents with sufficiently high
        trust levels who are not already allied with the trader.

        Args:
            agent: The trader agent seeking alliance partners.
            world: The simulation world for context.

        Returns:
            An agent suitable for alliance formation, or None if no
            candidates meet the trust threshold.
        """
        for dx in range(-3, 4):
            for dy in range(-3, 4):
                if dx == 0 and dy == 0:
                    continue
                nx, ny = agent.x + dx, agent.y + dy
                if 0 <= nx < world.width and 0 <= ny < world.height:
                    other = world.get_agent_at(nx, ny)
                    if other and other.is_alive and other.id != agent.id:
                        trust = agent.get_trust(other.id)
                        # Only propose to agents we trust highly
                        if trust >= ALLIANCE_TRUST_THRESHOLD - 10:
                            if not agent.is_allied_with(other.id):
                                return other
        return None

    @staticmethod
    def _find_networking_direction(
        agent: Agent,
        world: World
    ) -> Optional[tuple[int, int]]:
        """Find direction toward unexplored areas or new agents.

        Randomly selects a valid direction from available moves to
        encourage exploration and finding new trading partners.

        Args:
            agent: The trader agent looking for a direction to move.
            world: The simulation world for context.

        Returns:
            A tuple (dx, dy) representing a valid movement direction,
            or None if no valid moves are available.
        """
        from ..constants import DIRECTIONS
        
        valid_directions = []
        for dx, dy in DIRECTIONS:
            nx, ny = agent.x + dx, agent.y + dy
            if world.is_valid_position(nx, ny) and not world.get_agent_at(nx, ny):
                valid_directions.append((dx, dy))
        
        if valid_directions:
            return agent._rng.choice(valid_directions)
        return None

    @staticmethod
    def process_message(agent: Agent, message: Message, world: World) -> float:
        """Process a message with trader-specific behavior.

        Traders are highly receptive to all forms of communication and
        handle trade offers, rumors, alliance invites, and threats with
        role-appropriate responses.

        Args:
            agent: The trader agent processing the message.
            message: The message being processed.
            world: The simulation world for context.

        Returns:
            The trust change applied to the sender as a result of
            processing this message.
        """
        sender_id = message.sender_id
        trust_change = 0.0
        
        if message.message_type == MessageType.TRADE_OFFER:
            # Traders love trade - significant trust boost
            trust_change = TRUST_GAIN_TRADE * 0.75
            agent.modify_trust(sender_id, trust_change)
            
        elif message.message_type == MessageType.RUMOR:
            # Traders process rumors carefully
            content = message.content
            subject_id = content.get('subject_id')
            modifier = content.get('trust_modifier', 0)
            if subject_id is not None and subject_id != agent.id:
                # Traders are skeptical - only partially believe
                sender_trust = agent.get_trust(sender_id)
                belief_factor = max(0.2, min(0.7, (sender_trust + 30) / 100))
                agent.modify_trust(subject_id, modifier * belief_factor)
            trust_change = 2.0  # Small boost for sharing info
            agent.modify_trust(sender_id, trust_change)
            
        elif message.message_type == MessageType.ALLIANCE_INVITE:
            # Traders consider alliances as business opportunities
            trust_change = 8.0
            agent.modify_trust(sender_id, trust_change)
            
        elif message.message_type == MessageType.THREAT:
            # Traders don't like threats but don't escalate
            trust_change = -15.0
            agent.modify_trust(sender_id, trust_change)
            agent.add_grievance(sender_id, 10.0)
        
        return trust_change
