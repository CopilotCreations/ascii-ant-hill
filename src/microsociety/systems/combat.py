"""
Combat system for MicroSociety.

This module handles all combat-related mechanics including attack resolution,
damage calculation, and combat outcomes.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import TYPE_CHECKING

from ..constants import (
    ALLIANCE_DEFENSE_BONUS,
    BASE_ATTACK_SUCCESS_RATE,
    CombatOutcome,
    DAMAGE_MAX,
    DAMAGE_MIN,
    INTIMIDATION_CHANCE,
    RETREAT_ENERGY_COST,
    TRUST_LOSS_ATTACK,
    TRUST_LOSS_BETRAYAL,
    WARRIOR_ATTACK_BONUS,
    AgentRole,
)

if TYPE_CHECKING:
    from ..agents.base import Agent
    from ..world import World


@dataclass
class CombatResult:
    """
    Result of a combat encounter.
    
    Attributes:
        attacker_id: ID of the attacking agent.
        defender_id: ID of the defending agent.
        outcome: The type of outcome (win, loss, retreat, etc.).
        attacker_damage: Damage dealt to attacker.
        defender_damage: Damage dealt to defender.
        description: Human-readable description of what happened.
    """
    attacker_id: int
    defender_id: int
    outcome: CombatOutcome
    attacker_damage: int
    defender_damage: int
    description: str


class CombatSystem:
    """
    Handles combat resolution between agents.
    
    Combat in MicroSociety is probabilistic but deterministic given
    a random seed. Various factors affect combat outcomes:
    - Agent roles (Warriors get bonuses)
    - Alliance status (Allied agents defend better)
    - Energy levels (Low energy reduces effectiveness)
    - Grievance levels (High grievance increases aggression)
    """

    def __init__(self, rng: random.Random):
        """
        Initialize the combat system.
        
        Args:
            rng: Random number generator for deterministic outcomes.
        """
        self._rng = rng

    def resolve_combat(
        self,
        attacker: Agent,
        defender: Agent,
        world: World
    ) -> CombatResult:
        """
        Resolve a combat encounter between two agents.
        
        The combat system uses the following mechanics:
        1. Calculate attack success probability based on roles and energy
        2. Roll for combat outcome
        3. Determine damage if applicable
        4. Apply trust and grievance changes
        
        Args:
            attacker: The agent initiating combat.
            defender: The agent being attacked.
            world: The simulation world for context.
        
        Returns:
            CombatResult describing the outcome.
        """
        # Calculate attack success probability
        attack_chance = self._calculate_attack_chance(attacker, defender, world)
        
        # Roll for initial outcome
        roll = self._rng.random()
        
        # Check for intimidation first (non-lethal)
        if roll < INTIMIDATION_CHANCE * (1 - attack_chance):
            return self._resolve_intimidation(attacker, defender)
        
        # Check for retreat
        if defender.energy < 30 and self._rng.random() < 0.4:
            return self._resolve_retreat(attacker, defender)
        
        # Actual combat
        if roll < attack_chance:
            return self._resolve_attacker_wins(attacker, defender)
        elif roll < attack_chance + 0.3:
            return self._resolve_mutual_damage(attacker, defender)
        else:
            return self._resolve_defender_wins(attacker, defender)

    def _calculate_attack_chance(
        self,
        attacker: Agent,
        defender: Agent,
        world: World
    ) -> float:
        """Calculate the probability of attacker winning.

        Factors considered:
        - Role bonuses (Warriors attack/defend better)
        - Energy levels of both agents
        - Nearby allied defenders
        - Grievance level of attacker toward defender

        Args:
            attacker: The agent initiating combat.
            defender: The agent being attacked.
            world: The simulation world for context.

        Returns:
            A float between 0.1 and 0.9 representing attack success probability.
        """
        chance = BASE_ATTACK_SUCCESS_RATE
        
        # Warrior bonus for attacker
        if attacker.role == AgentRole.WARRIOR:
            chance += WARRIOR_ATTACK_BONUS
        
        # Warrior bonus for defender (reduces attacker chance)
        if defender.role == AgentRole.WARRIOR:
            chance -= WARRIOR_ATTACK_BONUS * 0.5
        
        # Energy factor
        if attacker.energy > defender.energy:
            chance += 0.1
        elif attacker.energy < defender.energy:
            chance -= 0.1
        
        # Alliance defense bonus
        nearby_allies = self._count_nearby_allies(defender, world)
        if nearby_allies > 0:
            chance -= ALLIANCE_DEFENSE_BONUS * min(nearby_allies, 3)
        
        # Grievance bonus (more motivated attack)
        grievance = attacker.get_grievance(defender.id)
        if grievance > 50:
            chance += 0.1
        
        return max(0.1, min(0.9, chance))

    def _count_nearby_allies(self, agent: Agent, world: World) -> int:
        """Count allied agents adjacent to the given agent.

        Checks all 8 adjacent cells for living allied agents.

        Args:
            agent: The agent whose allies to count.
            world: The simulation world for spatial lookups.

        Returns:
            The number of adjacent allied agents.
        """
        count = 0
        for dx in range(-1, 2):
            for dy in range(-1, 2):
                if dx == 0 and dy == 0:
                    continue
                nx, ny = agent.x + dx, agent.y + dy
                if 0 <= nx < world.width and 0 <= ny < world.height:
                    other = world.get_agent_at(nx, ny)
                    if other and other.is_alive and agent.is_allied_with(other.id):
                        count += 1
        return count

    def _calculate_damage(self, base_multiplier: float = 1.0) -> int:
        """Calculate random damage within the configured range.

        Args:
            base_multiplier: Multiplier to apply to base damage. Defaults to 1.0.

        Returns:
            The calculated damage as an integer.
        """
        base_damage = self._rng.randint(DAMAGE_MIN, DAMAGE_MAX)
        return int(base_damage * base_multiplier)

    def _resolve_attacker_wins(
        self,
        attacker: Agent,
        defender: Agent
    ) -> CombatResult:
        """Resolve combat where attacker wins decisively.

        Applies damage to defender and updates trust/grievance relationships.
        Handles alliance betrayal if the agents were previously allied.

        Args:
            attacker: The attacking agent who won.
            defender: The defending agent who lost.

        Returns:
            CombatResult with ATTACKER_WINS outcome.
        """
        damage = self._calculate_damage(1.2)
        defender.take_damage(damage)
        
        # Update trust and grievances
        defender.modify_trust(attacker.id, TRUST_LOSS_ATTACK)
        defender.add_grievance(attacker.id, abs(TRUST_LOSS_ATTACK))
        
        # Check for betrayal (was ally)
        if defender.is_allied_with(attacker.id):
            defender.modify_trust(attacker.id, TRUST_LOSS_BETRAYAL)
            defender.dissolve_alliance(attacker.id)
            attacker.dissolve_alliance(defender.id)
        
        status = "defeated" if not defender.is_alive else "wounded"
        
        return CombatResult(
            attacker_id=attacker.id,
            defender_id=defender.id,
            outcome=CombatOutcome.ATTACKER_WINS,
            attacker_damage=0,
            defender_damage=damage,
            description=f"Agent {attacker.id} {status} Agent {defender.id} "
                       f"dealing {damage} damage"
        )

    def _resolve_defender_wins(
        self,
        attacker: Agent,
        defender: Agent
    ) -> CombatResult:
        """Resolve combat where defender successfully repels attack.

        Applies damage to attacker and updates trust/grievance relationships.

        Args:
            attacker: The attacking agent who was repelled.
            defender: The defending agent who won.

        Returns:
            CombatResult with DEFENDER_WINS outcome.
        """
        damage = self._calculate_damage(0.8)
        attacker.take_damage(damage)
        
        # Defender gains confidence, attacker gains grievance
        defender.modify_trust(attacker.id, TRUST_LOSS_ATTACK * 0.5)
        attacker.add_grievance(defender.id, 10.0)
        
        status = "defeated" if not attacker.is_alive else "repelled"
        
        return CombatResult(
            attacker_id=attacker.id,
            defender_id=defender.id,
            outcome=CombatOutcome.DEFENDER_WINS,
            attacker_damage=damage,
            defender_damage=0,
            description=f"Agent {defender.id} {status} attack from Agent "
                       f"{attacker.id}, dealing {damage} damage"
        )

    def _resolve_mutual_damage(
        self,
        attacker: Agent,
        defender: Agent
    ) -> CombatResult:
        """Resolve combat where both agents take damage.

        Both agents receive reduced damage and gain grievances toward each other.

        Args:
            attacker: The attacking agent.
            defender: The defending agent.

        Returns:
            CombatResult with MUTUAL_DAMAGE outcome.
        """
        attacker_damage = self._calculate_damage(0.6)
        defender_damage = self._calculate_damage(0.6)
        
        attacker.take_damage(attacker_damage)
        defender.take_damage(defender_damage)
        
        # Both gain grievances
        defender.modify_trust(attacker.id, TRUST_LOSS_ATTACK)
        defender.add_grievance(attacker.id, 20.0)
        attacker.add_grievance(defender.id, 10.0)
        
        return CombatResult(
            attacker_id=attacker.id,
            defender_id=defender.id,
            outcome=CombatOutcome.MUTUAL_DAMAGE,
            attacker_damage=attacker_damage,
            defender_damage=defender_damage,
            description=f"Combat between Agent {attacker.id} and Agent "
                       f"{defender.id}: mutual damage ({attacker_damage}, "
                       f"{defender_damage})"
        )

    def _resolve_intimidation(
        self,
        attacker: Agent,
        defender: Agent
    ) -> CombatResult:
        """Resolve combat through intimidation (no actual damage).

        No physical damage occurs, but defender loses trust and gains grievance.

        Args:
            attacker: The intimidating agent.
            defender: The intimidated agent.

        Returns:
            CombatResult with INTIMIDATION outcome.
        """
        # Defender is intimidated, loses trust
        defender.modify_trust(attacker.id, TRUST_LOSS_ATTACK * 0.3)
        defender.add_grievance(attacker.id, 15.0)
        
        return CombatResult(
            attacker_id=attacker.id,
            defender_id=defender.id,
            outcome=CombatOutcome.INTIMIDATION,
            attacker_damage=0,
            defender_damage=0,
            description=f"Agent {attacker.id} intimidated Agent {defender.id}"
        )

    def _resolve_retreat(
        self,
        attacker: Agent,
        defender: Agent
    ) -> CombatResult:
        """Resolve combat where defender retreats.

        Defender spends energy to retreat, avoiding damage but losing some trust.

        Args:
            attacker: The attacking agent.
            defender: The retreating agent.

        Returns:
            CombatResult with RETREAT outcome.
        """
        defender.spend_energy(RETREAT_ENERGY_COST)
        
        # Minimal trust loss for retreat
        defender.modify_trust(attacker.id, TRUST_LOSS_ATTACK * 0.2)
        defender.add_grievance(attacker.id, 10.0)
        
        return CombatResult(
            attacker_id=attacker.id,
            defender_id=defender.id,
            outcome=CombatOutcome.RETREAT,
            attacker_damage=0,
            defender_damage=0,
            description=f"Agent {defender.id} retreated from Agent {attacker.id}"
        )
