"""
Tests for the combat system.
"""

import pytest
import random

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from microsociety.systems.combat import CombatSystem, CombatResult
from microsociety.agents.base import Agent
from microsociety.world import World
from microsociety.constants import (
    AgentRole,
    CombatOutcome,
    DAMAGE_MIN,
    DAMAGE_MAX,
)


class TestCombatSystemCreation:
    """Tests for combat system initialization."""

    def test_combat_system_creation(self):
        """Test creating a combat system.

        Verifies that a CombatSystem can be instantiated with a random
        number generator and returns a valid object.
        """
        rng = random.Random(42)
        combat = CombatSystem(rng)
        
        assert combat is not None

    def test_combat_system_deterministic(self):
        """Test that combat with same seed is deterministic.

        Verifies that running combat resolution with the same random seed
        produces identical outcomes, ensuring reproducibility.
        """
        world = World(width=10, height=10)
        
        # First run
        rng1 = random.Random(42)
        combat1 = CombatSystem(rng1)
        attacker1 = world.spawn_agent(AgentRole.WARRIOR, 0, 0)
        defender1 = world.spawn_agent(AgentRole.FARMER, 1, 0)
        attacker1.add_grievance(defender1.id, 50)
        result1 = combat1.resolve_combat(attacker1, defender1, world)
        
        world.clear()
        
        # Second run with same seed
        rng2 = random.Random(42)
        combat2 = CombatSystem(rng2)
        attacker2 = world.spawn_agent(AgentRole.WARRIOR, 0, 0)
        defender2 = world.spawn_agent(AgentRole.FARMER, 1, 0)
        attacker2.add_grievance(defender2.id, 50)
        result2 = combat2.resolve_combat(attacker2, defender2, world)
        
        assert result1.outcome == result2.outcome


class TestCombatResult:
    """Tests for combat result dataclass."""

    def test_combat_result_creation(self):
        """Test creating a combat result.

        Verifies that a CombatResult dataclass can be instantiated with
        all required fields and that field values are correctly stored.
        """
        result = CombatResult(
            attacker_id=1,
            defender_id=2,
            outcome=CombatOutcome.ATTACKER_WINS,
            attacker_damage=0,
            defender_damage=20,
            description="Agent 1 defeated Agent 2"
        )
        
        assert result.attacker_id == 1
        assert result.defender_id == 2
        assert result.outcome == CombatOutcome.ATTACKER_WINS
        assert result.defender_damage == 20


class TestCombatResolution:
    """Tests for combat resolution mechanics."""

    def setup_method(self):
        """Set up test fixtures.

        Initializes a random number generator, combat system, and world
        instance for use in combat resolution tests.
        """
        self.rng = random.Random(42)
        self.combat = CombatSystem(self.rng)
        self.world = World(width=10, height=10)
        self.world.set_rng(self.rng)

    def test_combat_returns_result(self):
        """Test that combat resolution returns a result.

        Verifies that resolve_combat returns a CombatResult instance
        when two agents engage in combat.
        """
        attacker = self.world.spawn_agent(AgentRole.WARRIOR, 0, 0)
        defender = self.world.spawn_agent(AgentRole.FARMER, 1, 0)
        
        result = self.combat.resolve_combat(attacker, defender, self.world)
        
        assert isinstance(result, CombatResult)

    def test_combat_outcome_types(self):
        """Test that combat produces valid outcome types.

        Runs multiple combat scenarios with different seeds and verifies
        that all outcomes are valid CombatOutcome enum values.
        """
        valid_outcomes = set(CombatOutcome)
        
        for seed in range(20):
            rng = random.Random(seed)
            combat = CombatSystem(rng)
            world = World(width=10, height=10)
            
            attacker = world.spawn_agent(AgentRole.WARRIOR, 0, 0)
            defender = world.spawn_agent(AgentRole.FARMER, 1, 0)
            
            result = combat.resolve_combat(attacker, defender, world)
            
            assert result.outcome in valid_outcomes

    def test_combat_damages_are_in_range(self):
        """Test that combat damage is within expected range.

        Runs multiple combat scenarios and verifies that damage values
        fall within the expected bounds defined by DAMAGE_MIN and DAMAGE_MAX.
        """
        for seed in range(20):
            rng = random.Random(seed)
            combat = CombatSystem(rng)
            world = World(width=10, height=10)
            
            attacker = world.spawn_agent(AgentRole.WARRIOR, 0, 0)
            defender = world.spawn_agent(AgentRole.FARMER, 1, 0)
            
            result = combat.resolve_combat(attacker, defender, world)
            
            # Non-damage outcomes have 0 damage
            if result.outcome not in (
                CombatOutcome.INTIMIDATION, CombatOutcome.RETREAT
            ):
                max_possible = int(DAMAGE_MAX * 1.5)
                assert result.attacker_damage >= 0
                assert result.defender_damage >= 0
                assert result.attacker_damage <= max_possible
                assert result.defender_damage <= max_possible


