"""
Tests for the simulation engine.
"""

import pytest
import random

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from microsociety.simulation import Simulation, SimulationConfig
from microsociety.constants import AgentRole


class TestSimulationConfig:
    """Tests for SimulationConfig dataclass."""

    def test_config_defaults(self):
        """Test configuration with default values.

        Verifies that SimulationConfig initializes with positive default
        values for width, height, num_agents, tick_delay, and None for seed.
        """
        config = SimulationConfig()
        
        assert config.width > 0
        assert config.height > 0
        assert config.num_agents > 0
        assert config.seed is None
        assert config.tick_delay > 0

    def test_config_custom_values(self):
        """Test configuration with custom values.

        Verifies that SimulationConfig correctly stores custom values
        for all configuration parameters including width, height,
        num_agents, seed, tick_delay, and max_ticks.
        """
        config = SimulationConfig(
            width=30,
            height=20,
            num_agents=15,
            seed=42,
            tick_delay=0.1,
            max_ticks=100
        )
        
        assert config.width == 30
        assert config.height == 20
        assert config.num_agents == 15
        assert config.seed == 42
        assert config.max_ticks == 100


class TestSimulationCreation:
    """Tests for simulation initialization."""

    def test_simulation_creation(self):
        """Test creating a simulation.

        Verifies that a new Simulation instance is properly initialized
        with tick at 0, not running, and not paused.
        """
        config = SimulationConfig(seed=42)
        sim = Simulation(config)
        
        assert sim is not None
        assert sim.tick == 0
        assert not sim.is_running
        assert not sim.is_paused

    def test_simulation_world_created(self):
        """Test that simulation creates a world.

        Verifies that the Simulation creates a World instance with
        the correct dimensions as specified in the configuration.
        """
        config = SimulationConfig(width=20, height=15)
        sim = Simulation(config)
        
        assert sim.world is not None
        assert sim.world.width == 20
        assert sim.world.height == 15

    def test_simulation_event_logger_created(self):
        """Test that simulation creates an event logger.

        Verifies that a Simulation instance has an event_logger
        attribute that is not None.
        """
        config = SimulationConfig()
        sim = Simulation(config)
        
        assert sim.event_logger is not None


class TestSimulationInitialization:
    """Tests for simulation initialization phase."""

    def test_initialize_spawns_agents(self):
        """Test that initialization spawns agents.

        Verifies that calling initialize() spawns the correct number
        of agents as specified in the configuration.
        """
        config = SimulationConfig(num_agents=8, seed=42)
        sim = Simulation(config)
        
        sim.initialize()
        
        assert len(sim.world.agents) == 8

    def test_initialize_balanced_roles(self):
        """Test that agents are spawned with balanced roles.

        Verifies that agents are evenly distributed across all four
        roles: FARMER, TRADER, WARRIOR, and LEADER.
        """
        config = SimulationConfig(num_agents=8, seed=42)
        sim = Simulation(config)
        
        sim.initialize()
        
        roles = [a.role for a in sim.world.agents.values()]
        
        # Should have 2 of each role
        assert roles.count(AgentRole.FARMER) == 2
        assert roles.count(AgentRole.TRADER) == 2
        assert roles.count(AgentRole.WARRIOR) == 2
        assert roles.count(AgentRole.LEADER) == 2

    def test_initialize_logs_spawn_events(self):
        """Test that initialization logs spawn events.

        Verifies that an AGENT_SPAWN event is logged for each agent
        created during initialization.
        """
        config = SimulationConfig(num_agents=4, seed=42)
        sim = Simulation(config)
        
        sim.initialize()
        
        from microsociety.systems.events import EventType
        spawn_events = sim.event_logger.get_events_by_type(EventType.AGENT_SPAWN)
        
        assert len(spawn_events) == 4


