"""
Tests for the ASCII renderer.
"""

import pytest

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from microsociety.renderer import ASCIIRenderer
from microsociety.world import World
from microsociety.systems.events import EventLogger
from microsociety.constants import AgentRole


class TestRendererCreation:
    """Tests for renderer initialization."""

    def test_renderer_creation(self):
        """Test creating a renderer.

        Verifies that an ASCIIRenderer instance can be successfully created
        with a World and EventLogger, and that the resulting object is not None.
        """
        world = World(width=10, height=10)
        logger = EventLogger()
        
        renderer = ASCIIRenderer(world, logger)
        
        assert renderer is not None


class TestRendering:
    """Tests for render output."""

    def setup_method(self):
        """Set up test fixtures.

        Initializes a 10x10 World, an EventLogger, and an ASCIIRenderer
        instance for use in each test method.
        """
        self.world = World(width=10, height=10)
        self.logger = EventLogger()
        self.renderer = ASCIIRenderer(self.world, self.logger)

    def test_render_returns_string(self):
        """Test that render returns a string.

        Verifies that the render method returns a non-empty string
        representing the current state of the simulation.
        """
        output = self.renderer.render(tick=1)
        
        assert isinstance(output, str)
        assert len(output) > 0

    def test_render_contains_tick(self):
        """Test that render output contains tick number.

        Verifies that the rendered output includes the current simulation
        tick number for user reference.
        """
        output = self.renderer.render(tick=42)
        
        assert "42" in output

    def test_render_contains_status_running(self):
        """Test that render shows running status.

        Verifies that when the simulation is not paused, the output
        displays a "RUNNING" status indicator.
        """
        output = self.renderer.render(tick=1, paused=False)
        
        assert "RUNNING" in output

    def test_render_contains_status_paused(self):
        """Test that render shows paused status.

        Verifies that when the simulation is paused, the output
        displays a "PAUSED" status indicator.
        """
        output = self.renderer.render(tick=1, paused=True)
        
        assert "PAUSED" in output

    def test_render_contains_speed(self):
        """Test that render shows speed.

        Verifies that the rendered output includes the current simulation
        speed multiplier value.
        """
        output = self.renderer.render(tick=1, speed=2.0)
        
        assert "2.0" in output

    def test_render_contains_grid(self):
        """Test that render contains grid borders.

        Verifies that the rendered output includes grid border characters
        (either Unicode box-drawing characters or ASCII fallback).
        """
        output = self.renderer.render(tick=1)
        
        # Should contain border characters
        assert "┌" in output or "+" in output
        assert "┘" in output or "+" in output

    def test_render_shows_agents(self):
        """Test that render shows agent symbols.

        Verifies that spawned agents are displayed in the rendered grid
        using their corresponding role symbol (e.g., 'F' for Farmer).
        """
        self.world.spawn_agent(AgentRole.FARMER, 5, 5)
        
        output = self.renderer.render(tick=1)
        
        assert "F" in output

    def test_render_shows_dead_agents(self):
        """Test that render shows dead agent symbols.

        Verifies that dead agents are displayed with an 'X' symbol
        instead of their role symbol.
        """
        agent = self.world.spawn_agent(AgentRole.FARMER, 5, 5)
        agent.is_alive = False
        
        output = self.renderer.render(tick=1)
        
        assert "X" in output

    def test_render_contains_statistics(self):
        """Test that render contains statistics section.

        Verifies that the rendered output includes a statistics section
        showing population or other simulation metrics.
        """
        self.world.spawn_agent(AgentRole.FARMER, 0, 0)
        self.world.spawn_agent(AgentRole.TRADER, 1, 1)
        
        output = self.renderer.render(tick=1)
        
        assert "Population" in output or "Statistics" in output

    def test_render_contains_legend(self):
        """Test that render contains legend.

        Verifies that the rendered output includes a legend section
        explaining the meaning of agent symbols.
        """
        output = self.renderer.render(tick=1)
        
        assert "Legend" in output or "Farmer" in output or "F=" in output

    def test_render_contains_events(self):
        """Test that render contains events section.

        Verifies that the rendered output includes an events section
        for displaying simulation activity logs.
        """
        output = self.renderer.render(tick=1)
        
        assert "Events" in output or "event" in output.lower()

    def test_render_contains_controls(self):
        """Test that render contains controls section.

        Verifies that the rendered output includes a controls section
        showing available keyboard shortcuts.
        """
        output = self.renderer.render(tick=1)
        
        assert "Controls" in output or "Pause" in output


