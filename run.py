#!/usr/bin/env python3
"""
MicroSociety - Multi-Agent Society Simulation

A console-based simulation of autonomous agents interacting on a 2D ASCII grid.
Social order, alliances, and conflict emerge from local interactions.

Usage:
    python run.py [options]

Examples:
    python run.py                          # Run with defaults
    python run.py --seed 42                # Deterministic run
    python run.py --agents 20 --ticks 100  # Custom configuration
    python run.py --no-interactive         # Headless mode
"""

import argparse
import sys
import os

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from microsociety.simulation import Simulation, SimulationConfig
from microsociety.constants import (
    DEFAULT_GRID_WIDTH,
    DEFAULT_GRID_HEIGHT,
    DEFAULT_AGENT_COUNT,
    DEFAULT_TICK_DELAY,
)


def parse_arguments() -> argparse.Namespace:
    """Parse command line arguments.

    Returns:
        argparse.Namespace: Parsed command line arguments containing width,
            height, agents, seed, ticks, delay, no_interactive, and quiet.
    """
    parser = argparse.ArgumentParser(
        description="MicroSociety - Multi-Agent Society Simulation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                          Run with default settings
  %(prog)s --seed 42                Run with fixed random seed
  %(prog)s --agents 20 --width 30   Larger simulation
  %(prog)s --ticks 100 --no-interactive  Headless batch run
        """
    )
    
    parser.add_argument(
        '--width', '-W',
        type=int,
        default=DEFAULT_GRID_WIDTH,
        help=f'Grid width (default: {DEFAULT_GRID_WIDTH})'
    )
    
    parser.add_argument(
        '--height', '-H',
        type=int,
        default=DEFAULT_GRID_HEIGHT,
        help=f'Grid height (default: {DEFAULT_GRID_HEIGHT})'
    )
    
    parser.add_argument(
        '--agents', '-a',
        type=int,
        default=DEFAULT_AGENT_COUNT,
        help=f'Number of agents (default: {DEFAULT_AGENT_COUNT})'
    )
    
    parser.add_argument(
        '--seed', '-s',
        type=int,
        default=None,
        help='Random seed for deterministic runs (default: random)'
    )
    
    parser.add_argument(
        '--ticks', '-t',
        type=int,
        default=0,
        help='Maximum ticks to run (default: 0 = unlimited)'
    )
    
    parser.add_argument(
        '--delay', '-d',
        type=float,
        default=DEFAULT_TICK_DELAY,
        help=f'Delay between ticks in seconds (default: {DEFAULT_TICK_DELAY})'
    )
    
    parser.add_argument(
        '--no-interactive',
        action='store_true',
        help='Run without interactive display (headless mode)'
    )
    
    parser.add_argument(
        '--quiet', '-q',
        action='store_true',
        help='Suppress output in headless mode'
    )
    
    return parser.parse_args()


def validate_arguments(args: argparse.Namespace) -> bool:
    """Validate command line arguments.

    Args:
        args: Parsed command line arguments to validate.

    Returns:
        bool: True if all arguments are valid, False otherwise.
            Prints error messages to stderr for invalid arguments.
    """
    errors = []
    
    if args.width < 5 or args.width > 100:
        errors.append(f"Width must be between 5 and 100 (got {args.width})")
    
    if args.height < 5 or args.height > 100:
        errors.append(f"Height must be between 5 and 100 (got {args.height})")
    
    if args.agents < 2:
        errors.append(f"Must have at least 2 agents (got {args.agents})")
    
    max_agents = int(args.width * args.height * 0.5)
    if args.agents > max_agents:
        errors.append(
            f"Too many agents for grid size. Maximum: {max_agents} "
            f"(got {args.agents})"
        )
    
    if args.delay < 0.05 or args.delay > 5.0:
        errors.append(f"Delay must be between 0.05 and 5.0 (got {args.delay})")
    
    if errors:
        for error in errors:
            print(f"Error: {error}", file=sys.stderr)
        return False
    
    return True


def print_banner() -> None:
    """Print the startup banner.

    Displays an ASCII art banner with the MicroSociety title
    and tagline to the console.
    """
    banner = """
╔═══════════════════════════════════════════════════════════════════╗
║                                                                   ║
║   ███╗   ███╗██╗ ██████╗██████╗  ██████╗                         ║
║   ████╗ ████║██║██╔════╝██╔══██╗██╔═══██╗                        ║
║   ██╔████╔██║██║██║     ██████╔╝██║   ██║                        ║
║   ██║╚██╔╝██║██║██║     ██╔══██╗██║   ██║                        ║
║   ██║ ╚═╝ ██║██║╚██████╗██║  ██║╚██████╔╝                        ║
║   ╚═╝     ╚═╝╚═╝ ╚═════╝╚═╝  ╚═╝ ╚═════╝                         ║
║                                                                   ║
║   ███████╗ ██████╗  ██████╗██╗███████╗████████╗██╗   ██╗         ║
║   ██╔════╝██╔═══██╗██╔════╝██║██╔════╝╚══██╔══╝╚██╗ ██╔╝         ║
║   ███████╗██║   ██║██║     ██║█████╗     ██║    ╚████╔╝          ║
║   ╚════██║██║   ██║██║     ██║██╔══╝     ██║     ╚██╔╝           ║
║   ███████║╚██████╔╝╚██████╗██║███████╗   ██║      ██║            ║
║   ╚══════╝ ╚═════╝  ╚═════╝╚═╝╚══════╝   ╚═╝      ╚═╝            ║
║                                                                   ║
║         Multi-Agent Society Simulation                            ║
║                                                                   ║
╚═══════════════════════════════════════════════════════════════════╝
    """
    print(banner)


def run_interactive(simulation: Simulation) -> None:
    """Run the simulation in interactive mode.

    Args:
        simulation: The initialized simulation instance to run.
            Displays real-time updates to the console.
    """
    print("\nStarting simulation...")
    print("Press Ctrl+C to stop\n")
    
    simulation.run(interactive=True)


def run_headless(simulation: Simulation, ticks: int, quiet: bool) -> None:
    """Run the simulation in headless mode.

    Args:
        simulation: The initialized simulation instance to run.
        ticks: Number of ticks to run the simulation.
        quiet: If True, suppress all output. If False, print
            progress and summary at completion.
    """
    if not quiet:
        print(f"Running headless simulation for {ticks} ticks...")
    
    simulation.run_headless(ticks)
    
    if not quiet:
        summary = simulation.get_summary()
        print("\n=== Simulation Complete ===")
        print(f"Final tick: {summary['tick']}")
        print(f"Survivors: {summary['living_agents']}")
        print(f"Deaths: {summary['dead_agents']}")
        print(f"Active alliances: {summary['alliances']}")
        print(f"Total events: {summary['events']}")


def main() -> int:
    """Main entry point.

    Parses arguments, validates configuration, initializes the simulation,
    and runs it in either interactive or headless mode.

    Returns:
        int: Exit code. 0 for success, 1 for validation errors.
    """
    args = parse_arguments()
    
    if not validate_arguments(args):
        return 1
    
    # Create configuration
    config = SimulationConfig(
        width=args.width,
        height=args.height,
        num_agents=args.agents,
        seed=args.seed,
        tick_delay=args.delay,
        max_ticks=args.ticks
    )
    
    # Create simulation
    simulation = Simulation(config)
    
    # Print banner for interactive mode
    if not args.no_interactive:
        print_banner()
        print(f"Configuration:")
        print(f"  Grid: {args.width}x{args.height}")
        print(f"  Agents: {args.agents}")
        print(f"  Seed: {args.seed if args.seed else 'random'}")
        print(f"  Max ticks: {args.ticks if args.ticks > 0 else 'unlimited'}")
        print()
    
    # Initialize
    simulation.initialize()
    
    # Run
    try:
        if args.no_interactive:
            if args.ticks <= 0:
                print("Error: --ticks required for --no-interactive mode",
                      file=sys.stderr)
                return 1
            run_headless(simulation, args.ticks, args.quiet)
        else:
            run_interactive(simulation)
    except KeyboardInterrupt:
        print("\n\nSimulation interrupted by user.")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
