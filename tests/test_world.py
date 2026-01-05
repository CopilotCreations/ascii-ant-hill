"""
Tests for the World grid system.
"""

import pytest
import random

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from microsociety.world import World
from microsociety.constants import AgentRole, EMPTY_CELL


class TestWorldCreation:
    """Tests for world initialization."""

    def test_world_creation_with_defaults(self):
        """Test creating a world with default values.

        Verifies that a world created without parameters has positive
        dimensions and starts with no agents.
        """
        world = World()
        
        assert world.width > 0
        assert world.height > 0
        assert len(world.agents) == 0

    def test_world_creation_with_custom_size(self):
        """Test creating a world with custom dimensions.

        Verifies that custom width and height values are properly applied
        when creating a new world.
        """
        world = World(width=30, height=20)
        
        assert world.width == 30
        assert world.height == 20

    def test_world_grid_initialized(self):
        """Test that the grid is properly initialized.

        Verifies that the internal grid has correct dimensions and all
        cells are initialized to None.
        """
        world = World(width=10, height=10)
        
        assert len(world._grid) == 10
        assert len(world._grid[0]) == 10
        assert all(cell is None for row in world._grid for cell in row)


class TestPositionValidation:
    """Tests for position validation."""

    def test_valid_position(self):
        """Test valid position within bounds.

        Verifies that positions within the grid boundaries are considered valid.
        """
        world = World(width=10, height=10)
        
        assert world.is_valid_position(0, 0)
        assert world.is_valid_position(5, 5)
        assert world.is_valid_position(9, 9)

    def test_invalid_position_negative(self):
        """Test invalid position with negative coordinates.

        Verifies that negative x or y coordinates are rejected as invalid.
        """
        world = World(width=10, height=10)
        
        assert not world.is_valid_position(-1, 0)
        assert not world.is_valid_position(0, -1)

    def test_invalid_position_out_of_bounds(self):
        """Test invalid position outside grid.

        Verifies that coordinates beyond the grid boundaries are rejected.
        """
        world = World(width=10, height=10)
        
        assert not world.is_valid_position(10, 0)
        assert not world.is_valid_position(0, 10)
        assert not world.is_valid_position(15, 15)

    def test_is_empty(self):
        """Test checking if a cell is empty.

        Verifies that is_empty returns True for unoccupied cells and False
        after an agent is spawned at that position.
        """
        world = World(width=10, height=10)
        
        assert world.is_empty(5, 5)
        
        world.spawn_agent(AgentRole.FARMER, 5, 5)
        
        assert not world.is_empty(5, 5)

    def test_is_empty_invalid_position(self):
        """Test is_empty returns False for invalid positions.

        Verifies that invalid positions (negative or out of bounds) are
        not considered empty.
        """
        world = World(width=10, height=10)
        
        assert not world.is_empty(-1, 0)
        assert not world.is_empty(100, 100)


class TestAgentSpawning:
    """Tests for agent spawning functionality."""

    def test_spawn_agent_at_position(self):
        """Test spawning an agent at a specific position.

        Verifies that an agent is created with the correct role and position,
        and is properly registered in the world's agents dictionary.
        """
        world = World(width=10, height=10)
        
        agent = world.spawn_agent(AgentRole.FARMER, 5, 5)
        
        assert agent is not None
        assert agent.x == 5
        assert agent.y == 5
        assert agent.role == AgentRole.FARMER
        assert agent.id in world.agents

    def test_spawn_agent_random_position(self):
        """Test spawning an agent at a random position.

        Verifies that when no position is specified, the agent is placed
        at a valid random location within the grid.
        """
        world = World(width=10, height=10)
        world.set_rng(random.Random(42))
        
        agent = world.spawn_agent(AgentRole.TRADER)
        
        assert agent is not None
        assert 0 <= agent.x < 10
        assert 0 <= agent.y < 10

    def test_spawn_agent_occupied_position(self):
        """Test that spawning fails if position is occupied.

        Verifies that attempting to spawn an agent at an already occupied
        cell returns None.
        """
        world = World(width=10, height=10)
        
        world.spawn_agent(AgentRole.FARMER, 5, 5)
        agent2 = world.spawn_agent(AgentRole.TRADER, 5, 5)
        
        assert agent2 is None

    def test_spawn_agent_increments_id(self):
        """Test that agent IDs are properly incremented.

        Verifies that each spawned agent receives a unique, sequentially
        incrementing ID.
        """
        world = World(width=10, height=10)
        
        agent1 = world.spawn_agent(AgentRole.FARMER, 0, 0)
        agent2 = world.spawn_agent(AgentRole.TRADER, 1, 1)
        agent3 = world.spawn_agent(AgentRole.WARRIOR, 2, 2)
        
        assert agent1.id == 1
        assert agent2.id == 2
        assert agent3.id == 3

    def test_spawn_agent_respects_max_limit(self):
        """Test that spawning respects the maximum agent limit.

        Verifies that the world enforces a maximum agent count based on
        the grid size.
        """
        world = World(width=4, height=4)  # 16 cells, max ~8 agents
        world.set_rng(random.Random(42))
        
        agents = []
        for _ in range(20):  # Try to spawn more than limit
            agent = world.spawn_agent(AgentRole.FARMER)
            if agent:
                agents.append(agent)
        
        assert len(agents) <= 8


