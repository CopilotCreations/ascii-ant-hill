"""
Tests for the Agent base class and agent functionality.
"""

import pytest
import random
from collections import deque

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from microsociety.agents.base import Agent
from microsociety.constants import (
    ActionType,
    AgentRole,
    ALLIANCE_TRUST_THRESHOLD,
    INITIAL_ENERGY,
    INITIAL_RESOURCES,
    INITIAL_TRUST,
    MAX_ENERGY,
    MAX_RESOURCES,
    MAX_TRUST,
    MIN_TRUST,
)
from microsociety.messages import Message, MessageType


class TestAgentCreation:
    """Tests for agent initialization."""

    def test_agent_creation_with_defaults(self):
        """Test creating an agent with default values.

        Verifies that a newly created agent has the expected default values
        for energy, resources, alive status, and empty trust/alliance maps.
        """
        agent = Agent(id=1, role=AgentRole.FARMER)
        
        assert agent.id == 1
        assert agent.role == AgentRole.FARMER
        assert agent.energy == INITIAL_ENERGY
        assert agent.resources == INITIAL_RESOURCES
        assert agent.is_alive is True
        assert len(agent.trust_map) == 0
        assert len(agent.alliances) == 0
        assert len(agent.grievances) == 0

    def test_agent_creation_with_custom_values(self):
        """Test creating an agent with custom values.

        Verifies that custom initialization parameters are properly stored
        including position, energy, and resources.
        """
        agent = Agent(
            id=5,
            role=AgentRole.WARRIOR,
            x=10,
            y=20,
            energy=50,
            resources=75
        )
        
        assert agent.id == 5
        assert agent.role == AgentRole.WARRIOR
        assert agent.x == 10
        assert agent.y == 20
        assert agent.energy == 50
        assert agent.resources == 75

    def test_agent_position_property(self):
        """Test the position property getter and setter.

        Verifies that the position tuple property correctly reads and writes
        the agent's x and y coordinates.
        """
        agent = Agent(id=1, role=AgentRole.TRADER, x=5, y=10)
        
        assert agent.position == (5, 10)
        
        agent.position = (15, 20)
        assert agent.x == 15
        assert agent.y == 20

    def test_agent_symbol(self):
        """Test getting the ASCII symbol for each role.

        Verifies that each agent role returns the correct ASCII character
        representation: F for Farmer, T for Trader, W for Warrior, L for Leader.
        """
        farmer = Agent(id=1, role=AgentRole.FARMER)
        trader = Agent(id=2, role=AgentRole.TRADER)
        warrior = Agent(id=3, role=AgentRole.WARRIOR)
        leader = Agent(id=4, role=AgentRole.LEADER)
        
        assert farmer.get_symbol() == 'F'
        assert trader.get_symbol() == 'T'
        assert warrior.get_symbol() == 'W'
        assert leader.get_symbol() == 'L'

    def test_dead_agent_symbol(self):
        """Test that dead agents display X.

        Verifies that regardless of role, a dead agent displays 'X' as its symbol.
        """
        agent = Agent(id=1, role=AgentRole.FARMER)
        agent.is_alive = False
        
        assert agent.get_symbol() == 'X'


