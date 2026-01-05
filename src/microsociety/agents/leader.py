"""
Leader role behavior module.

Leaders coordinate groups, form alliances, and direct collective action.
They focus on diplomacy and organization rather than direct resource gathering.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from ..constants import (
    ActionType,
    ALLIANCE_TRUST_THRESHOLD,
    MessageType,
    TRUST_GAIN_ALLIANCE_ACCEPT,
    TRUST_GAIN_HELP,
)
from ..messages import create_alliance_invite, create_help_request, Message

if TYPE_CHECKING:
    from ..world import World
    from .base import Agent


class LeaderBehavior:
    """
    Behavior module for Leader role agents.
    
    Leaders prioritize:
    1. Building and maintaining alliances
    2. Coordinating group activities
    3. Mediating conflicts between allies
    4. Strategic positioning for influence
    """

    @staticmethod
    def decide_action(
        agent: Agent,
        world: World
    ) -> tuple[ActionType, Optional[dict]]:
        """
        Determine the leader's action for this tick.
        
        Leaders focus on diplomacy and coordination:
        1. Form new alliances with trusted agents
        2. Send help requests to coordinate allies
        3. Spread positive rumors about allies
        4. Move strategically to maintain influence
        5. Gather resources to share with allies
        
        Args:
            agent: The leader agent making the decision.
            world: The simulation world for context.
        
        Returns:
            Tuple of (action_type, action_params).
        """
        if not agent.is_alive:
            return (ActionType.DO_NOTHING, None)
        
        # Priority 1: Form alliances with trusted non-allies
        if agent.can_afford_action(ActionType.FORM_ALLIANCE):
            alliance_target = LeaderBehavior._find_alliance_candidate(agent, world)
            if alliance_target:
                return (ActionType.COMMUNICATE, {
                    'message_type': MessageType.ALLIANCE_INVITE,
                    'target_id': alliance_target.id,
                    'alliance_name': f"Council of {agent.id}"
                })
        
        # Priority 2: Coordinate allies through help requests
        if agent.can_afford_action(ActionType.COMMUNICATE) and len(agent.alliances) > 0:
            coord_params = LeaderBehavior._coordinate_allies(agent, world)
            if coord_params:
                return (ActionType.COMMUNICATE, coord_params)
        
        # Priority 3: Spread positive rumors about allies
        if agent.can_afford_action(ActionType.COMMUNICATE):
            rumor_params = LeaderBehavior._generate_ally_rumor(agent, world)
            if rumor_params:
                return (ActionType.COMMUNICATE, rumor_params)
        
        # Priority 4: Move toward potential allies or away from threats
        if agent.can_afford_action(ActionType.MOVE):
            direction = LeaderBehavior._strategic_move(agent, world)
            if direction:
                return (ActionType.MOVE, {'direction': direction})
        
        # Priority 5: Gather resources to share
        if agent.resources < 60 and agent.can_afford_action(ActionType.GATHER):
            return (ActionType.GATHER, None)
        
        return (ActionType.DO_NOTHING, None)

    @staticmethod
    def _find_alliance_candidate(agent: Agent, world: World) -> Optional[Agent]:
        """Find an agent suitable for alliance formation.

        Searches nearby agents and scores them based on trust level and role.
        Leaders and warriors receive bonus scores for strategic value.

        Args:
            agent: The leader agent seeking alliance candidates.
            world: The simulation world for context.

        Returns:
            The best candidate agent for alliance, or None if no suitable
            candidate is found.
        """
        best_candidate = None
        best_score = 0.0
        
        for dx in range(-4, 5):
            for dy in range(-4, 5):
                if dx == 0 and dy == 0:
                    continue
                nx, ny = agent.x + dx, agent.y + dy
                if 0 <= nx < world.width and 0 <= ny < world.height:
                    other = world.get_agent_at(nx, ny)
                    if other and other.is_alive and other.id != agent.id:
                        if agent.is_allied_with(other.id):
                            continue
                        
                        trust = agent.get_trust(other.id)
                        # Score based on trust and potential value
                        score = trust
                        
                        # Bonus for other leaders (alliance of alliances)
                        from ..constants import AgentRole
                        if other.role == AgentRole.LEADER:
                            score += 20
                        # Bonus for warriors (protection)
                        elif other.role == AgentRole.WARRIOR:
                            score += 10
                        
                        if trust > ALLIANCE_TRUST_THRESHOLD - 15:
                            if score > best_score:
                                best_score = score
                                best_candidate = other
        
        return best_candidate

    @staticmethod
    def _coordinate_allies(
        agent: Agent,
        world: World
    ) -> Optional[dict]:
        """Send coordination messages to allies.

        Checks nearby allies for those in danger (low energy or resources)
        and sends help requests to other allies.

        Args:
            agent: The leader agent coordinating allies.
            world: The simulation world for context.

        Returns:
            A dictionary of communication parameters for help request,
            or None if no coordination is needed.
        """
        nearby_allies = []
        
        for ally_id in agent.alliances:
            for dx in range(-5, 6):
                for dy in range(-5, 6):
                    nx, ny = agent.x + dx, agent.y + dy
                    if 0 <= nx < world.width and 0 <= ny < world.height:
                        ally = world.get_agent_at(nx, ny)
                        if ally and ally.id == ally_id and ally.is_alive:
                            nearby_allies.append(ally)
        
        if not nearby_allies:
            return None
        
        # Check if any ally is in danger
        for ally in nearby_allies:
            if ally.energy < 30 or ally.resources < 20:
                # Send help request to other allies
                other_allies = [a for a in nearby_allies if a.id != ally.id]
                if other_allies:
                    target = agent._rng.choice(other_allies)
                    return {
                        'message_type': MessageType.HELP_REQUEST,
                        'target_id': target.id,
                        'reason': f'Ally {ally.id} needs assistance',
                        'urgency': 8
                    }
        
        return None

    @staticmethod
    def _generate_ally_rumor(agent: Agent, world: World) -> Optional[dict]:
        """Generate positive rumors about allies to non-allies.

        Spreads positive information about allied agents to nearby non-allies
        to improve their trust and potentially recruit new alliance members.

        Args:
            agent: The leader agent spreading rumors.
            world: The simulation world for context.

        Returns:
            A dictionary of communication parameters for the rumor message,
            or None if no suitable target exists.
        """
        if not agent.alliances:
            return None
        
        # Find non-allied agents nearby
        non_allies = []
        for dx in range(-4, 5):
            for dy in range(-4, 5):
                if dx == 0 and dy == 0:
                    continue
                nx, ny = agent.x + dx, agent.y + dy
                if 0 <= nx < world.width and 0 <= ny < world.height:
                    other = world.get_agent_at(nx, ny)
                    if other and other.is_alive and other.id != agent.id:
                        if not agent.is_allied_with(other.id):
                            non_allies.append(other)
        
        if not non_allies:
            return None
        
        # Pick an ally to promote
        ally_id = agent._rng.choice(list(agent.alliances))
        target = agent._rng.choice(non_allies)
        
        return {
            'message_type': MessageType.RUMOR,
            'target_id': target.id,
            'subject_id': ally_id,
            'rumor_type': 'positive',
            'trust_modifier': 15.0
        }

    @staticmethod
    def _strategic_move(
        agent: Agent,
        world: World
    ) -> Optional[tuple[int, int]]:
        """Choose a strategic movement direction.

        Evaluates possible movement directions based on proximity to potential
        allies and existing alliance members.

        Args:
            agent: The leader agent deciding movement.
            world: The simulation world for context.

        Returns:
            A tuple (dx, dy) representing the movement direction,
            or None if no valid movement is available.
        """
        from ..constants import DIRECTIONS
        
        # Calculate scores for each direction
        direction_scores: dict[tuple[int, int], float] = {}
        
        for dx, dy in DIRECTIONS:
            nx, ny = agent.x + dx, agent.y + dy
            if not world.is_valid_position(nx, ny):
                continue
            if world.get_agent_at(nx, ny):
                continue
            
            score = 0.0
            
            # Score based on nearby potential allies
            for ddx in range(-3, 4):
                for ddy in range(-3, 4):
                    nnx, nny = nx + ddx, ny + ddy
                    if 0 <= nnx < world.width and 0 <= nny < world.height:
                        other = world.get_agent_at(nnx, nny)
                        if other and other.is_alive and other.id != agent.id:
                            trust = agent.get_trust(other.id)
                            if not agent.is_allied_with(other.id):
                                # Bonus for moving toward potential allies
                                if trust > 0:
                                    score += trust * 0.1
                            else:
                                # Small bonus for staying near allies
                                score += 5
            
            direction_scores[(dx, dy)] = score
        
        if not direction_scores:
            return None
        
        # Pick best direction or random among good ones
        max_score = max(direction_scores.values())
        good_directions = [
            d for d, s in direction_scores.items()
            if s >= max_score * 0.8
        ]
        
        if good_directions:
            return agent._rng.choice(good_directions)
        return None

    @staticmethod
    def process_message(agent: Agent, message: Message, world: World) -> float:
        """Process a message with leader-specific behavior.

        Leaders are highly receptive to alliances and help requests.
        They respond diplomatically to threats and are skeptical of rumors,
        verifying them against their own knowledge.

        Args:
            agent: The leader agent processing the message.
            message: The message to process.
            world: The simulation world for context.

        Returns:
            The trust change applied as a result of processing the message.
        """
        sender_id = message.sender_id
        trust_change = 0.0
        
        if message.message_type == MessageType.ALLIANCE_INVITE:
            # Leaders love alliance invites
            trust_change = TRUST_GAIN_ALLIANCE_ACCEPT * 0.75
            agent.modify_trust(sender_id, trust_change)
            # Automatically accept if trust is sufficient
            if agent.can_form_alliance(sender_id):
                agent.form_alliance(sender_id)
            
        elif message.message_type == MessageType.HELP_REQUEST:
            # Leaders take help requests seriously
            trust_change = TRUST_GAIN_HELP * 0.5
            agent.modify_trust(sender_id, trust_change)
            
        elif message.message_type == MessageType.TRADE_OFFER:
            # Leaders see trade as relationship building
            trust_change = 5.0
            agent.modify_trust(sender_id, trust_change)
            
        elif message.message_type == MessageType.THREAT:
            # Leaders respond diplomatically but note the aggression
            trust_change = -15.0
            agent.modify_trust(sender_id, trust_change)
            agent.add_grievance(sender_id, 20.0)
            
        elif message.message_type == MessageType.RUMOR:
            # Leaders are skeptical of rumors
            content = message.content
            subject_id = content.get('subject_id')
            modifier = content.get('trust_modifier', 0)
            if subject_id is not None and subject_id != agent.id:
                # Leaders verify rumors against their own knowledge
                sender_trust = agent.get_trust(sender_id)
                belief_factor = max(0.1, min(0.5, (sender_trust + 20) / 100))
                agent.modify_trust(subject_id, modifier * belief_factor)
        
        return trust_change
