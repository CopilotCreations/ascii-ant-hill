"""
Tests for role-specific agent behaviors.
"""

import pytest
import random

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from microsociety.agents.base import Agent
from microsociety.agents.farmer import FarmerBehavior
from microsociety.agents.trader import TraderBehavior
from microsociety.agents.warrior import WarriorBehavior
from microsociety.agents.leader import LeaderBehavior
from microsociety.world import World
from microsociety.constants import (
    ActionType,
    AgentRole,
    MessageType,
    ALLIANCE_TRUST_THRESHOLD,
)
from microsociety.messages import Message


class TestFarmerBehavior:
    """Tests for farmer behavior module."""

    def setup_method(self):
        """Set up test fixtures.

        Creates a 20x20 world and initializes a seeded random number
        generator for reproducible tests.
        """
        self.world = World(width=20, height=20)
        self.rng = random.Random(42)
        self.world.set_rng(self.rng)

    def test_farmer_gathers_when_low_resources(self):
        """Test that farmers prioritize gathering when resources are low.

        Verifies that a farmer with low resources (20) will choose the
        GATHER action when deciding what to do.
        """
        farmer = self.world.spawn_agent(AgentRole.FARMER, 10, 10)
        farmer.set_rng(self.rng)
        farmer.resources = 20
        
        action, params = FarmerBehavior.decide_action(farmer, self.world)
        
        assert action == ActionType.GATHER

    def test_farmer_flees_from_warriors(self):
        """Test that farmers flee from threatening warriors.

        Verifies that a farmer will attempt to move away or gather when
        a hostile warrior with grievances is nearby.
        """
        farmer = self.world.spawn_agent(AgentRole.FARMER, 10, 10)
        farmer.set_rng(self.rng)
        farmer.resources = 100  # Not low
        
        warrior = self.world.spawn_agent(AgentRole.WARRIOR, 11, 10)
        warrior.add_grievance(farmer.id, 50)  # Warrior is hostile
        
        action, params = FarmerBehavior.decide_action(farmer, self.world)
        
        # Should try to move away
        assert action == ActionType.MOVE or action == ActionType.GATHER

    def test_farmer_trades_when_resources_high(self):
        """Test that farmers offer trades when resources are high.

        Verifies that a farmer with high resources (150) and a nearby
        trusted trader will attempt to communicate, gather, or move.
        """
        farmer = self.world.spawn_agent(AgentRole.FARMER, 10, 10)
        farmer.set_rng(self.rng)
        farmer.resources = 150
        
        # Add a nearby agent to trade with
        other = self.world.spawn_agent(AgentRole.TRADER, 11, 10)
        farmer.modify_trust(other.id, 10)  # Some trust
        
        action, params = FarmerBehavior.decide_action(farmer, self.world)
        
        # Should try to communicate (trade) or gather
        assert action in (ActionType.COMMUNICATE, ActionType.GATHER, ActionType.MOVE)

    def test_farmer_process_message_trade_offer(self):
        """Test farmer processing trade offers.

        Verifies that farmers respond positively to trade offers,
        resulting in a positive trust change toward the sender.
        """
        farmer = Agent(id=1, role=AgentRole.FARMER)
        farmer.set_rng(self.rng)
        
        message = Message(
            sender_id=2,
            receiver_id=1,
            message_type=MessageType.TRADE_OFFER,
            content={'offer_amount': 20, 'request_amount': 10},
            tick=0
        )
        
        trust_change = FarmerBehavior.process_message(farmer, message, self.world)
        
        # Farmers like trade offers
        assert trust_change > 0

    def test_farmer_process_message_threat(self):
        """Test farmer processing threats.

        Verifies that farmers respond negatively to threats, resulting
        in negative trust change and increased grievance toward the sender.
        """
        farmer = Agent(id=1, role=AgentRole.FARMER)
        farmer.set_rng(self.rng)
        
        message = Message(
            sender_id=2,
            receiver_id=1,
            message_type=MessageType.THREAT,
            content={'demand': 'resources', 'consequence': 'attack'},
            tick=0
        )
        
        trust_change = FarmerBehavior.process_message(farmer, message, self.world)
        
        # Farmers are scared of threats
        assert trust_change < 0
        assert farmer.get_grievance(2) > 0