class TestTrustManagement:
    """Tests for trust system functionality."""

    def test_initial_trust(self):
        """Test that unknown agents have initial trust.

        Verifies that querying trust for an unknown agent returns the
        INITIAL_TRUST constant value.
        """
        agent = Agent(id=1, role=AgentRole.TRADER)
        
        assert agent.get_trust(999) == INITIAL_TRUST

    def test_modify_trust_positive(self):
        """Test increasing trust.

        Verifies that trust can be increased and the new value is stored correctly.
        """
        agent = Agent(id=1, role=AgentRole.TRADER)
        
        new_trust = agent.modify_trust(2, 30.0)
        
        assert new_trust == 30.0
        assert agent.get_trust(2) == 30.0

    def test_modify_trust_negative(self):
        """Test decreasing trust.

        Verifies that trust can be decreased by applying a negative delta.
        """
        agent = Agent(id=1, role=AgentRole.TRADER)
        agent.modify_trust(2, 50.0)
        
        new_trust = agent.modify_trust(2, -30.0)
        
        assert new_trust == 20.0

    def test_trust_capped_at_max(self):
        """Test that trust is capped at maximum.

        Verifies that trust values cannot exceed MAX_TRUST even when
        a larger delta is applied.
        """
        agent = Agent(id=1, role=AgentRole.TRADER)
        
        new_trust = agent.modify_trust(2, MAX_TRUST + 50)
        
        assert new_trust == MAX_TRUST

    def test_trust_capped_at_min(self):
        """Test that trust is capped at minimum.

        Verifies that trust values cannot go below MIN_TRUST even when
        a larger negative delta is applied.
        """
        agent = Agent(id=1, role=AgentRole.TRADER)
        
        new_trust = agent.modify_trust(2, MIN_TRUST - 50)
        
        assert new_trust == MIN_TRUST

    def test_trust_decay(self):
        """Test that trust decays over time.

        Verifies that positive trust decreases and negative trust increases
        (moves toward zero) when decay is applied.
        """
        agent = Agent(id=1, role=AgentRole.TRADER)
        agent.modify_trust(2, 50.0)
        agent.modify_trust(3, -50.0)
        
        agent.decay_trust()
        
        # Positive trust should decrease
        assert agent.get_trust(2) < 50.0
        # Negative trust should increase (toward zero)
        assert agent.get_trust(3) > -50.0


class TestGrievanceManagement:
    """Tests for grievance system functionality."""

    def test_initial_grievance(self):
        """Test that unknown agents have no grievance.

        Verifies that querying grievance for an unknown agent returns zero.
        """
        agent = Agent(id=1, role=AgentRole.WARRIOR)
        
        assert agent.get_grievance(999) == 0.0

    def test_add_grievance(self):
        """Test adding grievance against an agent.

        Verifies that grievance can be added and stored correctly.
        """
        agent = Agent(id=1, role=AgentRole.WARRIOR)
        
        new_grievance = agent.add_grievance(2, 30.0)
        
        assert new_grievance == 30.0
        assert agent.get_grievance(2) == 30.0

    def test_grievance_accumulates(self):
        """Test that grievance accumulates.

        Verifies that multiple grievance additions are summed together.
        """
        agent = Agent(id=1, role=AgentRole.WARRIOR)
        agent.add_grievance(2, 20.0)
        agent.add_grievance(2, 15.0)
        
        assert agent.get_grievance(2) == 35.0

    def test_grievance_decay(self):
        """Test that grievances decay over time.

        Verifies that grievance values decrease when decay is applied.
        """
        agent = Agent(id=1, role=AgentRole.WARRIOR)
        agent.add_grievance(2, 50.0)
        
        agent.decay_grievances()
        
        assert agent.get_grievance(2) < 50.0

    def test_grievance_removed_at_zero(self):
        """Test that grievances are removed when they reach zero.

        Verifies that grievance entries are cleaned up from the dictionary
        when they decay to zero or below.
        """
        agent = Agent(id=1, role=AgentRole.WARRIOR)
        agent.add_grievance(2, 0.1)
        
        # Decay should remove it
        agent.decay_grievances()
        
        assert 2 not in agent.grievances


