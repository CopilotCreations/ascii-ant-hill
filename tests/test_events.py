"""
Tests for the event logging system.
"""

import pytest
from datetime import datetime

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from microsociety.systems.events import (
    EventLogger,
    SimulationEvent,
    EventType,
)


class TestSimulationEvent:
    """Tests for SimulationEvent dataclass."""

    def test_event_creation(self):
        """Test creating a simulation event.

        Verifies that a SimulationEvent can be created with required fields
        and that all properties are correctly set.
        """
        event = SimulationEvent(
            event_type=EventType.AGENT_SPAWN,
            tick=5,
            agent_id=1,
            description="Agent 1 spawned"
        )
        
        assert event.event_type == EventType.AGENT_SPAWN
        assert event.tick == 5
        assert event.agent_id == 1
        assert "spawned" in event.description

    def test_event_with_target(self):
        """Test creating an event with a target agent.

        Verifies that events can include an optional target_id for actions
        involving two agents like attacks.
        """
        event = SimulationEvent(
            event_type=EventType.AGENT_ATTACK,
            tick=10,
            agent_id=1,
            target_id=2,
            description="Agent 1 attacked Agent 2"
        )
        
        assert event.target_id == 2

    def test_event_with_data(self):
        """Test creating an event with additional data.

        Verifies that events can store arbitrary additional data in the
        data dictionary field.
        """
        event = SimulationEvent(
            event_type=EventType.COMBAT_RESULT,
            tick=10,
            data={'damage': 15, 'outcome': 'hit'},
            description="Combat resolved"
        )
        
        assert event.data['damage'] == 15
        assert event.data['outcome'] == 'hit'

    def test_event_timestamp(self):
        """Test that events have timestamps.

        Verifies that events are automatically assigned a datetime timestamp
        upon creation.
        """
        event = SimulationEvent(
            event_type=EventType.TICK_START,
            tick=0
        )
        
        assert isinstance(event.timestamp, datetime)

    def test_event_string_representation(self):
        """Test the string representation of events.

        Verifies that the __str__ method produces a human-readable string
        containing the tick number and description.
        """
        event = SimulationEvent(
            event_type=EventType.AGENT_MOVE,
            tick=5,
            description="Agent moved"
        )
        
        string = str(event)
        
        assert "[Tick 5]" in string
        assert "Agent moved" in string

    def test_event_to_dict(self):
        """Test converting event to dictionary.

        Verifies that the to_dict method returns a dictionary with all
        event properties properly serialized.
        """
        event = SimulationEvent(
            event_type=EventType.AGENT_DEATH,
            tick=20,
            agent_id=3,
            description="Agent 3 died"
        )
        
        data = event.to_dict()
        
        assert data['event_type'] == 'AGENT_DEATH'
        assert data['tick'] == 20
        assert data['agent_id'] == 3


class TestEventLogger:
    """Tests for EventLogger functionality."""

    def test_logger_creation(self):
        """Test creating an event logger.

        Verifies that an EventLogger can be instantiated and starts with
        an empty history.
        """
        logger = EventLogger()
        
        assert logger is not None
        assert len(logger.get_history()) == 0

    def test_log_event(self):
        """Test logging an event.

        Verifies that events can be added to the logger and appear in
        the history.
        """
        logger = EventLogger()
        event = SimulationEvent(
            event_type=EventType.SIMULATION_START,
            tick=0,
            description="Started"
        )
        
        logger.log(event)
        
        assert len(logger.get_history()) == 1

    def test_get_recent_events(self):
        """Test getting recent events.

        Verifies that get_recent_events returns only the most recent events
        up to the configured max_recent limit.
        """
        logger = EventLogger(max_recent=5)
        
        for i in range(10):
            event = SimulationEvent(
                event_type=EventType.TICK_START,
                tick=i,
                description=f"Tick {i}"
            )
            logger.log(event)
        
        recent = logger.get_recent_events()
        
        assert len(recent) == 5
        # Should be the most recent 5
        assert recent[-1].tick == 9

    def test_max_history(self):
        """Test that history respects maximum size.

        Verifies that the event history is automatically pruned to stay
        within the configured max_history limit.
        """
        logger = EventLogger(max_history=10)
        
        for i in range(20):
            event = SimulationEvent(
                event_type=EventType.TICK_START,
                tick=i,
                description=f"Tick {i}"
            )
            logger.log(event)
        
        history = logger.get_history()
        
        assert len(history) == 10


