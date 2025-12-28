# MicroSociety Usage Guide

This guide covers how to use the MicroSociety simulation effectively.

## Table of Contents

1. [Installation](#installation)
2. [Basic Usage](#basic-usage)
3. [Command Line Options](#command-line-options)
4. [Understanding the Display](#understanding-the-display)
5. [Simulation Mechanics](#simulation-mechanics)
6. [Running Experiments](#running-experiments)
7. [Troubleshooting](#troubleshooting)

## Installation

### Prerequisites

- Python 3.11 or higher
- pip package manager

### Setup

```bash
# Clone the repository
git clone <repository-url>
cd ascii-ant-hill

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
.\venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt
```

### Verify Installation

```bash
# Run a quick test
python run.py --ticks 5 --no-interactive

# Run unit tests
pytest tests/ -v
```

## Basic Usage

### Interactive Mode (Default)

```bash
python run.py
```

This starts the simulation with:
- 20x15 grid
- 10 agents (balanced roles)
- Random seed
- 0.5 second delay between ticks

The simulation runs until:
- You press `Ctrl+C`
- Only 1 agent remains
- Maximum ticks reached (if specified)

### Headless Mode

For batch processing or analysis:

```bash
python run.py --ticks 100 --no-interactive --seed 42
```

This runs 100 ticks without display, then prints a summary.

### Quiet Mode

For scripting:

```bash
python run.py --ticks 100 --no-interactive --quiet --seed 42
echo $?  # Exit code 0 = success
```

## Command Line Options

| Option | Short | Type | Default | Description |
|--------|-------|------|---------|-------------|
| `--width` | `-W` | int | 20 | Grid width (5-100) |
| `--height` | `-H` | int | 15 | Grid height (5-100) |
| `--agents` | `-a` | int | 10 | Number of agents (2+) |
| `--seed` | `-s` | int | random | Random seed |
| `--ticks` | `-t` | int | 0 | Max ticks (0=unlimited) |
| `--delay` | `-d` | float | 0.5 | Tick delay in seconds |
| `--no-interactive` | | flag | false | Disable display |
| `--quiet` | `-q` | flag | false | Suppress output |

### Examples

```bash
# Large simulation
python run.py --width 40 --height 30 --agents 30

# Fast simulation
python run.py --delay 0.1

# Reproducible run
python run.py --seed 12345

# Analysis run
python run.py --ticks 500 --no-interactive --seed 42

# Custom configuration
python run.py -W 25 -H 20 -a 15 -s 999 -t 200
```

## Understanding the Display

### Main Display Layout

```
╔══ MicroSociety Simulation ══╗  Tick:    42  |  Status: RUNNING  |  Speed: 1.0x

┌────────────────────┐
│..F.......T.........│
│.....W........L.....│
│..........F.........│
│.T.......X....W.....│
│.........F..........│
└────────────────────┘

─── Statistics ───
Population: 8 alive, 1 dead
Alliances: 2 active
Avg Energy: 75.4  |  Avg Resources: 62.1
Roles: F:3 T:2 W:2 L:1

─── Recent Events ───
  [ 40] Agent 3 gathered 15 resources
  [ 41] Agent 5 attacked Agent 7
  [ 42] Agent 7 died: combat

─── Legend ───
F=Farmer  T=Trader  W=Warrior  L=Leader  X=Dead  .=Empty
```

### Grid Symbols

| Symbol | Meaning |
|--------|---------|
| `.` | Empty cell |
| `F` | Farmer (alive) |
| `T` | Trader (alive) |
| `W` | Warrior (alive) |
| `L` | Leader (alive) |
| `X` | Dead agent |

### Statistics Panel

- **Population**: Living vs dead agents
- **Alliances**: Number of active alliance pairs
- **Avg Energy**: Mean energy across living agents
- **Avg Resources**: Mean resources across living agents
- **Roles**: Count of each role type

### Events Panel

Shows the 10 most recent significant events:
- Agent spawns
- Movements
- Resource gathering
- Attacks and combat results
- Alliance formations/dissolutions
- Deaths

## Simulation Mechanics

### Agent Lifecycle

1. **Spawn**: Agents start with 100 energy, 50 resources
2. **Each Tick**:
   - Receive and process messages
   - Decide on one action
   - Pay energy cost
   - Execute action
3. **Survival**: Lose 1 resource per tick; starvation at 0 resources
4. **Death**: Energy reaches 0

### Actions and Costs

| Action | Energy Cost | Description |
|--------|-------------|-------------|
| Move | 2 | Move to adjacent cell |
| Gather | 3 | Collect resources |
| Communicate | 1 | Send a message |
| Attack | 10 | Attack adjacent agent |
| Do Nothing | 1 | Rest |

### Resource Gathering

- **Farmers**: Gather 15 resources per action
- **Others**: Gather 5 resources per action

### Trust System

Trust ranges from -100 to +100:

| Trust Level | Meaning |
|-------------|---------|
| -100 to -50 | Hostile |
| -50 to 0 | Distrustful |
| 0 to 50 | Neutral/Friendly |
| 50+ | Allied (can form alliance) |

### Alliance Rules

- Form when trust ≥ 50
- Dissolve when trust < 20
- Allies gain defense bonuses in combat
- Attacking an ally is betrayal (-50 trust)

### Combat Outcomes

| Outcome | Effect |
|---------|--------|
| Attacker Wins | Defender takes 12-36 damage |
| Defender Wins | Attacker takes 8-24 damage |
| Mutual Damage | Both take 6-18 damage |
| Intimidation | No damage, trust affected |
| Retreat | Defender escapes |

## Running Experiments

### Comparing Seeds

```bash
# Run multiple seeds and compare
for seed in 1 2 3 4 5; do
    python run.py --ticks 200 --no-interactive --seed $seed
done
```

### Parameter Sweeps

```bash
# Test different agent counts
for agents in 5 10 15 20 25; do
    echo "Testing $agents agents..."
    python run.py --agents $agents --ticks 100 --no-interactive --seed 42
done
```

### Collecting Data

The simulation prints a summary at the end:

```
=== Simulation Complete ===
Final tick: 100
Survivors: 7
Deaths: 3
Active alliances: 2
Total events: 847
```

### Reproducibility

Always use `--seed` for reproducible experiments:

```bash
# These will produce identical results
python run.py --seed 42 --ticks 50 --no-interactive
python run.py --seed 42 --ticks 50 --no-interactive
```

## Troubleshooting

### Common Issues

#### "Too many agents for grid size"

The simulation limits agents to 50% of grid cells:

```bash
# Maximum agents = width * height * 0.5
# For 10x10 grid: max 50 agents
python run.py --width 10 --height 10 --agents 50  # OK
python run.py --width 10 --height 10 --agents 60  # Error
```

#### Display Issues on Windows

If the display doesn't render correctly:
- Use Windows Terminal instead of cmd.exe
- Enable UTF-8: `chcp 65001`

#### Simulation Ends Too Quickly

If agents die quickly:
- Increase agent count: `--agents 20`
- Reduce grid size to force interactions
- Check if starvation is the cause (low resources)

#### Simulation Runs Forever

Add a tick limit:
```bash
python run.py --ticks 500
```

### Performance Tips

For large simulations:

1. **Use headless mode** for faster execution
2. **Increase tick delay** if display is choppy
3. **Reduce grid size** for more interactions

### Getting Help

```bash
python run.py --help
```

## Examples

### Scenario: Small Conflict

Few agents in small space = frequent conflict:
```bash
python run.py --width 8 --height 8 --agents 8 --seed 100
```

### Scenario: Large Society

Many agents with room to spread:
```bash
python run.py --width 50 --height 40 --agents 40 --delay 0.2
```

### Scenario: Quick Test

Fast 20-tick test:
```bash
python run.py --ticks 20 --delay 0.1 --seed 42
```

### Scenario: Long Analysis

Extended headless run:
```bash
python run.py --ticks 1000 --no-interactive --seed 12345
```
