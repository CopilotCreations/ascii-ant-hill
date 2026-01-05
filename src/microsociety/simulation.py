"""
Main simulation engine for MicroSociety.

This module contains the core simulation loop and orchestrates all
subsystems including agents, combat, decisions, and rendering.
"""

from __future__ import annotations

import random
import time
from dataclasses import dataclass, field
from typing import Optional, Callable

from .constants import (
    ActionType,
    AgentRole,
    DEFAULT_AGENT_COUNT,
    DEFAULT_GRID_HEIGHT,
    DEFAULT_GRID_WIDTH,
    DEFAULT_TICK_DELAY,
    MAX_TICK_DELAY,
    MIN_TICK_DELAY,
    STARVATION_DAMAGE,
    STARVATION_THRESHOLD,
)
from .world import World
from .renderer import ASCIIRenderer
from .systems.combat import CombatSystem
from .systems.decision import DecisionEngine
from .systems.events import EventLogger, EventType, SimulationEvent


@dataclass
class SimulationConfig:
    """
    Configuration for the simulation.
    
    Attributes:
        width: Grid width.
        height: Grid height.
        num_agents: Number of agents to spawn.
        seed: Random seed for deterministic behavior.
        tick_delay: Seconds between ticks.
        max_ticks: Maximum ticks before auto-stop (0 = unlimited).
    """
    width: int = DEFAULT_GRID_WIDTH
    height: int = DEFAULT_GRID_HEIGHT
    num_agents: int = DEFAULT_AGENT_COUNT
    seed: Optional[int] = None
    tick_delay: float = DEFAULT_TICK_DELAY
    max_ticks: int = 0


