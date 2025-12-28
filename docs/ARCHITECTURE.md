# MicroSociety Architecture

This document describes the architecture and design of the MicroSociety simulation.

## Design Philosophy

MicroSociety follows several core principles:

1. **Decentralized Decision Making**: No global controller; agents act autonomously
2. **Message-Based Communication**: Agents interact only through explicit messages
3. **Local State Only**: Agents make decisions based on local information
4. **Deterministic Behavior**: Given a seed, simulations are fully reproducible
5. **Emergent Complexity**: Complex behaviors arise from simple rules

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         Simulation                               │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────────┐ │
│  │  World   │  │ Decision │  │  Combat  │  │  Event Logger    │ │
│  │  (Grid)  │  │  Engine  │  │  System  │  │                  │ │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────────┬─────────┘ │
│       │             │             │                  │           │
│       └─────────────┴─────────────┴──────────────────┘           │
│                              │                                    │
│       ┌──────────────────────┼──────────────────────┐            │
│       │                      │                      │            │
│  ┌────┴────┐  ┌──────────────┴────────────┐  ┌─────┴────┐       │
│  │  Agent  │  │     Agent Behaviors       │  │ Messages │       │
│  │  Base   │  │ (Farmer/Trader/Warrior/   │  │          │       │
│  │         │  │  Leader)                  │  │          │       │
│  └─────────┘  └───────────────────────────┘  └──────────┘       │
└─────────────────────────────────────────────────────────────────┘
```

## Core Components

### 1. Simulation (`simulation.py`)

The main orchestrator that manages the simulation lifecycle:

```python
class Simulation:
    - config: SimulationConfig
    - world: World
    - combat_system: CombatSystem
    - decision_engine: DecisionEngine
    - event_logger: EventLogger
    - renderer: ASCIIRenderer
```

**Responsibilities:**
- Initialize the world and agents
- Execute the main simulation loop
- Coordinate subsystems
- Handle simulation controls (pause, speed, stop)

**Tick Execution Order:**
1. Process agent inboxes
2. Make decisions and execute actions
3. Apply starvation and decay
4. Clean up dead agents
5. Log events

### 2. World (`world.py`)

The 2D grid environment:

```python
class World:
    - width, height: int
    - agents: dict[int, Agent]
    - _grid: list[list[Optional[int]]]
```

**Responsibilities:**
- Manage agent positions
- Validate movement and placement
- Provide spatial queries
- Track agent population

### 3. Agent (`agents/base.py`)

The autonomous entity in the simulation:

```python
class Agent:
    - id: int
    - role: AgentRole
    - x, y: int
    - energy, resources: int
    - trust_map: dict[int, float]
    - alliances: set[int]
    - grievances: dict[int, float]
    - inbox: deque[Message]
```

**State Management:**
- Trust relationships decay over time
- Grievances decay but can accumulate
- Alliances dissolve when trust drops
- Energy depletes with actions
- Resources are consumed for survival

### 4. Role Behaviors

Each role has a dedicated behavior module:

| Role | File | Primary Focus |
|------|------|---------------|
| Farmer | `farmer.py` | Resource gathering, safety |
| Trader | `trader.py` | Communication, negotiation |
| Warrior | `warrior.py` | Combat, protection |
| Leader | `leader.py` | Alliances, coordination |

**Behavior Interface:**
```python
@staticmethod
def decide_action(agent: Agent, world: World) -> tuple[ActionType, Optional[dict]]

@staticmethod
def process_message(agent: Agent, message: Message, world: World) -> float
```

### 5. Decision Engine (`systems/decision.py`)

Routes agent decisions through appropriate behavior modules:

```python
class DecisionEngine:
    def get_agent_decision(agent: Agent) -> tuple[ActionType, Optional[dict]]
    def process_agent_inbox(agent: Agent) -> list[tuple[int, float]]
    def create_message_from_params(sender, params, tick) -> Optional[Message]
```

### 6. Combat System (`systems/combat.py`)

Resolves combat encounters:

```python
class CombatSystem:
    def resolve_combat(attacker, defender, world) -> CombatResult
```

**Combat Factors:**
- Role bonuses (Warriors attack better)
- Energy levels
- Alliance defense bonus
- Grievance motivation

**Outcomes:**
- `ATTACKER_WINS`: Attacker deals damage
- `DEFENDER_WINS`: Defender repels and damages attacker
- `MUTUAL_DAMAGE`: Both take damage
- `INTIMIDATION`: No damage, psychological effect
- `RETREAT`: Defender escapes

### 7. Message System (`messages.py`)

Structured communication between agents:

```python
class Message:
    - sender_id: int
    - receiver_id: int
    - message_type: MessageType
    - content: dict
    - tick: int
    - read: bool