class TestTickTracking:
    """Tests for tick-related logging."""

    def test_start_tick(self):
        """Test marking tick start.

        Verifies that start_tick logs a TICK_START event with the
        correct tick number.
        """
        logger = EventLogger()
        
        logger.start_tick(1)
        
        history = logger.get_history()
        assert len(history) == 1
        assert history[0].event_type == EventType.TICK_START

    def test_end_tick(self):
        """Test marking tick end and getting tick events.

        Verifies that end_tick logs a TICK_END event and returns all
        events that occurred during that tick.
        """
        logger = EventLogger()
        
        logger.start_tick(1)
        logger.log(SimulationEvent(
            event_type=EventType.AGENT_MOVE,
            tick=1,
            description="Move"
        ))
        events = logger.end_tick(1)
        
        # Should include start, move, and end
        assert len(events) == 3


class TestSpecificEventLogging:
    """Tests for specific event type logging methods."""

    def setup_method(self):
        """Set up test fixtures.

        Initializes a fresh EventLogger instance before each test method.
        """
        self.logger = EventLogger()

    def test_log_agent_spawn(self):
        """Test logging agent spawn.

        Verifies that log_agent_spawn creates an AGENT_SPAWN event with
        the correct agent_id, role, and position data.
        """
        self.logger.log_agent_spawn(
            tick=0,
            agent_id=1,
            role="FARMER",
            position=(5, 5)
        )
        
        event = self.logger.get_history()[0]
        
        assert event.event_type == EventType.AGENT_SPAWN
        assert event.agent_id == 1
        assert event.data['role'] == "FARMER"
        assert event.data['position'] == (5, 5)

    def test_log_agent_death(self):
        """Test logging agent death.

        Verifies that log_agent_death creates an AGENT_DEATH event with
        the correct agent_id and cause of death.
        """
        self.logger.log_agent_death(
            tick=10,
            agent_id=5,
            cause="combat"
        )
        
        event = self.logger.get_history()[0]
        
        assert event.event_type == EventType.AGENT_DEATH
        assert event.agent_id == 5
        assert event.data['cause'] == "combat"

    def test_log_agent_move(self):
        """Test logging agent movement.

        Verifies that log_agent_move creates an AGENT_MOVE event with
        the correct from and to positions.
        """
        self.logger.log_agent_move(
            tick=5,
            agent_id=1,
            from_pos=(0, 0),
            to_pos=(1, 0)
        )
        
        event = self.logger.get_history()[0]
        
        assert event.event_type == EventType.AGENT_MOVE
        assert event.data['from'] == (0, 0)
        assert event.data['to'] == (1, 0)

    def test_log_agent_gather(self):
        """Test logging resource gathering.

        Verifies that log_agent_gather creates an AGENT_GATHER event with
        the correct amount of resources gathered.
        """
        self.logger.log_agent_gather(
            tick=5,
            agent_id=1,
            amount=15
        )
        
        event = self.logger.get_history()[0]
        
        assert event.event_type == EventType.AGENT_GATHER
        assert event.data['amount'] == 15

    def test_log_attack(self):
        """Test logging attack initiation.

        Verifies that log_attack creates an AGENT_ATTACK event with
        the correct attacker and defender IDs.
        """
        self.logger.log_attack(
            tick=10,
            attacker_id=1,
            defender_id=2
        )
        
        event = self.logger.get_history()[0]
        
        assert event.event_type == EventType.AGENT_ATTACK
        assert event.agent_id == 1
        assert event.target_id == 2

    def test_log_combat_result(self):
        """Test logging combat results.

        Verifies that log_combat_result creates a COMBAT_RESULT event with
        the correct outcome and damage information.
        """
        self.logger.log_combat_result(
            tick=10,
            attacker_id=1,
            defender_id=2,
            outcome="ATTACKER_WINS",
            damage={'attacker': 0, 'defender': 20}
        )
        
        event = self.logger.get_history()[0]
        
        assert event.event_type == EventType.COMBAT_RESULT
        assert event.data['outcome'] == "ATTACKER_WINS"

    def test_log_message(self):
        """Test logging message sent.

        Verifies that log_message creates a MESSAGE_SENT event with
        the correct sender, receiver, and message type.
        """
        self.logger.log_message(
            tick=5,
            sender_id=1,
            receiver_id=2,
            message_type="TRADE_OFFER"
        )
        
        event = self.logger.get_history()[0]
        
        assert event.event_type == EventType.MESSAGE_SENT
        assert event.data['message_type'] == "TRADE_OFFER"

    def test_log_alliance_formed(self):
        """Test logging alliance formation.

        Verifies that log_alliance_formed creates an ALLIANCE_FORMED event
        with the correct agent IDs and alliance name.
        """
        self.logger.log_alliance_formed(
            tick=15,
            agent1_id=1,
            agent2_id=2,
            alliance_name="The Coalition"
        )
        
        event = self.logger.get_history()[0]
        
        assert event.event_type == EventType.ALLIANCE_FORMED
        assert event.data['alliance_name'] == "The Coalition"

    def test_log_alliance_dissolved(self):
        """Test logging alliance dissolution.

        Verifies that log_alliance_dissolved creates an ALLIANCE_DISSOLVED
        event with the correct agent IDs and dissolution reason.
        """
        self.logger.log_alliance_dissolved(
            tick=20,
            agent1_id=1,
            agent2_id=2,
            reason="trust_decay"
        )
        
        event = self.logger.get_history()[0]
        
        assert event.event_type == EventType.ALLIANCE_DISSOLVED
        assert event.data['reason'] == "trust_decay"

    def test_log_starvation(self):
        """Test logging starvation damage.

        Verifies that log_starvation creates a STARVATION event with
        the correct agent_id and damage amount.
        """
        self.logger.log_starvation(
            tick=10,
            agent_id=5,
            damage=5
        )
        
        event = self.logger.get_history()[0]
        
        assert event.event_type == EventType.STARVATION
        assert event.data['damage'] == 5