class TestAgentRetrieval:
    """Tests for agent retrieval functions."""

    def test_get_agent_at_position(self):
        """Test retrieving an agent by position.

        Verifies that an agent can be retrieved from a specific grid position.
        """
        world = World(width=10, height=10)
        spawned = world.spawn_agent(AgentRole.FARMER, 5, 5)
        
        agent = world.get_agent_at(5, 5)
        
        assert agent is not None
        assert agent.id == spawned.id

    def test_get_agent_at_empty_position(self):
        """Test retrieving from empty position returns None.

        Verifies that querying an unoccupied cell returns None.
        """
        world = World(width=10, height=10)
        
        agent = world.get_agent_at(5, 5)
        
        assert agent is None

    def test_get_agent_at_invalid_position(self):
        """Test retrieving from invalid position returns None.

        Verifies that querying outside grid boundaries returns None.
        """
        world = World(width=10, height=10)
        
        agent = world.get_agent_at(-1, -1)
        
        assert agent is None

    def test_get_agent_by_id(self):
        """Test retrieving an agent by ID.

        Verifies that an agent can be retrieved using its unique identifier.
        """
        world = World(width=10, height=10)
        spawned = world.spawn_agent(AgentRole.FARMER, 5, 5)
        
        agent = world.get_agent_by_id(spawned.id)
        
        assert agent is not None
        assert agent.id == spawned.id

    def test_get_agent_by_invalid_id(self):
        """Test retrieving non-existent agent returns None.

        Verifies that querying a non-existent agent ID returns None.
        """
        world = World(width=10, height=10)
        
        agent = world.get_agent_by_id(999)
        
        assert agent is None


class TestAgentMovement:
    """Tests for agent movement functionality."""

    def test_move_agent_success(self):
        """Test successfully moving an agent.

        Verifies that an agent can move to an adjacent empty cell and
        the grid is updated accordingly.
        """
        world = World(width=10, height=10)
        agent = world.spawn_agent(AgentRole.FARMER, 5, 5)
        
        result = world.move_agent(agent, 1, 0)
        
        assert result is True
        assert agent.x == 6
        assert agent.y == 5
        assert world.get_agent_at(5, 5) is None
        assert world.get_agent_at(6, 5) is agent

    def test_move_agent_out_of_bounds(self):
        """Test that movement out of bounds fails.

        Verifies that an agent cannot move outside the grid boundaries
        and remains at its original position.
        """
        world = World(width=10, height=10)
        agent = world.spawn_agent(AgentRole.FARMER, 0, 0)
        
        result = world.move_agent(agent, -1, 0)
        
        assert result is False
        assert agent.x == 0
        assert agent.y == 0

    def test_move_agent_into_occupied(self):
        """Test that movement into occupied cell fails.

        Verifies that an agent cannot move into a cell occupied by another
        agent.
        """
        world = World(width=10, height=10)
        agent1 = world.spawn_agent(AgentRole.FARMER, 5, 5)
        world.spawn_agent(AgentRole.TRADER, 6, 5)
        
        result = world.move_agent(agent1, 1, 0)
        
        assert result is False
        assert agent1.x == 5