class TestSimulationStep:
    """Tests for simulation stepping."""

    def setup_method(self):
        """Set up test fixtures.

        Creates a standard simulation configuration with a 10x10 world,
        4 agents, and seed 42, then initializes the simulation.
        """
        self.config = SimulationConfig(
            width=10,
            height=10,
            num_agents=4,
            seed=42
        )
        self.sim = Simulation(self.config)
        self.sim.initialize()

    def test_step_increments_tick(self):
        """Test that stepping increments the tick counter.

        Verifies that calling step() increases the tick counter by 1.
        """
        initial_tick = self.sim.tick
        
        self.sim.step()
        
        assert self.sim.tick == initial_tick + 1

    def test_step_returns_continue_status(self):
        """Test that step returns whether to continue.

        Verifies that the step() method returns a boolean indicating
        whether the simulation should continue running.
        """
        result = self.sim.step()
        
        assert isinstance(result, bool)

    def test_step_logs_tick_events(self):
        """Test that stepping logs tick start/end events.

        Verifies that each step() call logs both TICK_START and
        TICK_END events.
        """
        self.sim.step()
        
        from microsociety.systems.events import EventType
        tick_events = self.sim.event_logger.get_events_for_tick(1)
        
        tick_starts = [e for e in tick_events if e.event_type == EventType.TICK_START]
        tick_ends = [e for e in tick_events if e.event_type == EventType.TICK_END]
        
        assert len(tick_starts) == 1
        assert len(tick_ends) == 1

    def test_step_stops_when_population_extinct(self):
        """Test that simulation stops when all agents die.

        Verifies that step() returns False when only one agent
        remains alive, triggering the end condition.
        """
        # Kill all but one agent
        agents = list(self.sim.world.agents.values())
        for agent in agents[:-1]:
            agent.is_alive = False
        
        result = self.sim.step()
        
        assert result is False

    def test_step_stops_at_max_ticks(self):
        """Test that simulation stops at max ticks.

        Verifies that step() returns False when the simulation
        reaches the configured max_ticks limit.
        """
        config = SimulationConfig(num_agents=4, seed=42, max_ticks=5)
        sim = Simulation(config)
        sim.initialize()
        
        for _ in range(5):
            result = sim.step()
        
        assert result is False


class TestSimulationHeadless:
    """Tests for headless simulation mode."""

    def test_run_headless(self):
        """Test running simulation in headless mode.

        Verifies that run_headless() executes the specified number
        of ticks without any display output.
        """
        config = SimulationConfig(num_agents=4, seed=42)
        sim = Simulation(config)
        sim.initialize()
        
        sim.run_headless(10)
        
        assert sim.tick == 10

    def test_run_headless_stops_early(self):
        """Test that headless run can stop early.

        Verifies that run_headless() stops before the requested
        number of ticks if an end condition is met.
        """
        config = SimulationConfig(num_agents=2, seed=42)
        sim = Simulation(config)
        sim.initialize()
        
        # Kill one agent to trigger end condition
        agents = list(sim.world.agents.values())
        agents[0].is_alive = False
        
        sim.run_headless(100)
        
        # Should stop before 100 ticks
        assert sim.tick < 100


