"""
Fee management command for Uniswap V3 positions.

This command provides comprehensive fee management functionality
including collecting accumulated fees and checking available fees.
"""

import click
from typing import Optional
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

from src.core.liquidity import get_liquidity_manager
from src.config.display_constants import UI_SYMBOLS
from src.utils.logger import log_command_start, log_command_end, log_user_action
from src.utils.exceptions import handle_exceptions, ValidationError
from src.utils.dry_run import show_collect_fees_preview

console = Console()

@click.group()
@handle_exceptions
def fees():
    """Manage fees from Uniswap V3 liquidity positions."""
    pass

@fees.command()
@click.option('--token-id', '--token_id', type=int, help='NFT token ID of the position (preferred)')
@click.option('--position-id', '--position_id', type=int, help='[DEPRECATED] Use --token-id instead')
@click.option('--network', '-n', help='Network to use (default: from context)')
@click.option('--deadline', type=int, help='Transaction deadline in minutes (default: 20)')
@click.option('--dry-run', is_flag=True, help='Simulate the transaction without executing')
@click.option('--confirm', is_flag=True, help='Skip confirmation prompt')
@click.pass_context
@handle_exceptions
def collect(ctx: click.Context, token_id: Optional[int], position_id: Optional[int], 
           network: Optional[str], deadline: Optional[int], dry_run: bool, confirm: bool):
    """Collect accumulated fees from a liquidity position.
    
    Examples:
      cli fees collect --token-id 417985
      cli fees collect --token-id 417985 --dry-run
      cli fees collect --token-id 417985 --deadline 30
    """
    log_command_start("fees_collect", {
        "token_id": token_id, 
        "position_id": position_id,
        "network": network,
        "dry_run": dry_run
    })
    
    # Handle token ID parameter resolution and validation
    if not token_id and not position_id:
        console.print(f"{UI_SYMBOLS['ERROR']} Either --token-id or --position-id is required", style="red")
        console.print(f"{UI_SYMBOLS['INFO']} Use 'cli liquidity list' to see available positions", style="cyan")
        return
    
    if token_id and position_id:
        console.print(f"{UI_SYMBOLS['WARNING']} Both --token-id and --position-id specified. Using --token-id={token_id}", style="yellow")
    
    # Use token_id if provided, otherwise use position_id with deprecation warning
    if not token_id and position_id:
        token_id = position_id
        console.print(f"{UI_SYMBOLS['WARNING']} --position-id is deprecated. Use --token-id instead", style="yellow")
    
    actual_token_id = token_id
    
    # Use network from context if not specified
    current_network = network or ctx.obj.get('network', 'testnet')
    
    console.print(f"{UI_SYMBOLS['MONEY']} Collecting Fees from Position")
    console.print(f"{UI_SYMBOLS['NETWORK']} Network: {current_network}")
    console.print(f"{UI_SYMBOLS['CHART']} Token ID: {actual_token_id}")
    
    try:
        # Get liquidity manager
        manager = get_liquidity_manager(current_network)
        
        # Get position info first for preview
        position_info = manager.get_position_info(actual_token_id)
        
        if position_info.get('error'):
            console.print(f"{UI_SYMBOLS['ERROR']} Error getting position info: {position_info['error']}", style="red")
            return
        
        # Show position information table
        info_table = Table(title="📊 Position Information", show_header=True, header_style="bold cyan")
        info_table.add_column("Property", style="cyan", width=20)
        info_table.add_column("Value", style="white", width=40)
        
        info_table.add_row("Token ID", str(position_info.get('token_id', 'N/A')))
        info_table.add_row("Liquidity", f"{position_info.get('liquidity', 0):,}")
        info_table.add_row("Tick Lower", str(position_info.get('tick_lower', 'N/A')))
        info_table.add_row("Tick Upper", str(position_info.get('tick_upper', 'N/A')))
        info_table.add_row("Tokens Owed 0", str(position_info.get('tokens_owed0', 'N/A')))
        info_table.add_row("Tokens Owed 1", str(position_info.get('tokens_owed1', 'N/A')))
        
        console.print(info_table)
        
        # Check if there are fees to collect
        tokens_owed0 = position_info.get('tokens_owed0', 0)
        tokens_owed1 = position_info.get('tokens_owed1', 0)
        
        if tokens_owed0 == 0 and tokens_owed1 == 0:
            console.print(f"\n{UI_SYMBOLS['INFO']} [yellow]No fees available to collect for this position[/yellow]")
            console.print(f"{UI_SYMBOLS['CHART']} Fees are earned when trades occur within your position's price range")
            console.print(f"{UI_SYMBOLS['CLOCK']} Check back later as trading activity increases")
            return
        
        # Execute fee collection (dry run or actual)
        result = manager.collect_fees(
            token_id=actual_token_id,
            deadline_minutes=deadline,
            dry_run=dry_run
        )
        
        if not result.get('success', False):
            console.print(f"{UI_SYMBOLS['ERROR']} Fee collection failed: {result.get('error', 'Unknown error')}", style="red")
            return
        
        if dry_run:
            # Show detailed preview
            show_collect_fees_preview(result)
            console.print(f"\n{UI_SYMBOLS['EYE']} Review complete. Run without --dry-run to execute.")
        else:
            # Show preview and get confirmation if needed
            show_collect_fees_preview(result)
            
            if not confirm:
                if not click.confirm(f"\n{UI_SYMBOLS['MONEY']} Execute fee collection transaction?"):
                    console.print(f"{UI_SYMBOLS['INFO']} Transaction cancelled.")
                    return
            
            # Execute the transaction
            console.print(f"{UI_SYMBOLS['GEAR']} Executing fee collection...")
            
            # Execute actual collection
            result = manager.collect_fees(
                token_id=actual_token_id,
                deadline_minutes=deadline,
                dry_run=False
            )
            
            if result.get('success', False):
                console.print(f"\n{UI_SYMBOLS['SUCCESS']} [green]Fees collected successfully![/green]")
                console.print(f"{UI_SYMBOLS['HASH']} Transaction: {result.get('tx_hash', 'N/A')}")
                console.print(f"{UI_SYMBOLS['BLOCK']} Block: {result.get('block_number', 'N/A')}")
                console.print(f"{UI_SYMBOLS['FUEL']} Gas Used: {result.get('gas_used', 0):,}")
                
                # Show collected amounts
                fee0_collected = result.get('fee0_collected', 0)
                fee1_collected = result.get('fee1_collected', 0)
                token0_symbol = result.get('token0', 'Token0')
                token1_symbol = result.get('token1', 'Token1')
                
                if fee0_collected > 0 or fee1_collected > 0:
                    console.print(f"\n{UI_SYMBOLS['MONEY']} [bold green]Collected Fees:[/bold green]")
                    if fee0_collected > 0:
                        console.print(f"  {UI_SYMBOLS['TOKENS']} {fee0_collected:.6f} {token0_symbol}")
                    if fee1_collected > 0:
                        console.print(f"  {UI_SYMBOLS['TOKENS']} {fee1_collected:.6f} {token1_symbol}")
                
                log_user_action("fees_collect_success", {
                    "token_id": actual_token_id,
                    "network": current_network,
                    "tx_hash": result.get('tx_hash')
                })
            else:
                console.print(f"{UI_SYMBOLS['ERROR']} Fee collection failed: {result.get('error', 'Unknown error')}", style="red")
                log_user_action("fees_collect_failed", {
                    "token_id": actual_token_id,
                    "network": current_network,
                    "error": result.get('error')
                })
        
    except Exception as e:
        console.print(f"{UI_SYMBOLS['ERROR']} Error collecting fees: {str(e)}", style="red")
        raise
    
    log_command_end("fees_collect")