class Simulation:
    """
    The main simulation engine for MicroSociety.
    
    This class manages the simulation lifecycle, including initialization,
    the main loop, and cleanup. It coordinates all subsystems.
    """

    def __init__(self, config: SimulationConfig):
        """
        Initialize the simulation.
        
        Args:
            config: Simulation configuration.
        """
        self._config = config
        
        # Initialize RNG
        if config.seed is not None:
            self._rng = random.Random(config.seed)
        else:
            self._rng = random.Random()
        
        # Initialize world
        self._world = World(
            width=config.width,
            height=config.height
        )
        self._world.set_rng(self._rng)
        
        # Initialize systems
        self._event_logger = EventLogger()
        self._combat_system = CombatSystem(self._rng)
        self._decision_engine = DecisionEngine(self._world)
        self._renderer = ASCIIRenderer(self._world, self._event_logger)
        
        # Simulation state
        self._tick = 0
        self._running = False
        self._paused = False
        self._speed = 1.0
        self._tick_delay = config.tick_delay

    @property
    def world(self) -> World:
        """Get the simulation world."""
        return self._world

    @property
    def tick(self) -> int:
        """Get the current tick number."""
        return self._tick

    @property
    def is_running(self) -> bool:
        """Check if the simulation is running."""
        return self._running

    @property
    def is_paused(self) -> bool:
        """Check if the simulation is paused."""
        return self._paused

    @property
    def event_logger(self) -> EventLogger:
        """Get the event logger."""
        return self._event_logger

    def initialize(self) -> None:
        """
        Initialize the simulation world and spawn agents.
        
        This method should be called before starting the simulation loop.
        """
        # Log simulation start
        self._event_logger.log(SimulationEvent(
            event_type=EventType.SIMULATION_START,
            tick=0,
            description=f"Simulation started with seed {self._config.seed}"
        ))
        
        # Spawn agents with balanced role distribution
        self._spawn_agents()

    def _spawn_agents(self) -> None:
        """Spawn the initial population of agents.

        Creates agents with a balanced role distribution by cycling through
        available agent roles. Each spawned agent is logged to the event system.
        """
        roles = list(AgentRole)
        
        for i in range(self._config.num_agents):
            # Balanced role distribution
            role = roles[i % len(roles)]
            
            agent = self._world.spawn_agent(role)
            if agent:
                self._event_logger.log_agent_spawn(
                    tick=0,
                    agent_id=agent.id,
                    role=role.name,
                    position=(agent.x, agent.y)
                )

    def step(self) -> bool:
        """
        Execute a single simulation tick.
        
        Returns:
            True if simulation should continue, False if it should stop.
        """
        self._tick += 1
        self._event_logger.start_tick(self._tick)
        
        living_agents = self._world.get_living_agents()
        
        # Check for simulation end conditions
        if len(living_agents) <= 1:
            self._event_logger.log(SimulationEvent(
                event_type=EventType.SIMULATION_END,
                tick=self._tick,
                description="Simulation ended: population extinct or single survivor"
            ))
            return False
        
        if self._config.max_ticks > 0 and self._tick >= self._config.max_ticks:
            self._event_logger.log(SimulationEvent(
                event_type=EventType.SIMULATION_END,
                tick=self._tick,
                description=f"Simulation ended: reached {self._config.max_ticks} ticks"
            ))
            return False
        
        # Shuffle agents for fair processing order
        self._rng.shuffle(living_agents)
        
        # Phase 1: Process inboxes
        for agent in living_agents:
            if agent.is_alive:
                self._decision_engine.process_agent_inbox(agent)
        
        # Phase 2: Make decisions and execute actions
        for agent in living_agents:
            if agent.is_alive:
                self._execute_agent_turn(agent)
        
        # Phase 3: Apply starvation and decay
        for agent in living_agents:
            if agent.is_alive:
                self._apply_starvation(agent)
                agent.tick_update()
        
        # Phase 4: Clean up dead agents
        self._cleanup_dead_agents()
        
        self._event_logger.end_tick(self._tick)
        
        return True

    def _execute_agent_turn(self, agent) -> None:
        """Execute a single agent's turn.

        Determines the agent's action via the decision engine, pays the action
        cost, and dispatches to the appropriate execution method.

        Args:
            agent: The agent whose turn is being executed.
        """
        action, params = self._decision_engine.get_agent_decision(agent)
        
        if not agent.pay_action_cost(action):
            # Can't afford action, do nothing
            return
        
        if action == ActionType.MOVE:
            self._execute_move(agent, params)
        elif action == ActionType.GATHER:
            self._execute_gather(agent)
        elif action == ActionType.ATTACK:
            self._execute_attack(agent, params)
        elif action == ActionType.COMMUNICATE:
            self._execute_communicate(agent, params)
        elif action == ActionType.FORM_ALLIANCE:
            self._execute_form_alliance(agent, params)
        # DO_NOTHING requires no action

    def _execute_move(self, agent, params: Optional[dict]) -> None:
        """Execute a move action.

        Moves the agent in the specified direction if valid and logs the movement.

        Args:
            agent: The agent to move.
            params: Dictionary containing 'direction' key with (dx, dy) tuple.
        """
        if params is None or 'direction' not in params:
            return
        
        dx, dy = params['direction']
        old_pos = (agent.x, agent.y)
        
        if self._world.move_agent(agent, dx, dy):
            self._event_logger.log_agent_move(
                tick=self._tick,
                agent_id=agent.id,
                from_pos=old_pos,
                to_pos=(agent.x, agent.y)
            )

    def _execute_gather(self, agent) -> None:
        """Execute a gather action.

        Collects resources for the agent based on their gather rate and logs
        the amount gathered.

        Args:
            agent: The agent gathering resources.
        """
        amount = agent.get_gather_rate()
        actual = agent.gain_resources(amount)
        
        if actual > 0:
            self._event_logger.log_agent_gather(
                tick=self._tick,
                agent_id=agent.id,
                amount=actual
            )

    def _execute_attack(self, agent, params: Optional[dict]) -> None:
        """Execute an attack action.

        Initiates combat between the agent and a target if the target is
        adjacent. Resolves combat and logs results including any deaths.

        Args:
            agent: The attacking agent.
            params: Dictionary containing 'target_id' key with the target's ID.
        """
        if params is None or 'target_id' not in params:
            return
        
        target = self._world.get_agent_by_id(params['target_id'])
        if target is None or not target.is_alive:
            return
        
        # Check if target is adjacent
        if abs(agent.x - target.x) > 1 or abs(agent.y - target.y) > 1:
            return
        
        self._event_logger.log_attack(
            tick=self._tick,
            attacker_id=agent.id,
            defender_id=target.id
        )
        
        result = self._combat_system.resolve_combat(agent, target, self._world)
        
        self._event_logger.log_combat_result(
            tick=self._tick,
            attacker_id=agent.id,
            defender_id=target.id,
            outcome=result.outcome.name,
            damage={
                'attacker': result.attacker_damage,
                'defender': result.defender_damage
            }
        )
        
        # Log deaths
        if not agent.is_alive:
            self._event_logger.log_agent_death(
                tick=self._tick,
                agent_id=agent.id,
                cause="combat"
            )
        if not target.is_alive:
            self._event_logger.log_agent_death(
                tick=self._tick,
                agent_id=target.id,
                cause="combat"
            )

    def _execute_communicate(self, agent, params: Optional[dict]) -> None:
        """Execute a communicate action.

        Creates and sends a message from the agent to another agent based on
        the provided parameters.

        Args:
            agent: The agent sending the message.
            params: Dictionary containing message parameters for the decision engine.
        """
        if params is None:
            return
        
        message = self._decision_engine.create_message_from_params(
            agent, params, self._tick
        )
        
        if message is None:
            return
        
        target = self._world.get_agent_by_id(message.receiver_id)
        if target is None or not target.is_alive:
            return
        
        target.receive_message(message)
        
        self._event_logger.log_message(
            tick=self._tick,
            sender_id=agent.id,
            receiver_id=target.id,
            message_type=message.message_type.name
        )

    def _execute_form_alliance(self, agent, params: Optional[dict]) -> None:
        """Execute a form alliance action.

        Attempts to form a mutual alliance between the agent and a target.
        Both agents must have sufficient trust for the alliance to succeed.

        Args:
            agent: The agent initiating the alliance.
            params: Dictionary containing 'target_id' and optional 'alliance_name'.
        """
        if params is None or 'target_id' not in params:
            return
        
        target = self._world.get_agent_by_id(params['target_id'])
        if target is None or not target.is_alive:
            return
        
        # Both agents must agree (trust threshold)
        if agent.can_form_alliance(target.id) and target.can_form_alliance(agent.id):
            agent.form_alliance(target.id)
            target.form_alliance(agent.id)
            
            self._event_logger.log_alliance_formed(
                tick=self._tick,
                agent1_id=agent.id,
                agent2_id=target.id,
                alliance_name=params.get('alliance_name', 'Unnamed')
            )

    def _apply_starvation(self, agent) -> None:
        """Apply starvation damage to an agent with no resources.

        Agents at or below the starvation threshold take damage. Agents with
        resources above the threshold consume resources for survival instead.

        Args:
            agent: The agent to check and potentially apply starvation to.
        """
        if agent.resources <= STARVATION_THRESHOLD:
            agent.take_damage(STARVATION_DAMAGE)
            
            self._event_logger.log_starvation(
                tick=self._tick,
                agent_id=agent.id,
                damage=STARVATION_DAMAGE
            )
            
            if not agent.is_alive:
                self._event_logger.log_agent_death(
                    tick=self._tick,
                    agent_id=agent.id,
                    cause="starvation"
                )
        else:
            # Consume some resources for survival
            agent.spend_resources(1)

    def _cleanup_dead_agents(self) -> None:
        """Remove dead agents from the grid.

        Clears grid positions of dead agents while keeping them in the agents
        dictionary for historical reference.
        """
        for agent in self._world.get_dead_agents():
            # Clear grid position
            if self._world._grid[agent.y][agent.x] == agent.id:
                self._world._grid[agent.y][agent.x] = None

    def run(
        self,
        interactive: bool = True,
        on_tick: Optional[Callable[[int], None]] = None
    ) -> None:
        """
        Run the main simulation loop.
        
        Args:
            interactive: Whether to run in interactive mode with rendering.
            on_tick: Optional callback after each tick.
        """
        self._running = True
        
        try:
            while self._running:
                if not self._paused:
                    # Execute tick
                    should_continue = self.step()
                    
                    if not should_continue:
                        self._running = False
                        break
                    
                    # Callback
                    if on_tick:
                        on_tick(self._tick)
                
                if interactive:
                    # Render
                    self._renderer.display(
                        tick=self._tick,
                        paused=self._paused,
                        speed=self._speed
                    )
                    
                    # Delay
                    actual_delay = self._tick_delay / self._speed
                    time.sleep(actual_delay)
                    
        except KeyboardInterrupt:
            self._running = False
        
        # Final render
        if interactive:
            self._renderer.display(
                tick=self._tick,
                paused=True,
                speed=self._speed
            )
            print("\n=== Simulation Complete ===")
            print(f"Final tick: {self._tick}")
            print(f"Survivors: {len(self._world.get_living_agents())}")

    def run_headless(self, ticks: int) -> None:
        """
        Run the simulation without rendering for a fixed number of ticks.
        
        Args:
            ticks: Number of ticks to run.
        """
        for _ in range(ticks):
            if not self.step():
                break

    def pause(self) -> None:
        """Pause the simulation.

        Sets the paused flag to True, halting tick execution while maintaining
        the current simulation state.
        """
        self._paused = True

    def resume(self) -> None:
        """Resume the simulation.

        Clears the paused flag, allowing tick execution to continue from
        the current state.
        """
        self._paused = False

    def toggle_pause(self) -> None:
        """Toggle pause state.

        Switches between paused and running states. If paused, resumes
        execution; if running, pauses execution.
        """
        self._paused = not self._paused

    def stop(self) -> None:
        """Stop the simulation.

        Sets the running flag to False, terminating the main simulation loop
        on the next iteration.
        """
        self._running = False

    def set_speed(self, speed: float) -> None:
        """Set the simulation speed multiplier.

        Clamps the speed value between 0.1x and 10.0x to prevent extreme
        values that could cause issues.

        Args:
            speed: The desired speed multiplier (clamped to 0.1-10.0 range).
        """
        self._speed = max(0.1, min(10.0, speed))

    def adjust_speed(self, delta: float) -> None:
        """Adjust the simulation speed by a delta.

        Adds the delta to the current speed and applies clamping via set_speed.

        Args:
            delta: The amount to add to the current speed multiplier.
        """
        self.set_speed(self._speed + delta)

    def get_summary(self) -> dict:
        """
        Get a summary of the simulation state.
        
        Returns:
            Dictionary with simulation statistics.
        """
        living = self._world.get_living_agents()
        dead = self._world.get_dead_agents()
        
        return {
            'tick': self._tick,
            'living_agents': len(living),
            'dead_agents': len(dead),
            'alliances': self._world.count_alliances(),
            'events': len(self._event_logger.get_history()),
            'config': {
                'width': self._config.width,
                'height': self._config.height,
                'seed': self._config.seed
            }
        }
