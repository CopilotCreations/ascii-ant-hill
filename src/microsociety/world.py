"""
World grid system for MicroSociety.

This module implements the 2D grid world where agents exist and interact.
The world manages agent positions, movement, and spatial queries.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Optional, Iterator

from .constants import (
    AgentRole,
    DEFAULT_GRID_HEIGHT,
    DEFAULT_GRID_WIDTH,
    DIRECTIONS,
    EMPTY_CELL,
    INITIAL_ENERGY,
    INITIAL_RESOURCES,
    MAX_AGENTS_PER_GRID_RATIO,
)
from .agents.base import Agent


@dataclass
class World:
    """
    The 2D grid world for the MicroSociety simulation.
    
    The world maintains a grid of cells where each cell can contain at most
    one agent. It provides spatial queries and handles agent placement and
    movement.
    
    Attributes:
        width: The horizontal size of the grid.
        height: The vertical size of the grid.
        agents: Dictionary mapping agent IDs to Agent objects.
        _grid: 2D array for fast position lookups.
        _rng: Random number generator for deterministic behavior.
    """
    width: int = DEFAULT_GRID_WIDTH
    height: int = DEFAULT_GRID_HEIGHT
    agents: dict[int, Agent] = field(default_factory=dict)
    _grid: list[list[Optional[int]]] = field(default_factory=list, repr=False)
    _rng: random.Random = field(default_factory=random.Random, repr=False)
    _next_agent_id: int = field(default=1, repr=False)

    def __post_init__(self):
        """Initialize the grid after dataclass initialization."""
        self._initialize_grid()

    def _initialize_grid(self) -> None:
        """Create the empty grid structure.

        Initializes a 2D grid of None values with dimensions height x width.
        Each cell can hold an agent ID or None if empty.
        """
        self._grid = [
            [None for _ in range(self.width)]
            for _ in range(self.height)
        ]

    def set_rng(self, rng: random.Random) -> None:
        """Set the random number generator for deterministic behavior.

        Args:
            rng: The random number generator instance to use.
        """
        self._rng = rng

    def is_valid_position(self, x: int, y: int) -> bool:
        """Check if a position is within grid bounds.

        Args:
            x: Horizontal position to check.
            y: Vertical position to check.

        Returns:
            True if the position is within the grid, False otherwise.
        """
        return 0 <= x < self.width and 0 <= y < self.height

    def is_empty(self, x: int, y: int) -> bool:
        """Check if a position is empty (no agent).

        Args:
            x: Horizontal position to check.
            y: Vertical position to check.

        Returns:
            True if the position is valid and contains no agent, False otherwise.
        """
        if not self.is_valid_position(x, y):
            return False
        return self._grid[y][x] is None

    def get_agent_at(self, x: int, y: int) -> Optional[Agent]:
        """
        Get the agent at a specific position.
        
        Args:
            x: Horizontal position.
            y: Vertical position.
        
        Returns:
            The Agent at that position, or None if empty.
        """
        if not self.is_valid_position(x, y):
            return None
        agent_id = self._grid[y][x]
        if agent_id is not None:
            return self.agents.get(agent_id)
        return None

    def get_agent_by_id(self, agent_id: int) -> Optional[Agent]:
        """Get an agent by their ID.

        Args:
            agent_id: The unique identifier of the agent.

        Returns:
            The Agent with the given ID, or None if not found.
        """
        return self.agents.get(agent_id)

    def place_agent(self, agent: Agent, x: int, y: int) -> bool:
        """
        Place an agent at a specific position.
        
        Args:
            agent: The agent to place.
            x: Target horizontal position.
            y: Target vertical position.
        
        Returns:
            True if placement successful, False if position occupied.
        """
        if not self.is_valid_position(x, y):
            return False
        if not self.is_empty(x, y):
            return False
        
        agent.x = x
        agent.y = y
        self.agents[agent.id] = agent
        self._grid[y][x] = agent.id
        return True

    def remove_agent(self, agent: Agent) -> bool:
        """
        Remove an agent from the world.
        
        Args:
            agent: The agent to remove.
        
        Returns:
            True if removed, False if agent wasn't in world.
        """
        if agent.id not in self.agents:
            return False
        
        self._grid[agent.y][agent.x] = None
        del self.agents[agent.id]
        return True

    def move_agent(self, agent: Agent, dx: int, dy: int) -> bool:
        """
        Move an agent by a relative offset.
        
        Args:
            agent: The agent to move.
            dx: Horizontal offset.
            dy: Vertical offset.
        
        Returns:
            True if move successful, False if blocked or out of bounds.
        """
        new_x = agent.x + dx
        new_y = agent.y + dy
        
        if not self.is_valid_position(new_x, new_y):
            return False
        if not self.is_empty(new_x, new_y):
            return False
        
        # Clear old position
        self._grid[agent.y][agent.x] = None
        
        # Set new position
        agent.x = new_x
        agent.y = new_y
        self._grid[new_y][new_x] = agent.id
        
        return True

    def spawn_agent(
        self,
        role: AgentRole,
        x: Optional[int] = None,
        y: Optional[int] = None,
        energy: int = INITIAL_ENERGY,
        resources: int = INITIAL_RESOURCES
    ) -> Optional[Agent]:
        """
        Spawn a new agent in the world.
        
        Args:
            role: The role for the new agent.
            x: Optional specific x position (random if None).
            y: Optional specific y position (random if None).
            energy: Initial energy level.
            resources: Initial resource count.
        
        Returns:
            The spawned Agent, or None if no valid position found.
        """
        # Check agent limit
        max_agents = int(self.width * self.height * MAX_AGENTS_PER_GRID_RATIO)
        if len(self.agents) >= max_agents:
            return None
        
        # Find position
        if x is not None and y is not None:
            if not self.is_empty(x, y):
                return None
            spawn_x, spawn_y = x, y
        else:
            position = self._find_empty_position()
            if position is None:
                return None
            spawn_x, spawn_y = position
        
        # Create agent
        agent = Agent(
            id=self._next_agent_id,
            role=role,
            x=spawn_x,
            y=spawn_y,
            energy=energy,
            resources=resources
        )
        agent.set_rng(self._rng)
        
        # Place in world
        self.agents[agent.id] = agent
        self._grid[spawn_y][spawn_x] = agent.id
        self._next_agent_id += 1
        
        return agent

    def _find_empty_position(self) -> Optional[tuple[int, int]]:
        """Find a random empty position in the grid.

        Scans the entire grid for empty cells and randomly selects one.

        Returns:
            A tuple (x, y) of an empty position, or None if the grid is full.
        """
        empty_positions = [
            (x, y)
            for y in range(self.height)
            for x in range(self.width)
            if self._grid[y][x] is None
        ]
        
        if not empty_positions:
            return None
        
        return self._rng.choice(empty_positions)

    def get_agents_in_radius(
        self,
        x: int,
        y: int,
        radius: int
    ) -> list[Agent]:
        """
        Get all agents within a radius of a position.
        
        Args:
            x: Center x position.
            y: Center y position.
            radius: Maximum distance (Chebyshev distance).
        
        Returns:
            List of agents within the radius.
        """
        agents = []
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                nx, ny = x + dx, y + dy
                if self.is_valid_position(nx, ny):
                    agent = self.get_agent_at(nx, ny)
                    if agent is not None:
                        agents.append(agent)
        return agents

    def get_living_agents(self) -> list[Agent]:
        """Get all living agents in the world.

        Returns:
            List of all agents that are currently alive.
        """
        return [a for a in self.agents.values() if a.is_alive]

    def get_dead_agents(self) -> list[Agent]:
        """Get all dead agents in the world.

        Returns:
            List of all agents that are no longer alive.
        """
        return [a for a in self.agents.values() if not a.is_alive]

    def get_agents_by_role(self, role: AgentRole) -> list[Agent]:
        """Get all living agents with a specific role.

        Args:
            role: The AgentRole to filter by.

        Returns:
            List of living agents that have the specified role.
        """
        return [
            a for a in self.agents.values()
            if a.is_alive and a.role == role
        ]

    def count_alliances(self) -> int:
        """Count the total number of unique alliance pairs.

        Iterates through all living agents and counts distinct alliance
        relationships, avoiding double-counting bidirectional alliances.

        Returns:
            The number of unique alliance pairs in the world.
        """
        alliance_pairs = set()
        for agent in self.get_living_agents():
            for ally_id in agent.alliances:
                pair = tuple(sorted([agent.id, ally_id]))
                alliance_pairs.add(pair)
        return len(alliance_pairs)

    def get_cell_symbol(self, x: int, y: int) -> str:
        """Get the ASCII symbol for a cell.

        Args:
            x: Horizontal position of the cell.
            y: Vertical position of the cell.

        Returns:
            The agent's symbol if one is present, otherwise EMPTY_CELL.
        """
        agent = self.get_agent_at(x, y)
        if agent is not None:
            return agent.get_symbol()
        return EMPTY_CELL

    def __iter__(self) -> Iterator[Agent]:
        """Iterate over all agents in the world.

        Yields:
            Each Agent in the world, in arbitrary order.
        """
        return iter(self.agents.values())

    def clear(self) -> None:
        """Remove all agents and reset the grid.

        Clears all agents from the world, reinitializes the grid to empty,
        and resets the agent ID counter to 1.
        """
        self.agents.clear()
        self._initialize_grid()
        self._next_agent_id = 1
