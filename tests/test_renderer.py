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
        """Test creating a renderer."""
        world = World(width=10, height=10)
        logger = EventLogger()
        
        renderer = ASCIIRenderer(world, logger)
        
        assert renderer is not None


class TestRendering:
    """Tests for render output."""

    def setup_method(self):
        """Set up test fixtures."""
        self.world = World(width=10, height=10)
        self.logger = EventLogger()
        self.renderer = ASCIIRenderer(self.world, self.logger)

    def test_render_returns_string(self):
        """Test that render returns a string."""
        output = self.renderer.render(tick=1)
        
        assert isinstance(output, str)
        assert len(output) > 0

    def test_render_contains_tick(self):
        """Test that render output contains tick number."""
        output = self.renderer.render(tick=42)
        
        assert "42" in output

    def test_render_contains_status_running(self):
        """Test that render shows running status."""
        output = self.renderer.render(tick=1, paused=False)
        
        assert "RUNNING" in output

    def test_render_contains_status_paused(self):
        """Test that render shows paused status."""
        output = self.renderer.render(tick=1, paused=True)
        
        assert "PAUSED" in output

    def test_render_contains_speed(self):
        """Test that render shows speed."""
        output = self.renderer.render(tick=1, speed=2.0)
        
        assert "2.0" in output

    def test_render_contains_grid(self):
        """Test that render contains grid borders."""
        output = self.renderer.render(tick=1)
        
        # Should contain border characters
        assert "┌" in output or "+" in output
        assert "┘" in output or "+" in output

    def test_render_shows_agents(self):
        """Test that render shows agent symbols."""
        self.world.spawn_agent(AgentRole.FARMER, 5, 5)
        
        output = self.renderer.render(tick=1)
        
        assert "F" in output

    def test_render_shows_dead_agents(self):
        """Test that render shows dead agent symbols."""
        agent = self.world.spawn_agent(AgentRole.FARMER, 5, 5)
        agent.is_alive = False
        
        output = self.renderer.render(tick=1)
        
        assert "X" in output

    def test_render_contains_statistics(self):
        """Test that render contains statistics section."""
        self.world.spawn_agent(AgentRole.FARMER, 0, 0)
        self.world.spawn_agent(AgentRole.TRADER, 1, 1)
        
        output = self.renderer.render(tick=1)
        
        assert "Population" in output or "Statistics" in output

    def test_render_contains_legend(self):
        """Test that render contains legend."""
        output = self.renderer.render(tick=1)
        
        assert "Legend" in output or "Farmer" in output or "F=" in output

    def test_render_contains_events(self):
        """Test that render contains events section."""
        output = self.renderer.render(tick=1)
        
        assert "Events" in output or "event" in output.lower()

    def test_render_contains_controls(self):
        """Test that render contains controls section."""
        output = self.renderer.render(tick=1)
        
        assert "Controls" in output or "Pause" in output


class TestRenderComponents:
    """Tests for individual render components."""

    def setup_method(self):
        """Set up test fixtures."""
        self.world = World(width=5, height=5)
        self.logger = EventLogger()
        self.renderer = ASCIIRenderer(self.world, self.logger)

    def test_render_header(self):
        """Test header rendering."""
        header = self.renderer._render_header(tick=10, paused=False, speed=1.5)
        
        assert "10" in header
        assert "RUNNING" in header
        assert "1.5" in header

    def test_render_header_paused(self):
        """Test header rendering when paused."""
        header = self.renderer._render_header(tick=5, paused=True, speed=1.0)
        
        assert "PAUSED" in header

    def test_render_grid(self):
        """Test grid rendering."""
        self.world.spawn_agent(AgentRole.WARRIOR, 2, 2)
        
        lines = self.renderer._render_grid()
        
        # Should have height + 2 lines (top and bottom borders)
        assert len(lines) == self.world.height + 2
        
        # Find the warrior
        grid_content = "".join(lines)
        assert "W" in grid_content

    def test_render_statistics(self):
        """Test statistics rendering."""
        self.world.spawn_agent(AgentRole.FARMER, 0, 0)
        self.world.spawn_agent(AgentRole.TRADER, 1, 1)
        
        lines = self.renderer._render_statistics()
        
        assert len(lines) > 0
        stats_text = "".join(lines)
        assert "2" in stats_text  # 2 agents

    def test_render_events_empty(self):
        """Test events rendering when empty."""
        lines = self.renderer._render_events()
        
        assert len(lines) >= 1
        assert "Events" in lines[0] or "event" in lines[0].lower()

    def test_render_events_with_content(self):
        """Test events rendering with logged events."""
        self.logger.log_agent_spawn(1, 1, "FARMER", (0, 0))
        self.logger.log_agent_move(2, 1, (0, 0), (1, 0))
        
        lines = self.renderer._render_events()
        
        # Should show recent events
        events_text = "".join(lines)
        assert len(events_text) > 0

    def test_render_legend(self):
        """Test legend rendering."""
        lines = self.renderer._render_legend()
        
        legend_text = "".join(lines)
        assert "F" in legend_text  # Farmer symbol
        assert "Legend" in legend_text or "Farmer" in legend_text

    def test_render_controls(self):
        """Test controls rendering."""
        lines = self.renderer._render_controls()
        
        controls_text = "".join(lines)
        assert "Controls" in controls_text or "Pause" in controls_text


class TestMultipleAgentRoles:
    """Tests for rendering with multiple agent roles."""

    def test_render_all_roles(self):
        """Test rendering with all role types."""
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
        """Test statistics show all role counts."""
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