class TestEventQuerying:
    """Tests for querying events."""

    def setup_method(self):
        """Set up test fixtures with various events.

        Initializes an EventLogger and populates it with a variety of
        events for testing query functionality.
        """
        self.logger = EventLogger()
        
        # Log various events
        self.logger.log_agent_spawn(0, 1, "FARMER", (0, 0))
        self.logger.log_agent_spawn(0, 2, "TRADER", (1, 1))
        self.logger.log_agent_move(1, 1, (0, 0), (0, 1))
        self.logger.log_attack(2, 1, 2)
        self.logger.log_agent_death(2, 2, "combat")

    def test_get_events_for_tick(self):
        """Test filtering events by tick.

        Verifies that get_events_for_tick returns only events that
        occurred during the specified tick number.
        """
        tick_0_events = self.logger.get_events_for_tick(0)
        
        assert len(tick_0_events) == 2
        assert all(e.tick == 0 for e in tick_0_events)

    def test_get_events_by_type(self):
        """Test filtering events by type.

        Verifies that get_events_by_type returns only events matching
        the specified EventType.
        """
        spawn_events = self.logger.get_events_by_type(EventType.AGENT_SPAWN)
        
        assert len(spawn_events) == 2
        assert all(e.event_type == EventType.AGENT_SPAWN for e in spawn_events)

    def test_get_events_for_agent(self):
        """Test filtering events by agent involvement.

        Verifies that get_events_for_agent returns all events where the
        specified agent is either the primary agent or target.
        """
        agent_1_events = self.logger.get_events_for_agent(1)
        
        # Agent 1: spawn, move, attack
        assert len(agent_1_events) == 3

    def test_clear_events(self):
        """Test clearing all logged events.

        Verifies that clear removes all events from both the history
        and recent events collections.
        """
        self.logger.clear()
        
        assert len(self.logger.get_history()) == 0
        assert len(self.logger.get_recent_events()) == 0
