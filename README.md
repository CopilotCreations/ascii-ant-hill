# MicroSociety

A console-based multi-agent society simulation where autonomous agents interact on a 2D ASCII grid. Social order, alliances, and conflict emerge from local interactions without centralized control.

![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)

## Overview

MicroSociety simulates a society of tiny programs interacting on a 2D grid. Each agent has:
- A **role** (Farmer, Trader, Warrior, Leader)
- **Resources** and **energy**
- **Trust relationships** with other agents
- **Alliances** and **grievances**
- An **inbox** for message-based communication

Agents make decisions based solely on local information and messages they receive. There is no global controller - emergent behaviors arise from individual agent interactions.

## Features

- **Autonomous Agents**: Four distinct roles with unique behaviors
- **Message-Based Communication**: Trade offers, threats, help requests, alliance invites, rumors
- **Trust System**: Dynamic trust relationships that evolve over time
- **Alliance Formation**: Agents form and dissolve alliances based on trust
- **Conflict Resolution**: Probabilistic combat with multiple outcomes
- **ASCII Visualization**: Real-time grid display in the terminal
- **Deterministic Simulation**: Reproducible runs with seed values

## Quick Start

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd ascii-ant-hill

# Install dependencies
pip install -r requirements.txt
```

### Running the Simulation

```bash
# Run with defaults
python run.py

# Run with specific settings
python run.py --agents 20 --width 30 --height 20 --seed 42

# Run headless for analysis
python run.py --ticks 100 --no-interactive --seed 42
```

### Controls (Interactive Mode)

- `Ctrl+C`: Stop simulation
- The simulation runs automatically until stopped or end conditions are met

## Agent Roles

### 🌾 Farmer (F)
- Excels at gathering resources
- Avoids conflict, prefers cooperation
- Trades surplus resources
- Flees from threatening agents

### 📦 Trader (T)
- Focuses on communication and negotiation
- Builds networks of trusted partners
- Spreads rumors to influence social dynamics
- Avoids combat at all costs

### ⚔️ Warrior (W)
- Strong in combat with attack bonuses
- Attacks agents with high grievances
- Protects allied agents
- Uses intimidation tactics

### 👑 Leader (L)
- Coordinates groups and alliances
- Forms strategic alliances
- Mediates conflicts between allies
- Spreads positive rumors about allies

## Message Types

| Type | Description |
|------|-------------|
| `TRADE_OFFER` | Propose resource exchange |
| `HELP_REQUEST` | Ask for assistance |
| `THREAT` | Intimidate another agent |
| `ALLIANCE_INVITE` | Propose forming an alliance |
| `RUMOR` | Share information about third parties |

## Emergent Behaviors

The simulation produces emergent social dynamics:

1. **Alliance Clusters**: Agents naturally form groups based on positive interactions
2. **Resource Pooling**: Allied farmers tend to concentrate in safe areas
3. **Protection Dynamics**: Warriors gravitate toward allies under threat
4. **Information Networks**: Traders create webs of trust and influence
5. **Conflict Escalation**: Grievances compound, leading to revenge cycles
6. **Trust Decay**: Inactive relationships weaken over time
7. **Betrayal Consequences**: Alliance betrayal creates lasting grievances

## Configuration Options

| Option | Default | Description |
|--------|---------|-------------|
| `--width` | 20 | Grid width |
| `--height` | 15 | Grid height |
| `--agents` | 10 | Number of agents |
| `--seed` | random | RNG seed for reproducibility |
| `--ticks` | unlimited | Max ticks to run |
| `--delay` | 0.5 | Seconds between ticks |
| `--no-interactive` | false | Run without display |
| `--quiet` | false | Suppress output |

## Example Output

```
╔══ MicroSociety Simulation ══╗  Tick:    42  |  Status: RUNNING  |  Speed: 1.0x

┌────────────────────┐
│..........F.........│
│.....T........W.....│
│..F......L..........│
│..........F.....T...│
│.........W..........│
└────────────────────┘

─── Statistics ───
Population: 8 alive, 2 dead
Alliances: 3 active
Avg Energy: 75.4  |  Avg Resources: 62.1
Roles: F:3 T:2 W:2 L:1

─── Recent Events ───
  [ 40] Agent 3 gathered 15 resources
  [ 41] Agent 5 attacked Agent 7
  [ 42] Alliance formed: Council of 4 (Agents 4 & 6)

─── Legend ───
F=Farmer  T=Trader  W=Warrior  L=Leader  X=Dead  .=Empty
```

## Project Structure

```
ascii-ant-hill/
├── run.py                  # CLI entrypoint
├── requirements.txt        # Dependencies
├── .env.example           # Environment config template
├── .gitignore
│
├── .github/workflows/     # CI/CD
│   └── ci.yml
│
├── src/microsociety/      # Source code
│   ├── __init__.py
│   ├── constants.py       # Configuration constants
│   ├── messages.py        # Message system
│   ├── world.py           # Grid world
│   ├── renderer.py        # ASCII renderer
│   ├── simulation.py      # Main engine
│   │
│   ├── agents/            # Agent implementations
│   │   ├── base.py        # Base Agent class
│   │   ├── farmer.py      # Farmer behavior
│   │   ├── trader.py      # Trader behavior
│   │   ├── warrior.py     # Warrior behavior
│   │   └── leader.py      # Leader behavior
│   │
│   └── systems/           # Game systems
│       ├── combat.py      # Combat resolution
│       ├── decision.py    # Decision engine
│       └── events.py      # Event logging
│
├── tests/                 # Unit tests
│   ├── test_agent.py
│   ├── test_world.py
│   ├── test_messages.py
│   ├── test_combat.py
│   ├── test_events.py
│   ├── test_simulation.py
│   └── test_behaviors.py
│
└── docs/                  # Documentation
    ├── ARCHITECTURE.md
    ├── USAGE.md
    └── SUGGESTIONS.md
```

## Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ -v --cov=src/microsociety --cov-report=term-missing

# Run specific test file
pytest tests/test_agent.py -v
```

## License

MIT License - see LICENSE for details.

## Contributing

Contributions are welcome! Please read the documentation in `docs/` for architecture details and coding guidelines.