class TestAgentPlacement:
    """Tests for agent placement functionality."""

    def test_place_agent_success(self):
        """Test placing an agent at a valid position.

        Verifies that an externally created agent can be placed at an
        empty cell in the world.
        """
        world = World(width=10, height=10)
        from microsociety.agents.base import Agent
        agent = Agent(id=100, role=AgentRole.FARMER)
        
        result = world.place_agent(agent, 5, 5)
        
        assert result is True
        assert agent.x == 5
        assert agent.y == 5
        assert world.get_agent_at(5, 5) is agent

    def test_place_agent_occupied(self):
        """Test placing fails if position is occupied.

        Verifies that placing an agent at an already occupied cell fails.
        """
        world = World(width=10, height=10)
        from microsociety.agents.base import Agent
        
        world.spawn_agent(AgentRole.TRADER, 5, 5)
        agent = Agent(id=100, role=AgentRole.FARMER)
        
        result = world.place_agent(agent, 5, 5)
        
        assert result is False

    def test_place_agent_invalid_position(self):
        """Test placing fails for invalid position.

        Verifies that placing an agent at an invalid position fails.
        """
        world = World(width=10, height=10)
        from microsociety.agents.base import Agent
        agent = Agent(id=100, role=AgentRole.FARMER)
        
        result = world.place_agent(agent, -1, -1)
        
        assert result is False


class TestAgentRemoval:
    """Tests for agent removal functionality."""

    def test_remove_agent_success(self):
        """Test removing an agent from the world.

        Verifies that an agent is removed from both the grid and the
        agents dictionary.
        """
        world = World(width=10, height=10)
        agent = world.spawn_agent(AgentRole.FARMER, 5, 5)
        
        result = world.remove_agent(agent)
        
        assert result is True
        assert world.get_agent_at(5, 5) is None
        assert agent.id not in world.agents

    def test_remove_nonexistent_agent(self):
        """Test removing an agent not in the world.

        Verifies that attempting to remove an unregistered agent returns False.
        """
        world = World(width=10, height=10)
        from microsociety.agents.base import Agent
        agent = Agent(id=999, role=AgentRole.FARMER)
        
        result = world.remove_agent(agent)
        
        assert result is False


class TestSpatialQueries:
    """Tests for spatial query functions."""

    def test_get_agents_in_radius(self):
        """Test getting agents within a radius.

        Verifies that only agents within the specified radius are returned.
        """
        world = World(width=10, height=10)
        world.spawn_agent(AgentRole.FARMER, 5, 5)
        world.spawn_agent(AgentRole.TRADER, 6, 5)
        world.spawn_agent(AgentRole.WARRIOR, 8, 8)  # Far away
        
        nearby = world.get_agents_in_radius(5, 5, 2)
        
        assert len(nearby) == 2

    def test_get_agents_in_radius_empty(self):
        """Test getting agents when none nearby.

        Verifies that an empty list is returned when no agents are within
        the specified radius.
        """
        world = World(width=10, height=10)
        world.spawn_agent(AgentRole.FARMER, 0, 0)
        
        nearby = world.get_agents_in_radius(9, 9, 1)
        
        assert len(nearby) == 0

    def test_get_living_agents(self):
        """Test getting only living agents.

        Verifies that only agents with is_alive=True are returned.
        """
        world = World(width=10, height=10)
        agent1 = world.spawn_agent(AgentRole.FARMER, 0, 0)
        agent2 = world.spawn_agent(AgentRole.TRADER, 1, 1)
        agent2.is_alive = False
        
        living = world.get_living_agents()
        
        assert len(living) == 1
        assert living[0].id == agent1.id

    def test_get_dead_agents(self):
        """Test getting only dead agents.

        Verifies that only agents with is_alive=False are returned.
        """
        world = World(width=10, height=10)
        world.spawn_agent(AgentRole.FARMER, 0, 0)
        agent2 = world.spawn_agent(AgentRole.TRADER, 1, 1)
        agent2.is_alive = False
        
        dead = world.get_dead_agents()
        
        assert len(dead) == 1
        assert dead[0].id == agent2.id

    def test_get_agents_by_role(self):
        """Test filtering agents by role.

        Verifies that only agents with the specified role are returned.
        """
        world = World(width=10, height=10)
        world.spawn_agent(AgentRole.FARMER, 0, 0)
        world.spawn_agent(AgentRole.FARMER, 1, 1)
        world.spawn_agent(AgentRole.TRADER, 2, 2)
        
        farmers = world.get_agents_by_role(AgentRole.FARMER)
        
        assert len(farmers) == 2