@fees.command()
@click.option('--token-id', '--token_id', type=int, help='NFT token ID of the position (check specific position)')
@click.option('--network', '-n', help='Network to use (default: from context)')
@click.option('--all', 'show_all', is_flag=True, help='Show fees for all positions')
@click.pass_context
@handle_exceptions
def show(ctx: click.Context, token_id: Optional[int], network: Optional[str], show_all: bool):
    """Display available fees for liquidity positions.
    
    Examples:
      cli fees show --token-id 417985
      cli fees show --all
      cli fees show
    """
    log_command_start("fees_show", {
        "token_id": token_id,
        "network": network,
        "show_all": show_all
    })
    
    # Use network from context if not specified
    current_network = network or ctx.obj.get('network', 'testnet')
    
    console.print(f"{UI_SYMBOLS['CHART']} Available Fees Summary")
    console.print(f"{UI_SYMBOLS['NETWORK']} Network: {current_network}")
    
    try:
        # Get liquidity manager
        manager = get_liquidity_manager(current_network)
        
        if token_id:
            # Show fees for specific position
            show_position_fees(manager, token_id)
        elif show_all:
            # Show fees for all positions
            show_all_position_fees(manager, current_network)
        else:
            # Show fees for all positions with balances
            show_all_position_fees(manager, current_network, only_with_fees=True)
        
        log_user_action("fees_show_completed", {
            "token_id": token_id,
            "network": current_network,
            "show_all": show_all
        })
        
    except Exception as e:
        console.print(f"{UI_SYMBOLS['ERROR']} Error showing fees: {str(e)}", style="red")
        raise
    
    log_command_end("fees_show")

