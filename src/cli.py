"""
Unichain CLI - Command-line interface for Uniswap V4 and ERC20 tokens.

A comprehensive CLI tool for interacting with Uniswap V4 pools and managing
ERC20 token operations on the Unichain network.
"""

import click
from typing import Optional
from rich.console import Console
from rich.table import Table
from rich.text import Text

from src.commands.balance import balance
from src.commands.liquidity import liquidity
from src.commands.approve import approve
from src.commands.pool import pool
from src.commands.fees import fees
from src.config import validate_config, DEFAULT_NETWORK, NETWORKS
from src.utils.display import InfoDisplay
from src.utils.logger import log_user_action, log_info, log_command_start, log_command_end
from src.utils.exceptions import handle_exceptions, ConfigurationError
from src.config.display_constants import VERSION_CONFIG, UI_SYMBOLS, DISPLAY_MESSAGES

console = Console()

@click.group()
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose logging')
@click.option('--network', '-n', default=DEFAULT_NETWORK, help=f'Network to use (default: {DEFAULT_NETWORK})')
@click.version_option(version=VERSION_CONFIG["CLI_VERSION"], prog_name=VERSION_CONFIG["PROGRAM_NAME"])
@click.pass_context
def main(ctx: click.Context, verbose: bool, network: str):
    """Unichain CLI - Interface for Uniswap V4 and ERC20 interactions."""
    
    # Initialize context
    ctx.ensure_object(dict)
    ctx.obj['verbose'] = verbose
    ctx.obj['network'] = network
    
    # Set verbose logging if requested
    if verbose:
        import os
        os.environ['LOG_LEVEL'] = 'DEBUG'
        log_info("Verbose logging enabled")
    
    # Validate configuration
    try:
        validate_config()
        log_info("Configuration validated")
    except Exception as e:
        raise ConfigurationError(f"Configuration validation failed: {str(e)}")
    
    # Log startup
    log_user_action("cli_startup", {
        "network": network, 
        "verbose": verbose,
        "default_network": DEFAULT_NETWORK
    })

@main.command()
@click.option('--network', '-n', help='Show info for specific network')
@handle_exceptions
def info(network: Optional[str]):
    """Show system and network information."""
    
    # Log command start with clear separator
    log_command_start("info", {"network": network or "all"})
    
    if network:
        # Show specific network info
        if network not in NETWORKS:
            available_networks = ', '.join(NETWORKS.keys())
            raise click.ClickException(
                f"Network '{network}' not found. "
                f"Available networks: {available_networks}"
            )
        
        network_data = NETWORKS[network]
        InfoDisplay.show_network_info(network, network_data)
        log_user_action("info_network_query", {"requested_network": network})
        
    else:
        # Show general info
        InfoDisplay.show_welcome_message()
        
        click.echo("\n🌐 Available Networks:")
        for net_name, net_data in NETWORKS.items():
            network_name = net_data.get('name', 'Unknown Network')
            chain_id = net_data.get('chain_id', 'Unknown')
            click.echo(f"   • {net_name}: {network_name} (Chain ID: {chain_id})")
        
        click.echo(f"\n💡 Use 'cli info --network <n>' for detailed network information")
        click.echo(f"💡 Use 'cli balance' to check your wallet balances")
        
        log_user_action("info_general_query", {"networks_available": len(NETWORKS)})
    log_command_end("info")

@main.command()
def version():
    """Display version information and system details."""
    console.print()
    
    # Create version info table
    table = Table(show_header=False, box=None, padding=(0, 2))
    table.add_column("Label", style="bold cyan")
    table.add_column("Value", style="green")
    
    table.add_row("Version", VERSION_CONFIG["CLI_VERSION"])
    table.add_row("Program", VERSION_CONFIG["PROGRAM_NAME"])
    table.add_row("Author", VERSION_CONFIG["AUTHOR"])
    
    console.print(table)
    console.print()
    
    # Display banner
    click.echo(DISPLAY_MESSAGES["CLI_BANNER"])
    
    # Log the version query
    log_user_action("version_query", {"cli_version": VERSION_CONFIG["CLI_VERSION"]})


# Register the balance command with the main CLI group
main.add_command(balance)

# Register the liquidity command with the main CLI group
main.add_command(liquidity)

# Register the approve command with the main CLI group
main.add_command(approve)

# Register the pool command with the main CLI group
main.add_command(pool)

# Register the fees command with the main CLI group
main.add_command(fees)


if __name__ == "__main__":
    main() 