class TestAllianceCounting:
    """Tests for alliance counting functionality."""

    def test_count_alliances_none(self):
        """Test counting alliances when there are none.

        Verifies that count_alliances returns 0 when no agents have alliances.
        """
        world = World(width=10, height=10)
        world.spawn_agent(AgentRole.FARMER, 0, 0)
        world.spawn_agent(AgentRole.TRADER, 1, 1)
        
        count = world.count_alliances()
        
        assert count == 0

    def test_count_alliances_single(self):
        """Test counting a single alliance pair.

        Verifies that a mutual alliance between two agents is counted once.
        """
        world = World(width=10, height=10)
        agent1 = world.spawn_agent(AgentRole.FARMER, 0, 0)
        agent2 = world.spawn_agent(AgentRole.TRADER, 1, 1)
        
        agent1.alliances.add(agent2.id)
        agent2.alliances.add(agent1.id)
        
        count = world.count_alliances()
        
        assert count == 1

    def test_count_alliances_multiple(self):
        """Test counting multiple alliance pairs.

        Verifies that multiple distinct alliance pairs are counted correctly.
        """
        world = World(width=10, height=10)
        agent1 = world.spawn_agent(AgentRole.FARMER, 0, 0)
        agent2 = world.spawn_agent(AgentRole.TRADER, 1, 1)
        agent3 = world.spawn_agent(AgentRole.WARRIOR, 2, 2)
        
        # Alliance: 1-2, 1-3
        agent1.alliances.add(agent2.id)
        agent2.alliances.add(agent1.id)
        agent1.alliances.add(agent3.id)
        agent3.alliances.add(agent1.id)
        
        count = world.count_alliances()
        
        assert count == 2


class TestCellSymbol:
    """Tests for cell symbol rendering."""

    def test_empty_cell_symbol(self):
        """Test that empty cells return the empty symbol.

        Verifies that unoccupied cells return the EMPTY_CELL constant.
        """
        world = World(width=10, height=10)
        
        symbol = world.get_cell_symbol(5, 5)
        
        assert symbol == EMPTY_CELL

    def test_agent_cell_symbol(self):
        """Test that cells with agents return the agent symbol.

        Verifies that occupied cells return the agent's role symbol.
        """
        world = World(width=10, height=10)
        world.spawn_agent(AgentRole.FARMER, 5, 5)
        
        symbol = world.get_cell_symbol(5, 5)
        
        assert symbol == 'F'


class TestWorldClear:
    """Tests for world clearing functionality."""

    def test_clear_world(self):
        """Test clearing all agents from the world.

        Verifies that all agents are removed and the grid is reset to empty.
        """
        world = World(width=10, height=10)
        world.spawn_agent(AgentRole.FARMER, 0, 0)
        world.spawn_agent(AgentRole.TRADER, 1, 1)
        
        world.clear()
        
        assert len(world.agents) == 0
        assert all(cell is None for row in world._grid for cell in row)


class TestWorldIteration:
    """Tests for iterating over agents in the world."""

    def test_iterate_over_agents(self):
        """Test iterating over all agents.

        Verifies that the world can be iterated to yield all agents.
        """
        world = World(width=10, height=10)
        world.spawn_agent(AgentRole.FARMER, 0, 0)
        world.spawn_agent(AgentRole.TRADER, 1, 1)
        
        agents = list(world)
        
        assert len(agents) == 2
