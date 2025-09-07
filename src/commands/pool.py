"""
Pool command for checking Uniswap V3 pool existence.

This command allows users to check if specific Uniswap V3 pools exist
on the current network and get detailed pool information.
"""

import click
from typing import Optional, List
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

from src.core.pools.v3_pool_checker import get_v3_pool_checker
from src.config import NETWORKS
from src.config.constants import FEE_TIERS
from src.config.display_constants import UI_SYMBOLS
from src.utils.logger import log_command_start, log_command_end, log_user_action
from src.utils.exceptions import handle_exceptions, PoolError, NetworkError

console = Console()

@click.group()
def pool():
    """Check Uniswap V3 pool existence and information."""
    pass

@pool.command()
@click.option('--token0', '-t0', required=True, help='Address or symbol of the first token')
@click.option('--token1', '-t1', required=True, help='Address or symbol of the second token')
@click.option('--fee', '-f', type=int, help='Fee tier (500, 3000, 10000). If not specified, checks all tiers')
@click.option('--network', '-n', help='Network to check (default: from context)')
@click.pass_context
@handle_exceptions
def exists(ctx: click.Context, token0: str, token1: str, fee: Optional[int], network: Optional[str]):
    """
    Check if a Uniswap V3 pool exists for the given token pair.
    
    Examples:
        cli pool exists --token0 WETH --token1 USDC --fee 3000
        cli pool exists -t0 0x4200000000000000000000000000000000000006 -t1 0x31d0220469e10c4E71834a79b1f276d740d3768F
        cli pool exists --token0 ETH --token1 USDC  # Checks all fee tiers
    """
    log_command_start("pool_exists", {"token0": token0, "token1": token1, "fee": fee})
    
    # Use network from context if not specified
    current_network = network or ctx.obj.get('network', 'testnet')
    
    console.print(f"{UI_SYMBOLS['SEARCH']} Checking V3 Pool Existence")
    console.print(f"{UI_SYMBOLS['NETWORK']} Network: {current_network}")
    console.print(f"{UI_SYMBOLS['TOKENS']} Pair: {token0}/{token1}")
    
    try:
        # Get pool checker for the network
        pool_checker = get_v3_pool_checker(current_network)
        
        # Resolve token addresses from symbols if needed
        token0_address = resolve_token_address(token0, current_network)
        token1_address = resolve_token_address(token1, current_network)
        
        if fee is not None:
            # Check single fee tier
            result = pool_checker.get_pool_info(token0_address, token1_address, fee)
            results = [result]
        else:
            # Check all fee tiers
            results = pool_checker.check_multiple_pools(token0_address, token1_address)
        
        # Display results
        display_pool_results(results, token0, token1, current_network)
        
        log_user_action("pool_exists_checked", {
            "token0": token0,
            "token1": token1,
            "fee": fee,
            "network": current_network,
            "pools_found": sum(1 for r in results if r.get("exists", False))
        })
        
    except Exception as e:
        console.print(f"{UI_SYMBOLS['ERROR']} Error checking pool existence: {str(e)}", style="red")
        raise
    
    log_command_end("pool_exists")