def show_position_fees(manager, token_id: int):
    """Show fees for a specific position."""
    console.print(f"{UI_SYMBOLS['SEARCH']} Position ID: {token_id}")
    
    # Get position info
    position_info = manager.get_position_info(token_id)
    
    if position_info.get('error'):
        console.print(f"{UI_SYMBOLS['ERROR']} Error getting position info: {position_info['error']}", style="red")
        return
    
    # Extract fee information
    tokens_owed0 = position_info.get('tokens_owed0', 0)
    tokens_owed1 = position_info.get('tokens_owed1', 0)
    token0_address = position_info.get('token0')
    token1_address = position_info.get('token1')
    
    # Get token decimals and symbols
    token0_decimals = manager.token_manager.get_token_decimals(token0_address)
    token1_decimals = manager.token_manager.get_token_decimals(token1_address)
    token0_symbol = manager.token_manager.resolve_token_address(token0_address)
    token1_symbol = manager.token_manager.resolve_token_address(token1_address)
    
    # Convert to human-readable amounts
    fee_amount0 = tokens_owed0 / (10 ** token0_decimals)
    fee_amount1 = tokens_owed1 / (10 ** token1_decimals)
    
    # Create fees table
    fees_table = Table(
        title=f"💰 Available Fees - Position {token_id}",
        show_header=True,
        header_style="bold green",
        border_style="green"
    )
    
    fees_table.add_column("Token", style="cyan", width=15)
    fees_table.add_column("Available Fees", style="white", width=20)
    fees_table.add_column("Wei Amount", style="dim", width=25)
    fees_table.add_column("Status", style="white", width=15)
    
    # Add fee rows
    status0 = "Available" if fee_amount0 > 0 else "None"
    status1 = "Available" if fee_amount1 > 0 else "None"
    
    fees_table.add_row(
        token0_symbol,
        f"{fee_amount0:.6f}",
        f"{tokens_owed0:,}",
        f"[green]{status0}[/green]" if fee_amount0 > 0 else f"[dim]{status0}[/dim]"
    )
    
    fees_table.add_row(
        token1_symbol,
        f"{fee_amount1:.6f}",
        f"{tokens_owed1:,}",
        f"[green]{status1}[/green]" if fee_amount1 > 0 else f"[dim]{status1}[/dim]"
    )
    
    console.print(fees_table)
    
    # Show summary
    if fee_amount0 > 0 or fee_amount1 > 0:
        console.print(f"\n{UI_SYMBOLS['SUCCESS']} [green]Fees available for collection![/green]")
        console.print(f"{UI_SYMBOLS['MONEY']} Run: cli fees collect --token-id {token_id}")
        
        # Try to estimate USD value for common pairs
        if token0_symbol.upper() in ['ETH', 'WETH'] and token1_symbol.upper() == 'USDC':
            from src.config.display_constants import PRICE_CONSTANTS
            eth_price = PRICE_CONSTANTS.get("ETH_PRICE_USD", 2600)
            total_usd = (fee_amount0 * eth_price) + fee_amount1
            console.print(f"{UI_SYMBOLS['CHART']} Estimated Value: ~${total_usd:.4f}")
        elif token1_symbol.upper() == 'USDC':
            console.print(f"{UI_SYMBOLS['CHART']} Estimated Value: ~${fee_amount1:.4f}")
    else:
        console.print(f"\n{UI_SYMBOLS['INFO']} [yellow]No fees available for collection[/yellow]")
        console.print(f"{UI_SYMBOLS['CHART']} Fees are earned when trades occur within your position's price range")