class TestSimulationControls:
    """Tests for simulation control methods."""

    def setup_method(self):
        """Set up test fixtures.

        Creates a simulation with 4 agents and seed 42, then
        initializes it for testing control methods.
        """
        self.config = SimulationConfig(num_agents=4, seed=42)
        self.sim = Simulation(self.config)
        self.sim.initialize()

    def test_pause(self):
        """Test pausing the simulation.

        Verifies that calling pause() sets is_paused to True.
        """
        self.sim.pause()
        
        assert self.sim.is_paused

    def test_resume(self):
        """Test resuming the simulation.

        Verifies that calling resume() sets is_paused to False
        after the simulation has been paused.
        """
        self.sim.pause()
        self.sim.resume()
        
        assert not self.sim.is_paused

    def test_toggle_pause(self):
        """Test toggling pause state.

        Verifies that toggle_pause() alternates between paused
        and unpaused states.
        """
        assert not self.sim.is_paused
        
        self.sim.toggle_pause()
        assert self.sim.is_paused
        
        self.sim.toggle_pause()
        assert not self.sim.is_paused

    def test_stop(self):
        """Test stopping the simulation.

        Verifies that calling stop() sets is_running to False.
        """
        self.sim._running = True
        
        self.sim.stop()
        
        assert not self.sim.is_running

    def test_set_speed(self):
        """Test setting simulation speed.

        Verifies that set_speed() correctly updates the _speed attribute.
        """
        self.sim.set_speed(2.0)
        
        assert self.sim._speed == 2.0

    def test_set_speed_clamped(self):
        """Test that speed is clamped to valid range.

        Verifies that set_speed() clamps values to the valid range
        of 0.1 to 10.0.
        """
        self.sim.set_speed(0.01)  # Too slow
        assert self.sim._speed >= 0.1
        
        self.sim.set_speed(100.0)  # Too fast
        assert self.sim._speed <= 10.0

    def test_adjust_speed(self):
        """Test adjusting speed by delta.

        Verifies that adjust_speed() adds the given delta to the
        current speed value.
        """
        initial = self.sim._speed
        
        self.sim.adjust_speed(0.5)
        
        assert self.sim._speed == initial + 0.5


class TestSimulationSummary:
    """Tests for simulation summary."""

    def test_get_summary(self):
        """Test getting simulation summary.

        Verifies that get_summary() returns a dictionary containing
        tick count, living/dead agents, alliances, events, and config.
        """
        config = SimulationConfig(
            width=20,
            height=15,
            num_agents=8,
            seed=42
        )
        sim = Simulation(config)
        sim.initialize()
        sim.run_headless(5)
        
        summary = sim.get_summary()
        
        assert 'tick' in summary
        assert summary['tick'] == 5
        assert 'living_agents' in summary
        assert 'dead_agents' in summary
        assert 'alliances' in summary
        assert 'events' in summary
        assert 'config' in summary
        assert summary['config']['seed'] == 42


class TestSimulationDeterminism:
    """Tests for simulation determinism."""

    def test_same_seed_same_results(self):
        """Test that same seed produces same results.

        Verifies that running two simulations with identical seeds
        produces identical agent positions, energy, and resources.
        """
        # First run
        config1 = SimulationConfig(num_agents=4, seed=42)
        sim1 = Simulation(config1)
        sim1.initialize()
        sim1.run_headless(10)
        
        positions1 = [
            (a.id, a.x, a.y, a.energy, a.resources)
            for a in sorted(sim1.world.agents.values(), key=lambda x: x.id)
            if a.is_alive
        ]
        
        # Second run with same seed
        config2 = SimulationConfig(num_agents=4, seed=42)
        sim2 = Simulation(config2)
        sim2.initialize()
        sim2.run_headless(10)
        
        positions2 = [
            (a.id, a.x, a.y, a.energy, a.resources)
            for a in sorted(sim2.world.agents.values(), key=lambda x: x.id)
            if a.is_alive
        ]
        
        assert positions1 == positions2

    def test_different_seed_different_results(self):
        """Test that different seeds produce different results.

        Verifies that running simulations with different seeds
        produces different agent positions.
        """
        # First run
        config1 = SimulationConfig(num_agents=4, seed=42)
        sim1 = Simulation(config1)
        sim1.initialize()
        sim1.run_headless(10)
        
        positions1 = [
            (a.x, a.y)
            for a in sim1.world.agents.values()
        ]
        
        # Second run with different seed
        config2 = SimulationConfig(num_agents=4, seed=123)
        sim2 = Simulation(config2)
        sim2.initialize()
        sim2.run_headless(10)
        
        positions2 = [
            (a.x, a.y)
            for a in sim2.world.agents.values()
        ]
        
        # Should be different (very unlikely to be same)
        assert positions1 != positions2
