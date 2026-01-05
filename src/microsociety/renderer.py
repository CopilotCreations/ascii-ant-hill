"""
ASCII renderer for MicroSociety.

This module handles rendering the simulation state to the console using
ASCII graphics.
"""

from __future__ import annotations

import os
import sys
from typing import TYPE_CHECKING

from .constants import (
    BORDER_HORIZONTAL,
    BORDER_VERTICAL,
    CORNER_BL,
    CORNER_BR,
    CORNER_TL,
    CORNER_TR,
    MAX_RECENT_EVENTS,
)

if TYPE_CHECKING:
    from .world import World
    from .systems.events import EventLogger, SimulationEvent


class ASCIIRenderer:
    """
    Renders the simulation state to the console.
    
    The renderer displays:
    - The world grid with agent symbols
    - Simulation statistics (tick, population, alliances)
    - Recent events
    - Legend for agent symbols
    """

    def __init__(self, world: World, event_logger: EventLogger):
        """
        Initialize the renderer.
        
        Args:
            world: The simulation world to render.
            event_logger: The event logger for recent events.
        """
        self._world = world
        self._event_logger = event_logger

    def render(
        self,
        tick: int,
        paused: bool = False,
        speed: float = 1.0
    ) -> str:
        """
        Render the current simulation state to a string.
        
        Args:
            tick: Current simulation tick.
            paused: Whether the simulation is paused.
            speed: Current simulation speed multiplier.
        
        Returns:
            A string containing the full rendered frame.
        """
        lines = []
        
        # Header
        lines.append(self._render_header(tick, paused, speed))
        lines.append("")
        
        # Grid
        lines.extend(self._render_grid())
        lines.append("")
        
        # Statistics
        lines.extend(self._render_statistics())
        lines.append("")
        
        # Recent events
        lines.extend(self._render_events())
        lines.append("")
        
        # Legend
        lines.extend(self._render_legend())
        
        # Controls reminder
        lines.append("")
        lines.extend(self._render_controls())
        
        return "\n".join(lines)

    def _render_header(
        self,
        tick: int,
        paused: bool,
        speed: float
    ) -> str:
        """Render the header line with simulation status.

        Args:
            tick: Current simulation tick number.
            paused: Whether the simulation is currently paused.
            speed: Current simulation speed multiplier.

        Returns:
            A formatted header string with title, tick, status, and speed.
        """
        status = "PAUSED" if paused else "RUNNING"
        return (
            f"╔══ MicroSociety Simulation ══╗  "
            f"Tick: {tick:>5}  |  Status: {status}  |  Speed: {speed:.1f}x"
        )

    def _render_grid(self) -> list[str]:
        """Render the world grid with borders.

        Returns:
            A list of strings representing each row of the grid including borders.
        """
        lines = []
        
        # Top border
        top_border = CORNER_TL + BORDER_HORIZONTAL * self._world.width + CORNER_TR
        lines.append(top_border)
        
        # Grid rows
        for y in range(self._world.height):
            row = BORDER_VERTICAL
            for x in range(self._world.width):
                row += self._world.get_cell_symbol(x, y)
            row += BORDER_VERTICAL
            lines.append(row)
        
        # Bottom border
        bottom_border = CORNER_BL + BORDER_HORIZONTAL * self._world.width + CORNER_BR
        lines.append(bottom_border)
        
        return lines

    def _render_statistics(self) -> list[str]:
        """Render simulation statistics.

        Returns:
            A list of strings containing population, alliance, energy,
            resource, and role distribution statistics.
        """
        living = self._world.get_living_agents()
        dead = self._world.get_dead_agents()
        alliances = self._world.count_alliances()
        
        # Count by role
        from .constants import AgentRole
        role_counts = {}
        for role in AgentRole:
            count = len([a for a in living if a.role == role])
            role_counts[role.name] = count
        
        # Calculate average resources/energy
        if living:
            avg_energy = sum(a.energy for a in living) / len(living)
            avg_resources = sum(a.resources for a in living) / len(living)
        else:
            avg_energy = 0
            avg_resources = 0
        
        lines = [
            "─── Statistics ───",
            f"Population: {len(living)} alive, {len(dead)} dead",
            f"Alliances: {alliances} active",
            f"Avg Energy: {avg_energy:.1f}  |  Avg Resources: {avg_resources:.1f}",
            f"Roles: F:{role_counts['FARMER']} T:{role_counts['TRADER']} "
            f"W:{role_counts['WARRIOR']} L:{role_counts['LEADER']}"
        ]
        
        return lines

    def _render_events(self) -> list[str]:
        """Render recent events.

        Returns:
            A list of strings containing recent simulation events,
            excluding tick start/end events for cleaner display.
        """
        lines = ["─── Recent Events ───"]
        
        events = self._event_logger.get_recent_events()
        
        # Filter out tick start/end events for cleaner display
        from .systems.events import EventType
        display_events = [
            e for e in events
            if e.event_type not in (EventType.TICK_START, EventType.TICK_END)
        ][-MAX_RECENT_EVENTS:]
        
        if not display_events:
            lines.append("  (no recent events)")
        else:
            for event in display_events:
                # Truncate long descriptions
                desc = event.description
                if len(desc) > 60:
                    desc = desc[:57] + "..."
                lines.append(f"  [{event.tick:>3}] {desc}")
        
        return lines

    def _render_legend(self) -> list[str]:
        """Render the symbol legend.

        Returns:
            A list of strings explaining the meaning of each agent symbol.
        """
        return [
            "─── Legend ───",
            "F=Farmer  T=Trader  W=Warrior  L=Leader  X=Dead  .=Empty"
        ]

    def _render_controls(self) -> list[str]:
        """Render the controls reminder.

        Returns:
            A list of strings showing available keyboard controls.
        """
        return [
            "─── Controls ───",
            "SPACE=Pause/Resume  N=Next Tick  +/-=Speed  Q=Quit"
        ]

    def clear_screen(self) -> None:
        """Clear the console screen.

        Uses platform-specific commands (cls on Windows, clear on Unix).
        """
        if sys.platform == "win32":
            os.system("cls")
        else:
            os.system("clear")

    def display(
        self,
        tick: int,
        paused: bool = False,
        speed: float = 1.0,
        clear: bool = True
    ) -> None:
        """
        Render and display the simulation state.
        
        Args:
            tick: Current simulation tick.
            paused: Whether the simulation is paused.
            speed: Current simulation speed multiplier.
            clear: Whether to clear the screen first.
        """
        if clear:
            self.clear_screen()
        
        output = self.render(tick, paused, speed)
        print(output)