def show_all_position_fees(manager, network: str, only_with_fees: bool = False):
    """Show fees for all positions."""
    try:
        # Import position tracker
        from src.core.liquidity.position_tracker import get_position_tracker
        
        position_tracker = get_position_tracker(network)
        positions = position_tracker.get_all_positions()
        
        if not positions:
            console.print(f"\n{UI_SYMBOLS['INFO']} No positions found")
            console.print("   To create a position, use:")
            console.print("   cli liquidity add --token0 WETH --token1 USDC --amount0 0.001 --amount1 3.5")
            return
        
        # Create summary table
        summary_table = Table(
            title="💰 Fees Summary - All Positions",
            show_header=True,
            header_style="bold green",
            border_style="green"
        )
        
        summary_table.add_column("Position ID", style="cyan", width=12)
        summary_table.add_column("Pair", style="white", width=15)
        summary_table.add_column("Token0 Fees", style="green", width=15)
        summary_table.add_column("Token1 Fees", style="green", width=15)
        summary_table.add_column("Status", style="white", width=12)
        
        total_positions = 0
        positions_with_fees = 0
        
        for position in positions:
            token_id = position.get('token_id')
            if not token_id:
                continue
                
            total_positions += 1
            
            # Get current position info from contract
            position_info = manager.get_position_info(token_id)
            
            if position_info.get('error'):
                summary_table.add_row(
                    str(token_id),
                    f"{position.get('token0', 'N/A')}/{position.get('token1', 'N/A')}",
                    "Error",
                    "Error",
                    "[red]Error[/red]"
                )
                continue
            
            # Extract fee information
            tokens_owed0 = position_info.get('tokens_owed0', 0)
            tokens_owed1 = position_info.get('tokens_owed1', 0)
            token0_address = position_info.get('token0')
            token1_address = position_info.get('token1')
            
            # Get token decimals and symbols
            token0_decimals = manager.token_manager.get_token_decimals(token0_address)
            token1_decimals = manager.token_manager.get_token_decimals(token1_address)
            token0_symbol = manager.token_manager.resolve_token_address(token0_address)
            token1_symbol = manager.token_manager.resolve_token_address(token1_address)
            
            # Convert to human-readable amounts
            fee_amount0 = tokens_owed0 / (10 ** token0_decimals)
            fee_amount1 = tokens_owed1 / (10 ** token1_decimals)
            
            has_fees = fee_amount0 > 0 or fee_amount1 > 0
            if has_fees:
                positions_with_fees += 1
            
            # Skip if only showing positions with fees and this position has none
            if only_with_fees and not has_fees:
                continue
            
            # Determine status
            if has_fees:
                status = "[green]Available[/green]"
            else:
                status = "[dim]None[/dim]"
            
            summary_table.add_row(
                str(token_id),
                f"{token0_symbol}/{token1_symbol}",
                f"{fee_amount0:.6f}" if fee_amount0 > 0 else "0",
                f"{fee_amount1:.6f}" if fee_amount1 > 0 else "0",
                status
            )
        
        console.print(summary_table)
        
        # Show summary statistics
        console.print(f"\n{UI_SYMBOLS['CHART']} Summary:")
        console.print(f"  Total Positions: {total_positions}")
        console.print(f"  Positions with Fees: {positions_with_fees}")
        
        if positions_with_fees > 0:
            console.print(f"\n{UI_SYMBOLS['SUCCESS']} [green]{positions_with_fees} position(s) have collectable fees![/green]")
            console.print(f"{UI_SYMBOLS['MONEY']} Use: cli fees collect --token-id <ID>")
        else:
            console.print(f"\n{UI_SYMBOLS['INFO']} [yellow]No positions currently have collectable fees[/yellow]")
            console.print(f"{UI_SYMBOLS['CHART']} Fees are earned from trading activity within your price ranges")
        
    except Exception as e:
        console.print(f"{UI_SYMBOLS['ERROR']} Error getting position fees: {str(e)}", style="red")
        raise 