class TestRenderComponents:
    """Tests for individual render components."""

    def setup_method(self):
        """Set up test fixtures.

        Initializes a 5x5 World, an EventLogger, and an ASCIIRenderer
        instance for use in each test method.
        """
        self.world = World(width=5, height=5)
        self.logger = EventLogger()
        self.renderer = ASCIIRenderer(self.world, self.logger)

    def test_render_header(self):
        """Test header rendering.

        Verifies that the header contains the tick number, running status,
        and speed value when the simulation is active.
        """
        header = self.renderer._render_header(tick=10, paused=False, speed=1.5)
        
        assert "10" in header
        assert "RUNNING" in header
        assert "1.5" in header

    def test_render_header_paused(self):
        """Test header rendering when paused.

        Verifies that the header displays "PAUSED" status when the
        simulation is in a paused state.
        """
        header = self.renderer._render_header(tick=5, paused=True, speed=1.0)
        
        assert "PAUSED" in header

    def test_render_grid(self):
        """Test grid rendering.

        Verifies that the grid is rendered with proper dimensions
        (height + 2 for borders) and displays spawned agents correctly.
        """
        self.world.spawn_agent(AgentRole.WARRIOR, 2, 2)
        
        lines = self.renderer._render_grid()
        
        # Should have height + 2 lines (top and bottom borders)
        assert len(lines) == self.world.height + 2
        
        # Find the warrior
        grid_content = "".join(lines)
        assert "W" in grid_content

    def test_render_statistics(self):
        """Test statistics rendering.

        Verifies that the statistics section correctly displays the
        total number of agents in the simulation.
        """
        self.world.spawn_agent(AgentRole.FARMER, 0, 0)
        self.world.spawn_agent(AgentRole.TRADER, 1, 1)
        
        lines = self.renderer._render_statistics()
        
        assert len(lines) > 0
        stats_text = "".join(lines)
        assert "2" in stats_text  # 2 agents

    def test_render_events_empty(self):
        """Test events rendering when empty.

        Verifies that the events section is rendered with at least a
        header line even when no events have been logged.
        """
        lines = self.renderer._render_events()
        
        assert len(lines) >= 1
        assert "Events" in lines[0] or "event" in lines[0].lower()

    def test_render_events_with_content(self):
        """Test events rendering with logged events.

        Verifies that the events section displays logged events such as
        agent spawns and movements.
        """
        self.logger.log_agent_spawn(1, 1, "FARMER", (0, 0))
        self.logger.log_agent_move(2, 1, (0, 0), (1, 0))
        
        lines = self.renderer._render_events()
        
        # Should show recent events
        events_text = "".join(lines)
        assert len(events_text) > 0

    def test_render_legend(self):
        """Test legend rendering.

        Verifies that the legend section includes agent role symbols
        and their corresponding names or descriptions.
        """
        lines = self.renderer._render_legend()
        
        legend_text = "".join(lines)
        assert "F" in legend_text  # Farmer symbol
        assert "Legend" in legend_text or "Farmer" in legend_text

    def test_render_controls(self):
        """Test controls rendering.

        Verifies that the controls section displays available keyboard
        shortcuts for simulation control.
        """
        lines = self.renderer._render_controls()
        
        controls_text = "".join(lines)
        assert "Controls" in controls_text or "Pause" in controls_text


class TestMultipleAgentRoles:
    """Tests for rendering with multiple agent roles."""

    def test_render_all_roles(self):
        """Test rendering with all role types.

        Verifies that all agent role types (Farmer, Trader, Warrior, Leader)
        are correctly displayed with their respective symbols in the grid.
        """
        world = World(width=10, height=10)
        logger = EventLogger()
        renderer = ASCIIRenderer(world, logger)
        
        world.spawn_agent(AgentRole.FARMER, 0, 0)
        world.spawn_agent(AgentRole.TRADER, 1, 1)
        world.spawn_agent(AgentRole.WARRIOR, 2, 2)
        world.spawn_agent(AgentRole.LEADER, 3, 3)
        
        output = renderer.render(tick=1)
        
        assert "F" in output
        assert "T" in output
        assert "W" in output
        assert "L" in output

    def test_render_statistics_all_roles(self):
        """Test statistics show all role counts.

        Verifies that the statistics section correctly shows counts
        for each agent role type present in the simulation.
        """
        world = World(width=10, height=10)
        logger = EventLogger()
        renderer = ASCIIRenderer(world, logger)
        
        world.spawn_agent(AgentRole.FARMER, 0, 0)
        world.spawn_agent(AgentRole.FARMER, 1, 0)
        world.spawn_agent(AgentRole.WARRIOR, 2, 2)
        
        lines = renderer._render_statistics()
        stats_text = "".join(lines)
        
        # Should show role counts
        assert "F:" in stats_text or "Farmer" in stats_text