@pool.command()
@click.option('--network', '-n', help='Network to check (default: from context)')
@click.pass_context
@handle_exceptions
def info(ctx: click.Context, network: Optional[str]):
    """
    Display information about Uniswap V3 configuration for the current network.
    """
    log_command_start("pool_info", {"network": network})
    
    # Use network from context if not specified
    current_network = network or ctx.obj.get('network', 'testnet')
    
    console.print(f"{UI_SYMBOLS['INFO']} Uniswap V3 Network Information")
    
    try:
        network_config = NETWORKS.get(current_network)
        if not network_config:
            raise NetworkError(f"Network '{current_network}' not found in configuration")
        
        # Create info table
        info_table = Table(
            title=f"Uniswap V3 Configuration - {network_config['name']}",
            show_header=True,
            header_style="bold cyan",
            border_style="blue"
        )
        
        info_table.add_column("Property", style="cyan", width=25)
        info_table.add_column("Value", style="white", width=50)
        
        # Add network information
        info_table.add_row("Network Name", network_config['name'])
        info_table.add_row("Chain ID", str(network_config['chain_id']))
        info_table.add_row("RPC URL", network_config['rpc_url'])
        info_table.add_row("Explorer", network_config.get('explorer_url', 'N/A'))
        
        # Add V3 specific information
        v3_factory = network_config.get('v3_factory_address')
        if v3_factory:
            info_table.add_row("V3 Factory", v3_factory)
        else:
            info_table.add_row("V3 Factory", "[red]Not configured[/red]")
        
        info_table.add_row("Wrapped Native", network_config.get('wrapped_native', 'N/A'))
        
        console.print(info_table)
        
        # Display fee tiers
        fee_table = Table(
            title="Supported Fee Tiers",
            show_header=True,
            header_style="bold green",
            border_style="green"
        )
        
        fee_table.add_column("Fee (bps)", style="green", width=15)
        fee_table.add_column("Percentage", style="white", width=15)
        fee_table.add_column("Tick Spacing", style="cyan", width=15)
        fee_table.add_column("Description", style="dim", width=20)
        
        for fee_bps, fee_info in FEE_TIERS.items():
            fee_table.add_row(
                str(fee_bps),
                fee_info["name"],
                str(fee_info["tick_spacing"]),
                "Standard" if fee_bps == 3000 else "Low" if fee_bps == 500 else "High"
            )
        
        console.print(fee_table)
        
        log_user_action("pool_info_displayed", {"network": current_network})
        
    except Exception as e:
        console.print(f"{UI_SYMBOLS['ERROR']} Error displaying pool info: {str(e)}", style="red")
        raise
    
    log_command_end("pool_info")

def resolve_token_address(token: str, network: str) -> str:
    """
    Resolve a token symbol to its address, or return the address if already provided.
    """
    # If it's already an address, return it
    if token.startswith('0x') and len(token) == 42:
        return token
    
    # Handle ETH specially
    if token.upper() == 'ETH':
        return NETWORKS[network].get('wrapped_native', '0x0000000000000000000000000000000000000000')
    
    # Look up token in network configuration
    network_config = NETWORKS.get(network, {})
    tokens = network_config.get('tokens', {})
    
    for token_symbol, token_info in tokens.items():
        if token_symbol.upper() == token.upper():
            return token_info['address']
    
    # If not found, assume it's an address
    return token

def display_pool_results(results: List[dict], token0: str, token1: str, network: str):
    """Display pool existence results in a formatted table."""
    
    # Create results table
    results_table = Table(
        title=f"{UI_SYMBOLS['POOL']} Pool Existence Results - {token0}/{token1}",
        show_header=True,
        header_style="bold cyan",
        border_style="blue"
    )
    
    results_table.add_column("Fee Tier", style="cyan", width=12)
    results_table.add_column("Percentage", style="white", width=12)
    results_table.add_column("Exists", style="green", width=10)
    results_table.add_column("Pool Address", style="dim", width=45)
    
    pools_found = 0
    for result in results:
        if result.get("error"):
            results_table.add_row(
                str(result.get("fee", "N/A")),
                "N/A",
                "[red]Error[/red]",
                result["error"]
            )
            continue
        
        fee = result["fee"]
        exists = result["exists"]
        
        if exists:
            pools_found += 1
            status = "[green]✓ Yes[/green]"
            address = result["pool_address"]
        else:
            status = "[red]✗ No[/red]"
            address = "[dim]Pool not found[/dim]"
        
        results_table.add_row(
            str(fee),
            f"{fee/10000:.2f}%",
            status,
            address
        )
    
    console.print(results_table)
    
    # Summary
    if pools_found > 0:
        console.print(f"\n{UI_SYMBOLS['SUCCESS']} Found {pools_found} pool(s) for {token0}/{token1}", style="green")
    else:
        console.print(f"\n{UI_SYMBOLS['WARNING']} No pools found for {token0}/{token1}", style="yellow")
        console.print(f"  {UI_SYMBOLS['INFO']} You may need to create a pool first using Uniswap interface", style="dim")

# Make the pool command available for import
__all__ = ['pool'] 