class TestAllianceManagement:
    """Tests for alliance system functionality."""

    def test_not_initially_allied(self):
        """Test that agents are not allied by default.

        Verifies that a new agent has no alliances.
        """
        agent = Agent(id=1, role=AgentRole.LEADER)
        
        assert not agent.is_allied_with(2)

    def test_cannot_form_alliance_without_trust(self):
        """Test that alliance formation requires trust threshold.

        Verifies that agents cannot form alliances without meeting the
        required trust threshold.
        """
        agent = Agent(id=1, role=AgentRole.LEADER)
        
        assert not agent.can_form_alliance(2)
        assert not agent.form_alliance(2)

    def test_form_alliance_with_trust(self):
        """Test forming an alliance with sufficient trust.

        Verifies that an alliance can be formed when trust exceeds
        the ALLIANCE_TRUST_THRESHOLD.
        """
        agent = Agent(id=1, role=AgentRole.LEADER)
        agent.modify_trust(2, ALLIANCE_TRUST_THRESHOLD + 10)
        
        assert agent.can_form_alliance(2)
        assert agent.form_alliance(2)
        assert agent.is_allied_with(2)

    def test_dissolve_alliance(self):
        """Test dissolving an alliance.

        Verifies that an existing alliance can be dissolved and the agents
        are no longer allied afterward.
        """
        agent = Agent(id=1, role=AgentRole.LEADER)
        agent.modify_trust(2, ALLIANCE_TRUST_THRESHOLD + 10)
        agent.form_alliance(2)
        
        assert agent.dissolve_alliance(2)
        assert not agent.is_allied_with(2)

    def test_dissolve_nonexistent_alliance(self):
        """Test dissolving an alliance that doesn't exist.

        Verifies that attempting to dissolve a non-existent alliance
        returns False.
        """
        agent = Agent(id=1, role=AgentRole.LEADER)
        
        assert not agent.dissolve_alliance(2)

    def test_check_alliance_status(self):
        """Test automatic alliance dissolution on low trust.

        Verifies that alliances are automatically dissolved when trust
        falls below the dissolution threshold.
        """
        agent = Agent(id=1, role=AgentRole.LEADER)
        agent.modify_trust(2, ALLIANCE_TRUST_THRESHOLD + 10)
        agent.form_alliance(2)
        
        # Drop trust below dissolve threshold (20)
        # Current trust after form_alliance: 60 + 20 = 80
        # Need to drop below 20, so -70 or more
        agent.modify_trust(2, -70.0)
        
        dissolved = agent.check_alliance_status()
        
        assert 2 in dissolved
        assert not agent.is_allied_with(2)


class TestMessageHandling:
    """Tests for message handling functionality."""

    def test_receive_message(self):
        """Test receiving a message.

        Verifies that a message is added to the agent's inbox when received.
        """
        agent = Agent(id=1, role=AgentRole.TRADER)
        message = Message(
            sender_id=2,
            receiver_id=1,
            message_type=MessageType.TRADE_OFFER,
            tick=0
        )
        
        assert agent.receive_message(message)
        assert len(agent.inbox) == 1

    def test_get_unread_messages(self):
        """Test getting unread messages.

        Verifies that only unread messages are returned and read messages
        are excluded.
        """
        agent = Agent(id=1, role=AgentRole.TRADER)
        msg1 = Message(sender_id=2, receiver_id=1, 
                       message_type=MessageType.TRADE_OFFER, tick=0)
        msg2 = Message(sender_id=3, receiver_id=1,
                       message_type=MessageType.HELP_REQUEST, tick=0)
        
        agent.receive_message(msg1)
        agent.receive_message(msg2)
        msg1.mark_read()
        
        unread = agent.get_unread_messages()
        
        assert len(unread) == 1
        assert unread[0].sender_id == 3

    def test_clear_read_messages(self):
        """Test clearing read messages.

        Verifies that read messages are removed from the inbox and the
        count of removed messages is returned.
        """
        agent = Agent(id=1, role=AgentRole.TRADER)
        msg1 = Message(sender_id=2, receiver_id=1,
                       message_type=MessageType.TRADE_OFFER, tick=0)
        msg2 = Message(sender_id=3, receiver_id=1,
                       message_type=MessageType.HELP_REQUEST, tick=0)
        
        agent.receive_message(msg1)
        agent.receive_message(msg2)
        msg1.mark_read()
        
        removed = agent.clear_read_messages()
        
        assert removed == 1
        assert len(agent.inbox) == 1