class TestTraderBehavior:
    """Tests for trader behavior module."""

    def setup_method(self):
        """Set up test fixtures.

        Creates a 20x20 world and initializes a seeded random number
        generator for reproducible tests.
        """
        self.world = World(width=20, height=20)
        self.rng = random.Random(42)
        self.world.set_rng(self.rng)

    def test_trader_initiates_trades(self):
        """Test that traders try to trade when they have resources.

        Verifies that a trader with resources (50) and a nearby farmer
        will choose an appropriate action like communicate, move, gather,
        or do nothing.
        """
        trader = self.world.spawn_agent(AgentRole.TRADER, 10, 10)
        trader.set_rng(self.rng)
        trader.resources = 50
        
        # Add nearby agent to trade with
        other = self.world.spawn_agent(AgentRole.FARMER, 11, 10)
        
        action, params = TraderBehavior.decide_action(trader, self.world)
        
        # Trader should communicate or move
        assert action in (
            ActionType.COMMUNICATE, ActionType.MOVE,
            ActionType.GATHER, ActionType.DO_NOTHING
        )

    def test_trader_spreads_rumors(self):
        """Test that traders spread rumors.

        Verifies that traders with low resources and multiple nearby
        agents may choose to spread rumors as part of their behavior.
        """
        trader = self.world.spawn_agent(AgentRole.TRADER, 10, 10)
        trader.set_rng(self.rng)
        trader.resources = 10  # Low resources
        
        # Add multiple agents for rumors
        agent1 = self.world.spawn_agent(AgentRole.FARMER, 11, 10)
        agent2 = self.world.spawn_agent(AgentRole.WARRIOR, 12, 10)
        trader.modify_trust(agent1.id, 30)
        
        # The trader might spread rumors
        action, params = TraderBehavior.decide_action(trader, self.world)
        
        # Could be communication or other action
        assert action is not None

    def test_trader_process_message_rumor(self):
        """Test trader processing rumors.

        Verifies that traders who trust the sender will partially believe
        negative rumors, resulting in reduced trust toward the rumor subject.
        """
        trader = Agent(id=1, role=AgentRole.TRADER)
        trader.set_rng(self.rng)
        trader.modify_trust(2, 30)  # Trust the sender
        
        message = Message(
            sender_id=2,
            receiver_id=1,
            message_type=MessageType.RUMOR,
            content={
                'subject_id': 3,
                'rumor_type': 'negative',
                'trust_modifier': -10.0
            },
            tick=0
        )
        
        TraderBehavior.process_message(trader, message, self.world)
        
        # Trader should partially believe the rumor
        assert trader.get_trust(3) < 0

    def test_trader_flees_from_warriors(self):
        """Test that traders flee from warriors.

        Verifies that traders will choose safe actions like move, gather,
        or do nothing when a warrior is nearby.
        """
        trader = self.world.spawn_agent(AgentRole.TRADER, 10, 10)
        trader.set_rng(self.rng)
        
        warrior = self.world.spawn_agent(AgentRole.WARRIOR, 11, 10)
        
        action, params = TraderBehavior.decide_action(trader, self.world)
        
        # Should move or do something safe
        assert action in (ActionType.MOVE, ActionType.GATHER, ActionType.DO_NOTHING)