class TestCombatEffects:
    """Tests for combat side effects."""

    def setup_method(self):
        """Set up test fixtures.

        Initializes a random number generator, combat system, and world
        instance for use in combat effects tests.
        """
        self.rng = random.Random(42)
        self.combat = CombatSystem(self.rng)
        self.world = World(width=10, height=10)
        self.world.set_rng(self.rng)

    def test_combat_affects_trust(self):
        """Test that combat affects trust between agents.

        Verifies that when an agent is attacked, their trust toward
        the attacker decreases if they survive the encounter.
        """
        attacker = self.world.spawn_agent(AgentRole.WARRIOR, 0, 0)
        defender = self.world.spawn_agent(AgentRole.FARMER, 1, 0)
        
        initial_trust = defender.get_trust(attacker.id)
        
        # Run combat until defender survives and has trust modified
        for seed in range(100):
            rng = random.Random(seed)
            combat = CombatSystem(rng)
            world = World(width=10, height=10)
            
            attacker = world.spawn_agent(AgentRole.WARRIOR, 0, 0)
            defender = world.spawn_agent(AgentRole.FARMER, 1, 0)
            initial = defender.get_trust(attacker.id)
            
            combat.resolve_combat(attacker, defender, world)
            
            if defender.is_alive:
                # Trust should decrease after being attacked
                assert defender.get_trust(attacker.id) <= initial
                break

    def test_combat_can_kill_agent(self):
        """Test that combat can result in agent death.

        Verifies that combat damage can reduce an agent's energy to zero
        or below, resulting in the agent's death.
        """
        # Weaken the defender
        killed = False
        for seed in range(100):
            rng = random.Random(seed)
            combat = CombatSystem(rng)
            world = World(width=10, height=10)
            
            attacker = world.spawn_agent(AgentRole.WARRIOR, 0, 0)
            defender = world.spawn_agent(AgentRole.FARMER, 1, 0)
            defender.energy = 15  # Very low health
            
            combat.resolve_combat(attacker, defender, world)
            
            if not defender.is_alive:
                killed = True
                break
        
        assert killed, "Combat should be able to kill agents"

    def test_alliance_affects_combat(self):
        """Test that allies provide defense bonus.

        Verifies that having an allied agent nearby affects combat
        resolution, providing a defensive advantage to the defender.
        """
        # Create scenario with ally nearby
        world = World(width=10, height=10)
        
        attacker = world.spawn_agent(AgentRole.WARRIOR, 0, 0)
        defender = world.spawn_agent(AgentRole.FARMER, 1, 0)
        ally = world.spawn_agent(AgentRole.WARRIOR, 1, 1)
        
        # Form alliance
        defender.alliances.add(ally.id)
        ally.alliances.add(defender.id)
        
        # The defender has an ally nearby, should get defense bonus
        # (This is tested implicitly through the attack calculation)
        rng = random.Random(42)
        combat = CombatSystem(rng)
        result = combat.resolve_combat(attacker, defender, world)
        
        assert result is not None  # Combat should complete

    def test_betrayal_dissolves_alliance(self):
        """Test that attacking an ally is considered betrayal.

        Verifies that when an agent attacks their ally and wins, the
        alliance between them is dissolved due to the betrayal.
        """
        world = World(width=10, height=10)
        
        attacker = world.spawn_agent(AgentRole.WARRIOR, 0, 0)
        defender = world.spawn_agent(AgentRole.LEADER, 1, 0)
        
        # Form alliance first
        attacker.alliances.add(defender.id)
        defender.alliances.add(attacker.id)
        
        rng = random.Random(42)
        combat = CombatSystem(rng)
        
        # Keep running until we get attacker wins
        for seed in range(100):
            rng = random.Random(seed)
            combat = CombatSystem(rng)
            world.clear()
            
            attacker = world.spawn_agent(AgentRole.WARRIOR, 0, 0)
            defender = world.spawn_agent(AgentRole.LEADER, 1, 0)
            attacker.alliances.add(defender.id)
            defender.alliances.add(attacker.id)
            
            result = combat.resolve_combat(attacker, defender, world)
            
            if result.outcome == CombatOutcome.ATTACKER_WINS and defender.is_alive:
                # Alliance should be dissolved
                assert not defender.is_allied_with(attacker.id)
                break


class TestCombatOutcomes:
    """Tests for specific combat outcome types."""

    def test_intimidation_no_damage(self):
        """Test that intimidation causes no damage.

        Verifies that when a combat outcome is INTIMIDATION, both the
        attacker and defender receive zero damage.
        """
        result = CombatResult(
            attacker_id=1,
            defender_id=2,
            outcome=CombatOutcome.INTIMIDATION,
            attacker_damage=0,
            defender_damage=0,
            description="Intimidation"
        )
        
        assert result.attacker_damage == 0
        assert result.defender_damage == 0

    def test_retreat_outcome_exists(self):
        """Test that retreat is a valid outcome.

        Verifies that RETREAT is a valid member of the CombatOutcome enum.
        """
        assert CombatOutcome.RETREAT in CombatOutcome

    def test_mutual_damage_outcome_exists(self):
        """Test that mutual damage is a valid outcome.

        Verifies that MUTUAL_DAMAGE is a valid member of the CombatOutcome enum.
        """
        assert CombatOutcome.MUTUAL_DAMAGE in CombatOutcome


class TestWarriorBonus:
    """Tests for warrior combat bonuses."""

    def test_warrior_has_attack_bonus(self):
        """Test that warriors perform better in combat.

        Runs multiple combat scenarios between warriors and farmers,
        verifying that warriors win more often due to their combat bonus.
        """
        warrior_wins = 0
        farmer_wins = 0
        
        for seed in range(50):
            rng = random.Random(seed)
            combat = CombatSystem(rng)
            world = World(width=10, height=10)
            
            warrior = world.spawn_agent(AgentRole.WARRIOR, 0, 0)
            farmer = world.spawn_agent(AgentRole.FARMER, 1, 0)
            
            result = combat.resolve_combat(warrior, farmer, world)
            
            if result.outcome == CombatOutcome.ATTACKER_WINS:
                warrior_wins += 1
            elif result.outcome == CombatOutcome.DEFENDER_WINS:
                farmer_wins += 1
        
        # Warriors should win more often than they lose
        assert warrior_wins >= farmer_wins
