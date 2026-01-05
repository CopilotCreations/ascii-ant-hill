"""
Warrior role behavior module.

Warriors are combat-focused agents who protect allies, intimidate enemies,
and resolve conflicts through force when necessary.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from ..constants import (
    ActionType,
    AgentRole,
    GRIEVANCE_ATTACK_THRESHOLD,
    MessageType,
    TRUST_LOSS_ATTACK,
    WARRIOR_ATTACK_BONUS,
)
from ..messages import create_threat, Message

if TYPE_CHECKING:
    from ..world import World
    from .base import Agent


class WarriorBehavior:
    """
    Behavior module for Warrior role agents.
    
    Warriors prioritize:
    1. Attacking agents with high grievances
    2. Protecting allied agents
    3. Intimidating potential threats
    4. Gathering resources for combat readiness
    """

    @staticmethod
    def decide_action(
        agent: Agent,
        world: World
    ) -> tuple[ActionType, Optional[dict]]:
        """
        Determine the warrior's action for this tick.
        
        Warriors follow an aggressive priority system:
        1. Attack nearby enemies with high grievances
        2. Move toward enemies to engage
        3. Send threats to potential targets
        4. Gather resources to maintain combat readiness
        5. Move to patrol the area
        
        Args:
            agent: The warrior agent making the decision.
            world: The simulation world for context.
        
        Returns:
            Tuple of (action_type, action_params).
        """
        if not agent.is_alive:
            return (ActionType.DO_NOTHING, None)
        
        # Priority 1: Attack adjacent enemies
        if agent.can_afford_action(ActionType.ATTACK):
            attack_target = WarriorBehavior._find_attack_target(agent, world)
            if attack_target:
                return (ActionType.ATTACK, {'target_id': attack_target.id})
        
        # Priority 2: Move toward distant enemies
        enemy_direction = WarriorBehavior._find_enemy_direction(agent, world)
        if enemy_direction and agent.can_afford_action(ActionType.MOVE):
            return (ActionType.MOVE, {'direction': enemy_direction})
        
        # Priority 3: Send threats to intimidate
        if agent.can_afford_action(ActionType.COMMUNICATE):
            threat_target = WarriorBehavior._find_threat_target(agent, world)
            if threat_target:
                return (ActionType.COMMUNICATE, {
                    'message_type': MessageType.THREAT,
                    'target_id': threat_target.id,
                    'demand': 'resources',
                    'consequence': 'attack'
                })
        
        # Priority 4: Protect allies if they're threatened
        ally_in_danger = WarriorBehavior._find_ally_in_danger(agent, world)
        if ally_in_danger and agent.can_afford_action(ActionType.MOVE):
            direction = WarriorBehavior._direction_toward(
                agent, ally_in_danger, world
            )
            if direction:
                return (ActionType.MOVE, {'direction': direction})
        
        # Priority 5: Gather resources if low
        if agent.resources < 40 and agent.can_afford_action(ActionType.GATHER):
            return (ActionType.GATHER, None)
        
        # Priority 6: Patrol - move randomly
        if agent.can_afford_action(ActionType.MOVE):
            direction = WarriorBehavior._patrol_direction(agent, world)
            if direction:
                return (ActionType.MOVE, {'direction': direction})
        
        return (ActionType.DO_NOTHING, None)

    @staticmethod
    def _find_attack_target(agent: Agent, world: World) -> Optional[Agent]:
        """Find an adjacent agent to attack based on grievances.

        Searches all adjacent cells for potential targets and selects the one
        with the highest grievance score. Allies are protected unless grievance
        is extreme (>80).

        Args:
            agent: The warrior agent looking for targets.
            world: The simulation world containing all agents.

        Returns:
            The best target agent to attack, or None if no valid target exists.
        """
        best_target = None
        highest_grievance = 0.0
        
        for dx in range(-1, 2):
            for dy in range(-1, 2):
                if dx == 0 and dy == 0:
                    continue
                nx, ny = agent.x + dx, agent.y + dy
                if 0 <= nx < world.width and 0 <= ny < world.height:
                    other = world.get_agent_at(nx, ny)
                    if other and other.is_alive and other.id != agent.id:
                        # Don't attack allies unless grievance is extreme
                        if agent.is_allied_with(other.id):
                            if agent.get_grievance(other.id) < 80:
                                continue
                        
                        grievance = agent.get_grievance(other.id)
                        if grievance > highest_grievance:
                            highest_grievance = grievance
                            best_target = other
        
        # Only attack if grievance exceeds threshold
        if highest_grievance >= GRIEVANCE_ATTACK_THRESHOLD * 0.5:
            return best_target
        
        return None

    @staticmethod
    def _find_enemy_direction(
        agent: Agent,
        world: World
    ) -> Optional[tuple[int, int]]:
        """Find direction toward a distant enemy with high grievance.

        Scans a 5-cell radius for non-allied agents with grievance above
        the threshold and returns the direction to move toward them.

        Args:
            agent: The warrior agent searching for enemies.
            world: The simulation world containing all agents.

        Returns:
            A tuple (dx, dy) indicating the direction to move, or None if
            no enemy is found.
        """
        best_enemy = None
        highest_grievance = GRIEVANCE_ATTACK_THRESHOLD * 0.3
        
        for dx in range(-5, 6):
            for dy in range(-5, 6):
                if abs(dx) <= 1 and abs(dy) <= 1:
                    continue  # Skip adjacent cells
                nx, ny = agent.x + dx, agent.y + dy
                if 0 <= nx < world.width and 0 <= ny < world.height:
                    other = world.get_agent_at(nx, ny)
                    if other and other.is_alive and other.id != agent.id:
                        if not agent.is_allied_with(other.id):
                            grievance = agent.get_grievance(other.id)
                            if grievance > highest_grievance:
                                highest_grievance = grievance
                                best_enemy = other
        
        if best_enemy:
            return WarriorBehavior._direction_toward(agent, best_enemy, world)
        
        return None

    @staticmethod
    def _find_threat_target(agent: Agent, world: World) -> Optional[Agent]:
        """Find an agent to threaten (moderate grievance, not adjacent).

        Searches for non-allied agents within a 3-cell radius that have
        moderate grievance or appear weak (low energy, non-warrior).

        Args:
            agent: The warrior agent looking for intimidation targets.
            world: The simulation world containing all agents.

        Returns:
            An agent suitable for threatening, or None if no target is found.
        """
        for dx in range(-3, 4):
            for dy in range(-3, 4):
                if abs(dx) <= 1 and abs(dy) <= 1:
                    continue
                nx, ny = agent.x + dx, agent.y + dy
                if 0 <= nx < world.width and 0 <= ny < world.height:
                    other = world.get_agent_at(nx, ny)
                    if other and other.is_alive and other.id != agent.id:
                        if not agent.is_allied_with(other.id):
                            # Threaten agents we have moderate grievance with
                            grievance = agent.get_grievance(other.id)
                            if 10 < grievance < GRIEVANCE_ATTACK_THRESHOLD:
                                return other
                            # Also threaten weak-looking agents
                            if other.energy < 30 and other.role != AgentRole.WARRIOR:
                                return other
        return None

    @staticmethod
    def _find_ally_in_danger(agent: Agent, world: World) -> Optional[Agent]:
        """Find an allied agent who is near a hostile agent.

        Searches for allies within a 6-cell radius and checks if they have
        hostile agents (grievance > 30) adjacent to them.

        Args:
            agent: The warrior agent looking to protect allies.
            world: The simulation world containing all agents.

        Returns:
            An allied agent in danger, or None if no ally needs protection.
        """
        for ally_id in agent.alliances:
            # Find ally position
            for dx in range(-6, 7):
                for dy in range(-6, 7):
                    nx, ny = agent.x + dx, agent.y + dy
                    if 0 <= nx < world.width and 0 <= ny < world.height:
                        ally = world.get_agent_at(nx, ny)
                        if ally and ally.id == ally_id and ally.is_alive:
                            # Check if ally has nearby threats
                            for ddx in range(-1, 2):
                                for ddy in range(-1, 2):
                                    nnx, nny = ally.x + ddx, ally.y + ddy
                                    if 0 <= nnx < world.width and 0 <= nny < world.height:
                                        threat = world.get_agent_at(nnx, nny)
                                        if threat and threat.is_alive:
                                            if threat.get_grievance(ally.id) > 30:
                                                return ally
        return None

    @staticmethod
    def _direction_toward(
        agent: Agent,
        target: Agent,
        world: World
    ) -> Optional[tuple[int, int]]:
        """Calculate direction toward a target agent.

        Attempts to find a valid movement direction toward the target,
        trying the direct path first and then alternative directions.

        Args:
            agent: The agent that wants to move.
            target: The target agent to move toward.
            world: The simulation world for position validation.

        Returns:
            A tuple (dx, dy) representing the movement direction, or None
            if no valid path exists.
        """
        from ..constants import DIRECTIONS
        
        dx = target.x - agent.x
        dy = target.y - agent.y
        
        if dx != 0:
            dx = dx // abs(dx)
        if dy != 0:
            dy = dy // abs(dy)
        
        # Try direct path first
        nx, ny = agent.x + dx, agent.y + dy
        if world.is_valid_position(nx, ny) and not world.get_agent_at(nx, ny):
            return (dx, dy)
        
        # Try other directions toward target
        for ddx, ddy in DIRECTIONS:
            if ddx * (target.x - agent.x) < 0 or ddy * (target.y - agent.y) < 0:
                continue  # Skip directions away from target
            nx, ny = agent.x + ddx, agent.y + ddy
            if world.is_valid_position(nx, ny) and not world.get_agent_at(nx, ny):
                return (ddx, ddy)
        
        return None

    @staticmethod
    def _patrol_direction(
        agent: Agent,
        world: World
    ) -> Optional[tuple[int, int]]:
        """Choose a random patrol direction.

        Selects a random valid direction from available movement options
        where the destination cell is unoccupied.

        Args:
            agent: The warrior agent on patrol.
            world: The simulation world for position validation.

        Returns:
            A tuple (dx, dy) representing the patrol direction, or None
            if no valid direction is available.
        """
        from ..constants import DIRECTIONS
        
        valid = []
        for dx, dy in DIRECTIONS:
            nx, ny = agent.x + dx, agent.y + dy
            if world.is_valid_position(nx, ny) and not world.get_agent_at(nx, ny):
                valid.append((dx, dy))
        
        if valid:
            return agent._rng.choice(valid)
        return None

    @staticmethod
    def get_attack_bonus() -> float:
        """Return the warrior's combat bonus.

        Warriors have an innate attack bonus that increases their damage
        output in combat situations.

        Returns:
            The warrior attack bonus multiplier from constants.
        """
        return WARRIOR_ATTACK_BONUS

    @staticmethod
    def process_message(agent: Agent, message: Message, world: World) -> float:
        """Process a message with warrior-specific behavior.

        Warriors react strongly to threats and alliance invites,
        but are less interested in trade. Threats increase grievance
        significantly.

        Args:
            agent: The warrior agent receiving the message.
            message: The message being processed.
            world: The simulation world for context.

        Returns:
            The trust change value resulting from processing the message.
        """
        from ..constants import TRUST_GAIN_ALLIANCE_ACCEPT
        
        sender_id = message.sender_id
        trust_change = 0.0
        
        if message.message_type == MessageType.THREAT:
            # Warriors don't take kindly to threats - grievance and distrust
            trust_change = -25.0
            agent.modify_trust(sender_id, trust_change)
            agent.add_grievance(sender_id, 40.0)
            
        elif message.message_type == MessageType.ALLIANCE_INVITE:
            # Warriors value strong alliances
            trust_change = 10.0
            agent.modify_trust(sender_id, trust_change)
            
        elif message.message_type == MessageType.HELP_REQUEST:
            # Warriors respond to calls for help (especially from allies)
            if agent.is_allied_with(sender_id):
                trust_change = 5.0
            else:
                trust_change = 2.0
            agent.modify_trust(sender_id, trust_change)
            
        elif message.message_type == MessageType.TRADE_OFFER:
            # Warriors are indifferent to trade
            trust_change = 1.0
            agent.modify_trust(sender_id, trust_change)
        
        return trust_change