class TestWarriorBehavior:
    """Tests for warrior behavior module."""

    def setup_method(self):
        """Set up test fixtures.

        Creates a 20x20 world and initializes a seeded random number
        generator for reproducible tests.
        """
        self.world = World(width=20, height=20)
        self.rng = random.Random(42)
        self.world.set_rng(self.rng)

    def test_warrior_attacks_enemies(self):
        """Test that warriors attack nearby enemies with grievances.

        Verifies that a warrior will attack a nearby farmer when the
        warrior has a high grievance (60) against that farmer.
        """
        warrior = self.world.spawn_agent(AgentRole.WARRIOR, 10, 10)
        warrior.set_rng(self.rng)
        
        enemy = self.world.spawn_agent(AgentRole.FARMER, 11, 10)
        warrior.add_grievance(enemy.id, 60)  # High grievance
        
        action, params = WarriorBehavior.decide_action(warrior, self.world)
        
        assert action == ActionType.ATTACK
        assert params['target_id'] == enemy.id

    def test_warrior_moves_toward_enemies(self):
        """Test that warriors move toward distant enemies.

        Verifies that a warrior will move toward, communicate with, or
        gather when an enemy with high grievance is too far to attack.
        """
        warrior = self.world.spawn_agent(AgentRole.WARRIOR, 10, 10)
        warrior.set_rng(self.rng)
        
        # Far away enemy
        enemy = self.world.spawn_agent(AgentRole.FARMER, 14, 10)
        warrior.add_grievance(enemy.id, 60)
        
        action, params = WarriorBehavior.decide_action(warrior, self.world)
        
        # Should move toward enemy or do something
        assert action in (ActionType.MOVE, ActionType.COMMUNICATE, ActionType.GATHER)

    def test_warrior_threatens_weak_agents(self):
        """Test that warriors threaten weak non-allied agents.

        Verifies that when a warrior communicates with a weak agent
        (low energy), the message type will be a threat.
        """
        warrior = self.world.spawn_agent(AgentRole.WARRIOR, 10, 10)
        warrior.set_rng(self.rng)
        
        weak = self.world.spawn_agent(AgentRole.FARMER, 12, 10)
        weak.energy = 20  # Weak
        
        action, params = WarriorBehavior.decide_action(warrior, self.world)
        
        # Could threaten or do other action
        if action == ActionType.COMMUNICATE:
            assert params['message_type'] == MessageType.THREAT

    def test_warrior_process_message_threat(self):
        """Test warrior processing threats counter-aggressively.

        Verifies that warriors respond negatively to threats with
        decreased trust and increased grievance toward the sender.
        """
        warrior = Agent(id=1, role=AgentRole.WARRIOR)
        warrior.set_rng(self.rng)
        
        message = Message(
            sender_id=2,
            receiver_id=1,
            message_type=MessageType.THREAT,
            content={'demand': 'territory', 'consequence': 'attack'},
            tick=0
        )
        
        trust_change = WarriorBehavior.process_message(warrior, message, self.world)
        
        # Warriors don't like being threatened
        assert trust_change < 0
        assert warrior.get_grievance(2) > 0

    def test_warrior_attack_bonus(self):
        """Test that warriors have attack bonus.

        Verifies that the WarriorBehavior.get_attack_bonus() method
        returns a positive value.
        """
        bonus = WarriorBehavior.get_attack_bonus()
        
        assert bonus > 0