```

**Factory Functions:**
- `create_trade_offer()`
- `create_help_request()`
- `create_threat()`
- `create_alliance_invite()`
- `create_rumor()`

### 8. Event Logger (`systems/events.py`)

Records simulation events:

```python
class EventLogger:
    def log(event: SimulationEvent)
    def get_recent_events() -> list[SimulationEvent]
    def get_events_for_tick(tick: int) -> list[SimulationEvent]
```

### 9. Renderer (`renderer.py`)

ASCII visualization:

```python
class ASCIIRenderer:
    def render(tick, paused, speed) -> str
    def display(tick, paused, speed, clear)
```

## Data Flow

### Simulation Loop

```
┌─────────────────────────────────────────────────────────┐
│                    Each Tick                             │
│                                                          │
│  1. Process Inboxes                                      │
│     ┌─────────────────────────────────────────────────┐ │
│     │ For each agent:                                  │ │
│     │   - Read unread messages                        │ │
│     │   - Update trust based on message type          │ │
│     │   - Update grievances                           │ │
│     │   - Mark messages as read                       │ │
│     └─────────────────────────────────────────────────┘ │
│                                                          │
│  2. Execute Actions                                      │
│     ┌─────────────────────────────────────────────────┐ │
│     │ For each living agent:                          │ │
│     │   - Decide action via behavior module           │ │
│     │   - Pay energy cost                             │ │
│     │   - Execute action (move/gather/attack/etc.)    │ │
│     │   - Log event                                   │ │
│     └─────────────────────────────────────────────────┘ │
│                                                          │
│  3. Apply Decay                                          │
│     ┌─────────────────────────────────────────────────┐ │
│     │ For each agent:                                  │ │
│     │   - Apply starvation damage if no resources     │ │
│     │   - Decay trust values toward zero              │ │
│     │   - Decay grievances                            │ │
│     │   - Check alliance status                       │ │
│     │   - Clear read messages                         │ │
│     └─────────────────────────────────────────────────┘ │
│                                                          │
│  4. Cleanup                                              │
│     ┌─────────────────────────────────────────────────┐ │
│     │ - Clear dead agents from grid                   │ │
│     │ - Log deaths                                    │ │
│     └─────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘
```

### Message Flow

```
Sender Agent                            Receiver Agent
     │                                        │
     │ 1. decide_action() returns            │
     │    COMMUNICATE action                  │
     │                                        │
     │ 2. create_message_from_params()       │
     │                                        │
     │ 3. receiver.receive_message()         │
     │ ──────────────────────────────────────>│
     │                                        │
     │                     4. Next tick:      │
     │                        process_inbox() │
     │                                        │
     │                     5. Update trust    │
     │                                        │
     │                     6. decide_action() │
     │                        (may respond)   │
```

## Trust and Alliance System

### Trust Dynamics

```
Trust Score: [-100, +100]

Initial: 0 (neutral)

Increases:
  +10  Trade completed
  +15  Help provided
  +20  Alliance accepted

Decreases:
  -30  Attacked
  -10  Threatened
  -50  Betrayed (attacked while allied)

Decay:
  Trust moves toward 0 by 0.5 per tick
```

### Alliance Formation

```
Trust Threshold: 50
Dissolve Threshold: 20

┌──────────────────────────────────────────────────┐
│                                                  │
│   Trust < 20          20-50           > 50       │
│   ─────────          ─────────       ─────────   │
│   Cannot ally        Cannot form     Can form    │
│   Alliance dissolves new alliance    alliance    │
│                                                  │
└──────────────────────────────────────────────────┘
```

## Determinism

The simulation is fully deterministic:

1. **Single RNG**: All randomness uses a shared `random.Random` instance
2. **Seeded Initialization**: The RNG is initialized with a user-provided or random seed
3. **Consistent Order**: Agents are processed in shuffled but deterministic order
4. **No External State**: No reliance on system time or external factors

This enables:
- Reproducible experiments
- Bug reproduction
- Comparative analysis

## Memory Model

### Agent Memory
- Trust map persists entire simulation
- Grievances persist but decay
- Inbox has limited capacity (20 messages)
- No explicit "memory" of past events

### World State
- Grid tracks current positions only
- Dead agents kept in dictionary (for statistics)
- Event logger maintains history

## Extension Points

### Adding New Roles

1. Create new behavior module in `agents/`
2. Add role to `AgentRole` enum
3. Add symbol mapping in `get_symbol()`
4. Register in `DecisionEngine`

### Adding New Message Types

1. Add to `MessageType` enum
2. Create factory function in `messages.py`
3. Handle in behavior modules' `process_message()`
4. Update `DecisionEngine.create_message_from_params()`

### Adding New Actions

1. Add to `ActionType` enum
2. Add energy cost in constants
3. Implement in `Simulation._execute_*` method
4. Use in behavior modules

## Performance Considerations

- Grid lookup is O(1)
- Agent iteration is O(n)
- Spatial queries are O(radius²)
- Message processing is O(inbox_size)

For large simulations (100+ agents), consider:
- Reducing check radius for behaviors
- Increasing tick delay
- Running headless for analysis