class TestResourceManagement:
    """Tests for energy and resource management."""

    def test_spend_energy_success(self):
        """Test spending energy when available.

        Verifies that energy is deducted and True is returned when
        sufficient energy is available.
        """
        agent = Agent(id=1, role=AgentRole.FARMER, energy=50)
        
        assert agent.spend_energy(20)
        assert agent.energy == 30

    def test_spend_energy_insufficient(self):
        """Test spending energy when insufficient.

        Verifies that energy is unchanged and False is returned when
        insufficient energy is available.
        """
        agent = Agent(id=1, role=AgentRole.FARMER, energy=10)
        
        assert not agent.spend_energy(20)
        assert agent.energy == 10  # Unchanged

    def test_gain_energy_capped(self):
        """Test that energy gain is capped at maximum.

        Verifies that energy cannot exceed MAX_ENERGY and the actual
        amount gained is returned.
        """
        agent = Agent(id=1, role=AgentRole.FARMER, energy=MAX_ENERGY - 10)
        
        actual = agent.gain_energy(50)
        
        assert actual == 10
        assert agent.energy == MAX_ENERGY

    def test_spend_resources_success(self):
        """Test spending resources when available.

        Verifies that resources are deducted and True is returned when
        sufficient resources are available.
        """
        agent = Agent(id=1, role=AgentRole.FARMER, resources=50)
        
        assert agent.spend_resources(20)
        assert agent.resources == 30

    def test_gain_resources_capped(self):
        """Test that resource gain is capped at maximum.

        Verifies that resources cannot exceed MAX_RESOURCES and the actual
        amount gained is returned.
        """
        agent = Agent(id=1, role=AgentRole.FARMER, resources=MAX_RESOURCES - 10)
        
        actual = agent.gain_resources(50)
        
        assert actual == 10
        assert agent.resources == MAX_RESOURCES

    def test_take_damage_survival(self):
        """Test taking damage and surviving.

        Verifies that the agent survives and remains alive when damage
        does not reduce energy to zero.
        """
        agent = Agent(id=1, role=AgentRole.WARRIOR, energy=50)
        
        survived = agent.take_damage(20)
        
        assert survived is True
        assert agent.is_alive is True
        assert agent.energy == 30

    def test_take_damage_death(self):
        """Test taking lethal damage.

        Verifies that the agent dies when damage reduces energy to zero
        or below.
        """
        agent = Agent(id=1, role=AgentRole.WARRIOR, energy=10)
        
        survived = agent.take_damage(20)
        
        assert survived is False
        assert agent.is_alive is False
        assert agent.energy == 0


class TestActionCosts:
    """Tests for action cost checking and payment."""

    def test_can_afford_move(self):
        """Test checking if move is affordable.

        Verifies that can_afford_action returns True when the agent has
        sufficient energy for a move action.
        """
        agent = Agent(id=1, role=AgentRole.FARMER, energy=10)
        
        assert agent.can_afford_action(ActionType.MOVE)

    def test_cannot_afford_attack(self):
        """Test checking if attack is too expensive.

        Verifies that can_afford_action returns False when the agent has
        insufficient energy for an attack action.
        """
        agent = Agent(id=1, role=AgentRole.FARMER, energy=5)
        
        assert not agent.can_afford_action(ActionType.ATTACK)

    def test_pay_action_cost(self):
        """Test paying for an action.

        Verifies that pay_action_cost deducts the appropriate energy cost
        and returns True on success.
        """
        agent = Agent(id=1, role=AgentRole.FARMER, energy=20)
        
        assert agent.pay_action_cost(ActionType.MOVE)
        assert agent.energy < 20

    def test_farmer_gather_rate(self):
        """Test that farmers have higher gather rate.

        Verifies that agents with the FARMER role have a higher resource
        gather rate than other roles.
        """
        farmer = Agent(id=1, role=AgentRole.FARMER)
        trader = Agent(id=2, role=AgentRole.TRADER)
        
        assert farmer.get_gather_rate() > trader.get_gather_rate()


class TestAgentEquality:
    """Tests for agent equality and hashing."""

    def test_agents_equal_by_id(self):
        """Test that agents are equal if they have the same ID.

        Verifies that two agents with the same ID are considered equal
        regardless of other attributes.
        """
        agent1 = Agent(id=1, role=AgentRole.FARMER)
        agent2 = Agent(id=1, role=AgentRole.WARRIOR)
        
        assert agent1 == agent2

    def test_agents_not_equal_different_id(self):
        """Test that agents with different IDs are not equal.

        Verifies that two agents with different IDs are not considered equal.
        """
        agent1 = Agent(id=1, role=AgentRole.FARMER)
        agent2 = Agent(id=2, role=AgentRole.FARMER)
        
        assert agent1 != agent2

    def test_agent_hashable(self):
        """Test that agents can be used in sets.

        Verifies that agents are hashable and can be stored in sets
        with correct uniqueness based on ID.
        """
        agent1 = Agent(id=1, role=AgentRole.FARMER)
        agent2 = Agent(id=2, role=AgentRole.FARMER)
        
        agent_set = {agent1, agent2}
        
        assert len(agent_set) == 2