class TestLeaderBehavior:
    """Tests for leader behavior module."""

    def setup_method(self):
        """Set up test fixtures.

        Creates a 20x20 world and initializes a seeded random number
        generator for reproducible tests.
        """
        self.world = World(width=20, height=20)
        self.rng = random.Random(42)
        self.world.set_rng(self.rng)

    def test_leader_forms_alliances(self):
        """Test that leaders try to form alliances.

        Verifies that a leader will send alliance invites when
        communicating with a nearby agent that meets the trust threshold.
        """
        leader = self.world.spawn_agent(AgentRole.LEADER, 10, 10)
        leader.set_rng(self.rng)
        
        # Trusted agent nearby
        other = self.world.spawn_agent(AgentRole.WARRIOR, 11, 10)
        leader.modify_trust(other.id, ALLIANCE_TRUST_THRESHOLD)
        
        action, params = LeaderBehavior.decide_action(leader, self.world)
        
        # Should try to communicate (alliance invite)
        if action == ActionType.COMMUNICATE:
            assert params['message_type'] == MessageType.ALLIANCE_INVITE

    def test_leader_coordinates_allies(self):
        """Test that leaders coordinate their allies.

        Verifies that a leader takes action when allied agents are in
        danger (low energy) and other allies are available to help.
        """
        leader = self.world.spawn_agent(AgentRole.LEADER, 10, 10)
        leader.set_rng(self.rng)
        
        ally = self.world.spawn_agent(AgentRole.FARMER, 11, 10)
        ally.energy = 20  # Ally in danger
        
        leader.alliances.add(ally.id)
        ally.alliances.add(leader.id)
        
        # Add another ally to coordinate with
        ally2 = self.world.spawn_agent(AgentRole.WARRIOR, 12, 10)
        leader.alliances.add(ally2.id)
        ally2.alliances.add(leader.id)
        
        action, params = LeaderBehavior.decide_action(leader, self.world)
        
        # Could coordinate or take other action
        assert action is not None

    def test_leader_spreads_positive_rumors_about_allies(self):
        """Test that leaders spread positive rumors about allies.

        Verifies that when a leader spreads rumors, they are positive
        rumors about their allied agents.
        """
        leader = self.world.spawn_agent(AgentRole.LEADER, 10, 10)
        leader.set_rng(self.rng)
        
        ally = self.world.spawn_agent(AgentRole.FARMER, 11, 10)
        leader.alliances.add(ally.id)
        
        non_ally = self.world.spawn_agent(AgentRole.TRADER, 12, 10)
        
        action, params = LeaderBehavior.decide_action(leader, self.world)
        
        # Could spread rumor or take other action
        if action == ActionType.COMMUNICATE:
            if params.get('message_type') == MessageType.RUMOR:
                assert params['rumor_type'] == 'positive'

    def test_leader_process_message_alliance_invite(self):
        """Test leader processing alliance invites.

        Verifies that leaders respond positively to alliance invites and
        auto-accept alliances when trust is above the threshold.
        """
        leader = Agent(id=1, role=AgentRole.LEADER)
        leader.set_rng(self.rng)
        leader.modify_trust(2, ALLIANCE_TRUST_THRESHOLD + 10)
        
        message = Message(
            sender_id=2,
            receiver_id=1,
            message_type=MessageType.ALLIANCE_INVITE,
            content={'alliance_name': 'The Council'},
            tick=0
        )
        
        trust_change = LeaderBehavior.process_message(leader, message, self.world)
        
        # Leaders love alliance invites
        assert trust_change > 0
        # Should auto-accept if trust is high enough
        assert leader.is_allied_with(2)

    def test_leader_skeptical_of_rumors(self):
        """Test that leaders are skeptical of rumors.

        Verifies that leaders do not fully believe negative rumors,
        applying less than the full trust modifier to the subject.
        """
        leader = Agent(id=1, role=AgentRole.LEADER)
        leader.set_rng(self.rng)
        leader.modify_trust(2, 20)  # Moderate trust in sender
        
        message = Message(
            sender_id=2,
            receiver_id=1,
            message_type=MessageType.RUMOR,
            content={
                'subject_id': 3,
                'rumor_type': 'negative',
                'trust_modifier': -20.0
            },
            tick=0
        )
        
        LeaderBehavior.process_message(leader, message, self.world)
        
        # Leaders should be skeptical (not fully believe)
        assert leader.get_trust(3) > -20.0  # Didn't believe fully


class TestDeadAgentBehavior:
    """Tests for dead agent behavior."""

    def test_dead_agent_does_nothing(self):
        """Test that dead agents always do nothing.

        Verifies that agents of all roles (farmer, trader, warrior, leader)
        return DO_NOTHING action when they are not alive.
        """
        world = World(width=10, height=10)
        rng = random.Random(42)
        
        for role, behavior in [
            (AgentRole.FARMER, FarmerBehavior),
            (AgentRole.TRADER, TraderBehavior),
            (AgentRole.WARRIOR, WarriorBehavior),
            (AgentRole.LEADER, LeaderBehavior),
        ]:
            agent = world.spawn_agent(role, 5, 5)
            agent.set_rng(rng)
            agent.is_alive = False
            
            action, params = behavior.decide_action(agent, world)
            
            assert action == ActionType.DO_NOTHING
            
            world.clear()
