"""
Constants and configuration values for the MicroSociety simulation.

This module contains all configurable parameters and magic numbers used
throughout the simulation. Centralizing these values makes tuning the
simulation behavior straightforward.
"""

from enum import Enum, auto
from typing import Final


# =============================================================================
# Grid Configuration
# =============================================================================

DEFAULT_GRID_WIDTH: Final[int] = 20
DEFAULT_GRID_HEIGHT: Final[int] = 15
MIN_GRID_SIZE: Final[int] = 5
MAX_GRID_SIZE: Final[int] = 100


# =============================================================================
# Agent Configuration
# =============================================================================

DEFAULT_AGENT_COUNT: Final[int] = 10
MIN_AGENTS: Final[int] = 2
MAX_AGENTS_PER_GRID_RATIO: Final[float] = 0.5  # Max 50% of cells can have agents

# Initial agent resources
INITIAL_ENERGY: Final[int] = 100
INITIAL_RESOURCES: Final[int] = 50
MAX_ENERGY: Final[int] = 200
MAX_RESOURCES: Final[int] = 200

# Energy costs per action
ENERGY_COST_MOVE: Final[int] = 2
ENERGY_COST_ATTACK: Final[int] = 10
ENERGY_COST_COMMUNICATE: Final[int] = 1
ENERGY_COST_GATHER: Final[int] = 3
ENERGY_COST_IDLE: Final[int] = 1

# Resource gathering rates by role
GATHER_RATE_FARMER: Final[int] = 15
GATHER_RATE_DEFAULT: Final[int] = 5

# Trade configuration
TRADE_RESOURCE_MIN: Final[int] = 5
TRADE_RESOURCE_MAX: Final[int] = 30


# =============================================================================
# Trust and Alliance System
# =============================================================================

INITIAL_TRUST: Final[float] = 0.0
MAX_TRUST: Final[float] = 100.0
MIN_TRUST: Final[float] = -100.0

# Trust changes from interactions
TRUST_GAIN_TRADE: Final[float] = 10.0
TRUST_GAIN_HELP: Final[float] = 15.0
TRUST_GAIN_ALLIANCE_ACCEPT: Final[float] = 20.0
TRUST_LOSS_ATTACK: Final[float] = -30.0
TRUST_LOSS_THREAT: Final[float] = -10.0
TRUST_LOSS_BETRAYAL: Final[float] = -50.0
TRUST_DECAY_RATE: Final[float] = 0.5  # Per tick decay

# Alliance thresholds
ALLIANCE_TRUST_THRESHOLD: Final[float] = 50.0
ALLIANCE_DISSOLVE_THRESHOLD: Final[float] = 20.0

# Grievance system
GRIEVANCE_DECAY_RATE: Final[float] = 0.3
MAX_GRIEVANCE: Final[float] = 100.0
GRIEVANCE_ATTACK_THRESHOLD: Final[float] = 60.0


# =============================================================================
# Combat System
# =============================================================================

BASE_ATTACK_SUCCESS_RATE: Final[float] = 0.5
WARRIOR_ATTACK_BONUS: Final[float] = 0.2
ALLIANCE_DEFENSE_BONUS: Final[float] = 0.15

# Combat outcomes
DAMAGE_MIN: Final[int] = 10
DAMAGE_MAX: Final[int] = 30
INTIMIDATION_CHANCE: Final[float] = 0.3
RETREAT_ENERGY_COST: Final[int] = 5


# =============================================================================
# Message System
# =============================================================================

MAX_INBOX_SIZE: Final[int] = 20
MESSAGE_MISINTERPRET_CHANCE: Final[float] = 0.1  # 10% chance to misinterpret


# =============================================================================
# Simulation Configuration
# =============================================================================

DEFAULT_TICK_DELAY: Final[float] = 0.5  # Seconds between ticks
MIN_TICK_DELAY: Final[float] = 0.05
MAX_TICK_DELAY: Final[float] = 5.0

MAX_RECENT_EVENTS: Final[int] = 10  # Events to display in UI

# Starvation
STARVATION_THRESHOLD: Final[int] = 0
STARVATION_DAMAGE: Final[int] = 5


# =============================================================================
# Role Enumerations
# =============================================================================

class AgentRole(Enum):
    """Enumeration of possible agent roles in the simulation."""
    FARMER = auto()   # Excels at gathering resources
    TRADER = auto()   # Focuses on trade and communication
    WARRIOR = auto()  # Strong in combat
    LEADER = auto()   # Coordinates alliances and groups

    def get_symbol(self) -> str:
        """Return the ASCII symbol representing this role.

        Returns:
            str: A single-character ASCII symbol for the agent role
                ('F' for Farmer, 'T' for Trader, 'W' for Warrior, 'L' for Leader).
        """
        symbols = {
            AgentRole.FARMER: 'F',
            AgentRole.TRADER: 'T',
            AgentRole.WARRIOR: 'W',
            AgentRole.LEADER: 'L'
        }
        return symbols[self]


class MessageType(Enum):
    """Types of messages agents can send to each other."""
    TRADE_OFFER = auto()     # Propose a resource exchange
    HELP_REQUEST = auto()    # Ask for assistance
    THREAT = auto()          # Intimidate another agent
    ALLIANCE_INVITE = auto() # Propose forming an alliance
    RUMOR = auto()           # Share information about third parties


class ActionType(Enum):
    """Actions an agent can take during a simulation tick."""
    MOVE = auto()
    COMMUNICATE = auto()
    GATHER = auto()
    ATTACK = auto()
    FORM_ALLIANCE = auto()
    DO_NOTHING = auto()


class CombatOutcome(Enum):
    """Possible outcomes of a combat encounter."""
    ATTACKER_WINS = auto()
    DEFENDER_WINS = auto()
    RETREAT = auto()
    INTIMIDATION = auto()
    MUTUAL_DAMAGE = auto()


# =============================================================================
# Direction Vectors
# =============================================================================

# Movement directions: (dx, dy)
DIRECTIONS: Final[list[tuple[int, int]]] = [
    (0, -1),   # Up
    (0, 1),    # Down
    (-1, 0),   # Left
    (1, 0),    # Right
    (-1, -1),  # Up-Left
    (1, -1),   # Up-Right
    (-1, 1),   # Down-Left
    (1, 1),    # Down-Right
]


# =============================================================================
# ASCII Rendering
# =============================================================================

EMPTY_CELL: Final[str] = '.'
BORDER_HORIZONTAL: Final[str] = '─'
BORDER_VERTICAL: Final[str] = '│'
CORNER_TL: Final[str] = '┌'
CORNER_TR: Final[str] = '┐'
CORNER_BL: Final[str] = '└'
CORNER_BR: Final[str] = '┘'
