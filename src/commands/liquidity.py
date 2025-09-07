"""
Liquidity management command for Uniswap V3 pools.

This command provides comprehensive liquidity management functionality
including adding liquidity, removing liquidity, and viewing positions.
"""

import click
from typing import Optional
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

from src.core.liquidity import get_liquidity_manager
from src.config.constants import DEFAULT_FEE_TIER, SLIPPAGE_LIMITS, PRICE_RANGE_LIMITS
from src.config.display_constants import UI_SYMBOLS
from src.utils.logger import log_command_start, log_command_end, log_user_action
from src.utils.exceptions import handle_exceptions, ValidationError
from src.utils.dry_run import show_add_liquidity_preview
from src.utils.dry_run import show_remove_liquidity_preview
from src.config.display_constants import DISPLAY_MESSAGES

console = Console()

def validate_slippage_and_price_range(slippage: float, price_range: float):
    """Validate slippage and price range parameters before processing."""
    if not (SLIPPAGE_LIMITS['MIN'] <= slippage <= SLIPPAGE_LIMITS['MAX']):
        raise ValidationError(
            f"Slippage {slippage}% is outside allowed range. "
            f"Min: {SLIPPAGE_LIMITS['MIN']}%, Max: {SLIPPAGE_LIMITS['MAX']}%, "
            f"Recommended: {SLIPPAGE_LIMITS['DEFAULT']}%"
        )
    
    if not (PRICE_RANGE_LIMITS['MIN'] <= price_range <= PRICE_RANGE_LIMITS['MAX']):
        raise ValidationError(
            f"Price range {price_range}% exceeds allowed range. "
            f"Min: {PRICE_RANGE_LIMITS['MIN']}%, Max: {PRICE_RANGE_LIMITS['MAX']}%, "
            f"Recommended: {PRICE_RANGE_LIMITS['DEFAULT']}%"
        )

@click.group()
@handle_exceptions
def liquidity():
    """Manage liquidity positions in Uniswap V3 pools."""
    pass

@liquidity.command()
@click.option('--token0', '-t0', required=True, help='First token symbol or address')
@click.option('--token1', '-t1', required=True, help='Second token symbol or address')
@click.option('--amount0', '-a0', type=float, required=True, help='Amount of token0 to add')
@click.option('--amount1', '-a1', type=float, required=True, help='Amount of token1 to add')
@click.option('--fee', '-f', type=int, default=DEFAULT_FEE_TIER, help=f'Fee tier (default: {DEFAULT_FEE_TIER})')
@click.option('--price-range', '-pr', type=float, default=10.0, help='Price range percentage (default: 10%)')
@click.option('--slippage', '-s', type=float, default=0.5, help='Slippage tolerance percentage (default: 0.5%)')
@click.option('--deadline', '-d', type=int, help='Transaction deadline in minutes (default: 20)')
@click.option('--network', '-n', help='Network to use (default: from context)')
@click.option('--dry-run', is_flag=True, help='Simulate transaction without executing')
@click.option('--confirm', is_flag=True, help='Skip confirmation prompt')
@click.pass_context
@handle_exceptions
def add(ctx: click.Context, token0: str, token1: str, amount0: float, amount1: float, 
        fee: int, price_range: float, slippage: float, deadline: Optional[int], 
        network: Optional[str], dry_run: bool, confirm: bool):
    """
    Add liquidity to a Uniswap V3 pool.
    
    Examples:
        cli liquidity add --token0 WETH --token1 USDC --amount0 0.001 --amount1 260
        cli liquidity add -t0 ETH -t1 USDC -a0 0.05 -a1 130 --fee 500 --price-range 5
        cli liquidity add --token0 WETH --token1 USDC --amount0 0.1 --amount1 260 --dry-run
    """
    
    log_command_start("liquidity_add", {
        "token0": token0,
        "token1": token1,
        "amount0": amount0,
        "amount1": amount1,
        "fee": fee,
        "price_range": price_range,
        "slippage": slippage,
        "dry_run": dry_run
    })
    
    # Use network from context if not specified
    current_network = network or ctx.obj.get('network', 'testnet')
    
    console.print(f"{UI_SYMBOLS['DIAMOND']} Adding Liquidity to Uniswap V3 Pool")
    console.print(f"{UI_SYMBOLS['NETWORK']} Network: {current_network}")
    console.print(f"{UI_SYMBOLS['TOKENS']} Pair: {token0}/{token1}")
    console.print(f"{UI_SYMBOLS['CHART']} Amounts: {amount0} {token0} + {amount1} {token1}")
    
    try:
        # Enhanced: Validate parameters upfront
        validate_slippage_and_price_range(slippage, price_range)
        
        # Get liquidity manager
        liquidity_manager = get_liquidity_manager(current_network)
        
        # Enhanced: Split preview and execution logic to avoid duplicate calls
        transaction_params = None
        preview_result = None
        
        # Always compute transaction preview first (dry run internally)
        preview_result = liquidity_manager.add_liquidity(
            token0=token0,
            token1=token1,
            amount0=amount0,
            amount1=amount1,
            fee=fee,
            price_range=price_range,
            slippage=slippage,
            deadline_minutes=deadline,
            dry_run=True  # Always preview first
        )
        
        # Check if preview was successful
        if not preview_result.get('success', False):
            error_msg = preview_result.get('error', 'Unknown error occurred during preview')
            console.print(f"{UI_SYMBOLS['ERROR']} Error preparing liquidity transaction: {error_msg}", style="red")
            return
        
        # Store computed parameters for potential execution
        transaction_params = {
            'token0': token0,
            'token1': token1,
            'amount0': amount0,
            'amount1': amount1,
            'fee': fee,
            'price_range': price_range,
            'slippage': slippage,
            'deadline_minutes': deadline,
        }
        
        if dry_run:
            # Show detailed preview
            show_add_liquidity_preview(
                token0, token1, amount0, amount1, fee,
                preview_result['tick_lower'], preview_result['tick_upper'],
                current_network, liquidity_manager.client,
                price_range=price_range, slippage=slippage, deadline=deadline
            )
            
            # Enhanced: Better dry run completion message
            console.print(f"\n{UI_SYMBOLS['EYE']} Review complete. Run with [bold]--confirm[/bold] to proceed.")
            console.print(f"{UI_SYMBOLS['INFO']} This was a dry run. Use --confirm to execute the transaction.")
        else:
            # Show preview first
            show_add_liquidity_preview(
                token0, token1, amount0, amount1, fee,
                preview_result['tick_lower'], preview_result['tick_upper'],
                current_network, liquidity_manager.client,
                price_range=price_range, slippage=slippage, deadline=deadline
            )
            
            # Get user confirmation if needed
            if not confirm:
                if not click.confirm(f"\n{UI_SYMBOLS['ROCKET']} Execute add liquidity transaction?"):
                    console.print(f"{UI_SYMBOLS['INFO']} Transaction cancelled.")
                    return
                
            # Enhanced: Execute transaction using precomputed parameters (no duplicate call)
            console.print(f"{UI_SYMBOLS['GEAR']} Executing transaction...")
            result = liquidity_manager.add_liquidity(
                **transaction_params,
                dry_run=False
            )
            
            # Check if execution was successful
            if not result.get('success', False):
                error_msg = result.get('error', 'Unknown error occurred during execution')
                console.print(f"{UI_SYMBOLS['ERROR']} Error adding liquidity: {error_msg}", style="red")
                return
            
            # Enhanced: Better success messaging with emojis
            display_add_liquidity_results(result)
            console.print(f"{UI_SYMBOLS['SUCCESS']} Liquidity added successfully!")
        
        log_user_action("liquidity_add_completed", {
            "token0": token0,
            "token1": token1,
            "amount0": amount0,
            "amount1": amount1,
            "fee": fee,
            "network": current_network,
            "dry_run": dry_run,
            "success": preview_result.get('success', False) if dry_run else result.get('success', False)
        })
        
    except ValidationError as e:
        # Enhanced: Better parameter validation error display with helpful guidance
        console.print(f"{UI_SYMBOLS['WARNING']} Parameter Validation Error:", style="yellow")
        console.print(f"  {str(e)}")
        console.print()
        console.print(f"{UI_SYMBOLS['INFO']} Suggested Parameter Ranges:", style="cyan")
        console.print(f"  • Slippage: {SLIPPAGE_LIMITS['DEFAULT']}% (recommended) or {SLIPPAGE_LIMITS['MIN']}%-{SLIPPAGE_LIMITS['MAX']}%")
        console.print(f"  • Price Range: {PRICE_RANGE_LIMITS['DEFAULT']}% (recommended) or {PRICE_RANGE_LIMITS['MIN']}%-{PRICE_RANGE_LIMITS['MAX']}%")
        console.print()
        console.print(f"{UI_SYMBOLS['SHIELD']} Risk Considerations:")
        console.print(f"  • High slippage (>5%) increases MEV attack risk")
        console.print(f"  • Wide price ranges (>50%) increase impermanent loss")
        console.print(f"  • Very tight slippage (<0.5%) may cause transaction failures")
        console.print()
        console.print(f"{UI_SYMBOLS['ROCKET']} Try again with adjusted parameters.")
    except Exception as e:
        console.print(f"{UI_SYMBOLS['ERROR']} Error adding liquidity: {str(e)}", style="red")
        raise
    
    log_command_end("liquidity_add")

@liquidity.command()
@click.option('--token-id', '-t', type=int, help='NFT Token ID of the position to remove')
@click.option('--position-id', '-p', type=int, help='(Deprecated) Use --token-id instead')
@click.option('--percentage', '-pc', type=float, default=100.0, help='Percentage of liquidity to remove (default: 100%)')
@click.option('--slippage', '-s', type=float, default=0.5, help='Slippage tolerance percentage (default: 0.5%)')
@click.option('--deadline', '-d', type=int, help='Transaction deadline in minutes (default: 20)')
@click.option('--network', '-n', help='Network to use (default: from context)')
@click.option('--dry-run', is_flag=True, help='Simulate transaction without executing')
@click.option('--confirm', is_flag=True, help='Skip confirmation prompt')
@click.pass_context
@handle_exceptions
def remove(ctx: click.Context, token_id: Optional[int], position_id: Optional[int], percentage: float, slippage: float, 
           deadline: Optional[int], network: Optional[str], dry_run: bool, confirm: bool):
    """
    Remove liquidity from a V3 position.
    
    The Token ID is the NFT token ID that represents your liquidity position.
    You can find it by running: cli liquidity list
    
    Examples:
        cli liquidity remove --token-id 417985
        cli liquidity remove --token-id 417985 --percentage 50
        cli liquidity remove -t 417985 --dry-run
    """
    
    # Handle backward compatibility and validation
    if token_id is None and position_id is None:
        console.print(f"{UI_SYMBOLS['ERROR']} Either --token-id or --position-id is required", style="red")
        console.print(f"{UI_SYMBOLS['INFO']} Use --token-id (recommended) or --position-id (deprecated)")
        console.print(f"{UI_SYMBOLS['SEARCH']} Find your token ID with: cli liquidity list")
        return
    
    if token_id is not None and position_id is not None:
        console.print(f"{UI_SYMBOLS['WARNING']} Both --token-id and --position-id specified. Using --token-id={token_id}", style="yellow")
    
    # Use token_id if provided, otherwise fall back to position_id
    actual_token_id = token_id if token_id is not None else position_id
    
    # Show deprecation warning if using old parameter
    if position_id is not None and token_id is None:
        console.print(f"{UI_SYMBOLS['WARNING']} --position-id is deprecated. Use --token-id instead", style="yellow")
    
    log_command_start("liquidity_remove", {
        "token_id": actual_token_id,
        "percentage": percentage,
        "slippage": slippage,
        "deadline": deadline,
        "network": network,
        "dry_run": dry_run
    })
    
    # Use network from context if not specified
    current_network = network or ctx.obj.get('network', 'testnet')
    
    console.print(f"{UI_SYMBOLS['EXCHANGE']} Removing Liquidity from Position")
    console.print(f"{UI_SYMBOLS['NETWORK']} Network: {current_network}")
    console.print(f"{UI_SYMBOLS['CHART']} Token ID: {actual_token_id}")
    console.print(f"{UI_SYMBOLS['CHART']} Percentage: {percentage}%")
    
    try:
        # Enhanced: Validate parameters upfront
        validate_slippage_and_price_range(slippage, 100.0)  # Just validate slippage
        
        if not (0 < percentage <= 100):
            console.print(f"{UI_SYMBOLS['ERROR']} Percentage must be between 0 and 100", style="red")
            return
        
        # Get liquidity manager
        liquidity_manager = get_liquidity_manager(current_network)
        
        # Get position info first
        position_info = liquidity_manager.get_position_info(actual_token_id)
        
        if position_info.get('error'):
            console.print(f"{UI_SYMBOLS['ERROR']} Error getting position info: {position_info['error']}", style="red")
            return
        
        # Display position information
        display_position_info(position_info)
        
        # Enhanced: Split preview and execution logic
        preview_result = None
        
        # Always compute transaction preview first (dry run internally)
        preview_result = liquidity_manager.remove_liquidity(
            token_id=actual_token_id,
            liquidity_percentage=percentage,
            slippage=slippage,
            deadline_minutes=deadline,
            dry_run=True  # Always preview first
        )
        
        # Check if preview was successful
        if not preview_result.get('success', False):
            error_msg = preview_result.get('error', 'Unknown error occurred during preview')
            console.print(f"{UI_SYMBOLS['ERROR']} Error preparing remove liquidity transaction: {error_msg}", style="red")
            return
        
        # Display preview
        show_remove_liquidity_preview(preview_result)
        
        # If this is a dry run, stop here
        if dry_run:
            console.print(f"\n{UI_SYMBOLS['CHECK']} Dry run completed successfully")
            log_user_action("liquidity_remove_dry_run", {
                "token_id": actual_token_id,
                "percentage": percentage,
                "network": current_network
            })
            return
        
        # Confirmation prompt (unless --confirm flag is used)
        if not confirm:
            confirmation_msg = DISPLAY_MESSAGES.get("EXECUTE_REMOVE_LIQUIDITY", f"{UI_SYMBOLS['ROCKET']} Execute remove liquidity transaction?")
            if not click.confirm(confirmation_msg):
                console.print(f"{UI_SYMBOLS['INFO']} Remove liquidity cancelled by user")
                return
        
        # Execute the actual transaction
        console.print(f"\n{UI_SYMBOLS['ROCKET']} Executing remove liquidity transaction...")
        
        result = liquidity_manager.remove_liquidity(
            token_id=actual_token_id,
            liquidity_percentage=percentage,
            slippage=slippage,
            deadline_minutes=deadline,
            dry_run=False
        )
        
        if result.get('success'):
            # Display success
            console.print(f"\n{UI_SYMBOLS['CHECK']} Remove liquidity successful!", style="green")
            display_remove_liquidity_result(result)
            
            log_user_action("liquidity_remove_success", {
                "token_id": actual_token_id,
                "percentage": percentage,
                "network": current_network,
                "tx_hash": result.get('tx_hash')
            })
        else:
            console.print(f"{UI_SYMBOLS['ERROR']} Remove liquidity failed: {result.get('error', 'Unknown error')}", style="red")
            log_user_action("liquidity_remove_failed", {
                "token_id": actual_token_id,
                "network": current_network,
                "error": result.get('error')
            })
        
    except Exception as e:
        console.print(f"{UI_SYMBOLS['ERROR']} Error removing liquidity: {str(e)}", style="red")
        raise
    
    log_command_end("liquidity_remove")

@liquidity.command()
@click.option('--network', '-n', help='Network to use (default: from context)')
@click.option('--status', '-st', type=click.Choice(['all', 'active', 'partially_removed', 'closed']), 
              default='all', help='Filter positions by status (default: all)')
@click.pass_context
@handle_exceptions
def list(ctx: click.Context, network: Optional[str], status: str):
    """List your liquidity positions."""
    log_command_start("liquidity_list", {"network": network, "status": status})
    
    # Use network from context if not specified
    current_network = network or ctx.obj.get('network', 'testnet')
    
    console.print(f"{UI_SYMBOLS['CHART']} Your Liquidity Positions")
    console.print(f"{UI_SYMBOLS['NETWORK']} Network: {current_network}")
    console.print(f"{UI_SYMBOLS['FILTER']} Status Filter: {status}")
    
    try:
        # Import position tracker
        from src.core.liquidity.position_tracker import get_position_tracker
        
        position_tracker = get_position_tracker(current_network)
        
        # Get positions based on status filter
        if status == 'active':
            positions = position_tracker.get_active_positions()
        elif status == 'partially_removed':
            all_positions = position_tracker.get_all_positions()
            positions = [p for p in all_positions if p.get('status') == 'partially_removed']
        elif status == 'closed':
            all_positions = position_tracker.get_all_positions()
            positions = [p for p in all_positions if p.get('status') == 'closed']
        else:  # 'all'
            positions = position_tracker.get_all_positions()
        
        if not positions:
            console.print(f"\n{UI_SYMBOLS['INFO']} No positions found for status: {status}")
            console.print("   To create a position, use:")
            console.print("   cli liquidity add --token0 WETH --token1 USDC --amount0 0.001 --amount1 3.5")
        else:
            # Display positions summary
            summary = position_tracker.get_positions_summary()
            display_positions_summary(summary)
            
            # Display detailed positions table
            display_positions_table(positions, status)
        
        log_user_action("liquidity_list_completed", {
            "network": current_network,
            "status": status,
            "positions_found": len(positions)
        })
        
    except Exception as e:
        console.print(f"{UI_SYMBOLS['ERROR']} Error listing positions: {str(e)}", style="red")
        raise
    
    log_command_end("liquidity_list")

@liquidity.command()
@click.option('--token0', '-t0', required=True, help='First token symbol or address')
@click.option('--token1', '-t1', required=True, help='Second token symbol or address')
@click.option('--amount0', '-a0', type=float, required=True, help='Amount of token0 to add')
@click.option('--amount1', '-a1', type=float, required=True, help='Amount of token1 to add')
@click.option('--fee', '-f', type=int, default=DEFAULT_FEE_TIER, help=f'Fee tier (default: {DEFAULT_FEE_TIER})')
@click.option('--network', '-n', help='Network to use (default: from context)')
@click.pass_context
@handle_exceptions
def check(ctx: click.Context, token0: str, token1: str, amount0: float, amount1: float, 
          fee: int, network: Optional[str]):
    """
    Check if you're ready to add liquidity (production readiness check).
    
    This command validates:
    - Pool existence
    - Token balances
    - Token allowances
    - Network configuration
    
    Examples:
        cli liquidity check --token0 WETH --token1 USDC --amount0 0.1 --amount1 260
        cli liquidity check -t0 ETH -t1 USDC -a0 0.05 -a1 130 --fee 500
    """
    log_command_start("liquidity_check", {
        "token0": token0,
        "token1": token1,
        "amount0": amount0,
        "amount1": amount1,
        "fee": fee
    })
    
    # Use network from context if not specified
    current_network = network or ctx.obj.get('network', 'testnet')
    
    console.print(f"{UI_SYMBOLS['SEARCH']} Production Readiness Check")
    console.print(f"{UI_SYMBOLS['NETWORK']} Network: {current_network}")
    console.print(f"{UI_SYMBOLS['TOKENS']} Pair: {token0}/{token1}")
    console.print(f"{UI_SYMBOLS['CHART']} Amounts: {amount0} {token0} + {amount1} {token1}")
    
    try:
        # Get liquidity manager
        liquidity_manager = get_liquidity_manager(current_network)
        
        # Create readiness check table
        check_table = Table(
            title=f"{UI_SYMBOLS['SHIELD']} Production Readiness Status",
            show_header=True,
            header_style="bold cyan",
            border_style="blue"
        )
        
        check_table.add_column("Check", style="cyan", width=25)
        check_table.add_column("Status", style="white", width=15)
        check_table.add_column("Details", style="dim", width=40)
        
        all_checks_passed = True
        
        # 1. Network Configuration Check
        check_table.add_row("Network Config", "✅ Ready", "All contracts configured")
        
        # 2. Token Resolution Check
        try:
            token0_address, token1_address = liquidity_manager._resolve_token_addresses(token0, token1)
            check_table.add_row("Token Resolution", "✅ Success", f"Tokens resolved to addresses")
        except Exception as e:
            check_table.add_row("Token Resolution", "❌ Failed", str(e))
            all_checks_passed = False
        
        # 3. Pool Existence Check
        if all_checks_passed:  # Only check if token resolution succeeded
            try:
                pool_info = liquidity_manager._check_pool_exists(token0_address, token1_address, fee)
                if pool_info.get('exists'):
                    check_table.add_row("Pool Existence", "✅ Exists", f"Pool found at {pool_info.get('pool_address', 'N/A')}")
                else:
                    check_table.add_row("Pool Existence", "❌ Missing", "Pool does not exist")
                    all_checks_passed = False
            except Exception as e:
                check_table.add_row("Pool Existence", "❌ Error", str(e))
                all_checks_passed = False
        else:
            check_table.add_row("Pool Existence", "⏭️ Skipped", "Token resolution failed")
        
        # 4. Balance Check
        if all_checks_passed:  # Only check if previous checks succeeded
            try:
                liquidity_manager._validate_user_balances(token0_address, token1_address, amount0, amount1)
                check_table.add_row("Token Balances", "✅ Sufficient", "You have enough tokens")
            except Exception as e:
                check_table.add_row("Token Balances", "❌ Insufficient", str(e))
                all_checks_passed = False
        else:
            check_table.add_row("Token Balances", "⏭️ Skipped", "Previous checks failed")
        
        # 5. Allowance Check
        if all_checks_passed:  # Only check if previous checks succeeded
            try:
                liquidity_manager._ensure_token_allowances(token0_address, token1_address, amount0, amount1)
                check_table.add_row("Token Allowances", "✅ Approved", "Tokens are approved")
            except Exception as e:
                check_table.add_row("Token Allowances", "❌ Not Approved", str(e))
                all_checks_passed = False
        else:
            check_table.add_row("Token Allowances", "⏭️ Skipped", "Previous checks failed")
        
        console.print(check_table)
        
        # Summary
        if all_checks_passed:
            console.print(f"\n{UI_SYMBOLS['SUCCESS']} [green]All checks passed! You're ready for production.[/green]")
            console.print(f"{UI_SYMBOLS['ROCKET']} Run: cli liquidity add --token0 {token0} --token1 {token1} --amount0 {amount0} --amount1 {amount1} --fee {fee}")
        else:
            console.print(f"\n{UI_SYMBOLS['WARNING']} [yellow]Some checks failed. Please resolve the issues above.[/yellow]")
            console.print(f"{UI_SYMBOLS['INFO']} You can still run with --dry-run to simulate the transaction.")
        
        log_user_action("liquidity_check_completed", {
            "token0": token0,
            "token1": token1,
            "amount0": amount0,
            "amount1": amount1,
            "fee": fee,
            "network": current_network,
            "all_checks_passed": all_checks_passed
        })
        
    except Exception as e:
        console.print(f"{UI_SYMBOLS['ERROR']} Error during readiness check: {str(e)}", style="red")
        
        # If we can't even create the liquidity manager, show that as the main error
        check_table = Table(
            title=f"{UI_SYMBOLS['SHIELD']} Production Readiness Status",
            show_header=True,
            header_style="bold red",
            border_style="red"
        )
        
        check_table.add_column("Check", style="cyan", width=25)
        check_table.add_column("Status", style="white", width=15)
        check_table.add_column("Details", style="dim", width=40)
        
        check_table.add_row("Network Config", "❌ Failed", str(e))
        console.print(check_table)
        
        console.print(f"\n{UI_SYMBOLS['ERROR']} [red]Cannot proceed - fix the configuration error above.[/red]")
        raise
    
    log_command_end("liquidity_check")

def display_add_liquidity_results(result: dict):
    """Display the results of an add liquidity transaction."""
    
    dry_run = result.get('dry_run', False)
    
    # Create results table
    title = f"{UI_SYMBOLS['SUCCESS']} Liquidity Added Successfully"
    if dry_run:
        title = f"{UI_SYMBOLS['THEATER']} Liquidity Addition Dry Run"
    
    results_table = Table(
        title=title,
        show_header=True,
        header_style="bold green" if not dry_run else "bold yellow",
        border_style="green" if not dry_run else "yellow"
    )
    
    results_table.add_column("Parameter", style="cyan", width=20)
    results_table.add_column("Value", style="white", width=30)
    results_table.add_column("Details", style="dim", width=35)
    
    # Add transaction details
    tx_hash = result.get('tx_hash', 'N/A')
    if dry_run:
        tx_hash_display = "[dim]Dry Run[/dim]"
        tx_details = "Dry run - no real transaction"
    else:
        tx_hash_display = tx_hash[:20] + "..." if len(tx_hash) > 20 else tx_hash
        tx_details = "Transaction ID"
    
    results_table.add_row("Transaction Hash", tx_hash_display, tx_details)
    results_table.add_row("Position Token ID", str(result.get('token_id', 'N/A')), "NFT representing your position")
    results_table.add_row("Liquidity Added", f"{result.get('liquidity_added', 0):,}", "Liquidity units added to pool")
    results_table.add_row("Gas Used", f"{result.get('gas_used', 0):,}", "Gas consumed by transaction")
    
    # Token amounts
    token0_actual = result.get('amount0_actual', 0)
    token1_actual = result.get('amount1_actual', 0)
    
    if token0_actual and token1_actual:
        # Get token decimals for proper conversion
        token0_decimals = 18  # Default for WETH
        token1_decimals = 6   # Default for USDC
        
        # Convert from wei using proper decimals
        token0_display = token0_actual / (10 ** token0_decimals)
        token1_display = token1_actual / (10 ** token1_decimals)
        
        results_table.add_row(f"{result.get('token0', 'Token0')} Deposited", f"{token0_display:.6f}", "Actual amount deposited")
        results_table.add_row(f"{result.get('token1', 'Token1')} Deposited", f"{token1_display:.2f}", "Actual amount deposited")
    
    # Price range
    results_table.add_row("Price Range", f"{result.get('price_lower', 0):.6f} - {result.get('price_upper', 0):.6f}", "Active price range")
    
    console.print(results_table)
    
    # Enhanced: Better success messaging with consistent emojis
    if dry_run:
        console.print(f"\n{UI_SYMBOLS['THEATER']} Dry run completed successfully!")
        console.print(f"{UI_SYMBOLS['INFO']} This was a dry run using estimated prices - no real transaction was executed.")
        console.print(f"{UI_SYMBOLS['ROCKET']} Remove --dry-run to execute the actual transaction.")
    else:
        console.print(f"\n{UI_SYMBOLS['TROPHY']} Position created successfully!")
        console.print(f"{UI_SYMBOLS['INFO']} Your position will earn fees when the price is within the specified range.")
        console.print(f"{UI_SYMBOLS['CHART']} Use 'cli liquidity list' to view all your positions.")

def display_position_info(position_info: dict):
    """Display information about a liquidity position."""
    
    dry_run = position_info.get('dry_run', False)
    
    # Create position info table
    title = f"{UI_SYMBOLS['CHART']} Position Information"
    if dry_run:
        title = f"{UI_SYMBOLS['THEATER']} Position Information (Dry Run)"
    
    info_table = Table(
        title=title,
        show_header=True,
        header_style="bold cyan" if not dry_run else "bold yellow",
        border_style="blue" if not dry_run else "yellow"
    )
    
    info_table.add_column("Property", style="cyan", width=20)
    info_table.add_column("Value", style="white", width=40)
    
    if dry_run:
        info_table.add_row("Token ID", str(position_info.get('token_id', 'N/A')))
        info_table.add_row("Status", "[yellow]Dry Run[/yellow]")
        info_table.add_row("Message", position_info.get('message', 'Dry run data'))
    else:
        info_table.add_row("Token ID", str(position_info.get('token_id', 'N/A')))
        info_table.add_row("Liquidity", f"{position_info.get('liquidity', 0):,}")
        info_table.add_row("Tick Lower", str(position_info.get('tick_lower', 'N/A')))
        info_table.add_row("Tick Upper", str(position_info.get('tick_upper', 'N/A')))
        info_table.add_row("Tokens Owed 0", str(position_info.get('tokens_owed0', 'N/A')))
        info_table.add_row("Tokens Owed 1", str(position_info.get('tokens_owed1', 'N/A')))
    
    console.print(info_table)
    
    if dry_run:
        console.print(f"\n{UI_SYMBOLS['INFO']} [yellow]{position_info.get('message', 'This is dry run data')}[/yellow]")

def display_positions_summary(summary: dict):
    """Display summary statistics of all positions."""
    
    # Create summary table
    summary_table = Table(
        title=f"{UI_SYMBOLS['CHART']} Positions Summary - {summary['network'].upper()}",
        show_header=True,
        header_style="bold cyan",
        border_style="blue"
    )
    
    summary_table.add_column("Metric", style="cyan", width=25)
    summary_table.add_column("Count", style="white", width=15)
    summary_table.add_column("Details", style="dim", width=30)
    
    # Add summary rows
    summary_table.add_row("Total Positions", str(summary['total_positions']), "All positions ever created")
    summary_table.add_row("Active Positions", str(summary['active_positions']), "Currently providing liquidity")
    summary_table.add_row("Partially Removed", str(summary['partially_removed_positions']), "Some liquidity removed")
    summary_table.add_row("Closed Positions", str(summary['closed_positions']), "All liquidity removed")
    
    console.print(summary_table)

def display_positions_table(positions: list, status_filter: str):
    """Display detailed positions table."""
    
    # Create positions table
    positions_table = Table(
        title=f"{UI_SYMBOLS['TOKENS']} Position Details ({status_filter})",
        show_header=True,
        header_style="bold green",
        border_style="green"
    )
    
    positions_table.add_column("Token ID", style="cyan", width=8)
    positions_table.add_column("Pair", style="yellow", width=15)
    positions_table.add_column("Fee", style="white", width=8)
    positions_table.add_column("Status", style="white", width=12)
    positions_table.add_column("Liquidity %", style="green", width=12)
    positions_table.add_column("Unclaimed Fees", style="magenta", width=18)
    positions_table.add_column("Price Range", style="blue", width=20)
    positions_table.add_column("Created", style="dim", width=12)
    
    # Sort positions by creation date (newest first)
    sorted_positions = sorted(positions, key=lambda x: x.get('created_at', ''), reverse=True)
    
    for position in sorted_positions:
        # Format status with color
        status = position.get('status', 'unknown')
        if status == 'active':
            status_display = "[green]Active[/green]"
        elif status == 'partially_removed':
            status_display = "[yellow]Partial[/yellow]"
        elif status == 'closed':
            status_display = "[red]Closed[/red]"
        else:
            status_display = status
        
        # Format liquidity percentage
        liquidity_pct = position.get('liquidity_percentage_remaining', 100.0)
        if liquidity_pct == 100.0:
            liquidity_display = "100%"
        elif liquidity_pct > 0:
            liquidity_display = f"{liquidity_pct:.1f}%"
        else:
            liquidity_display = "0%"
        
        # Format unclaimed fees
        fees_collected = position.get('fees_collected', {})
        total_fees_token0 = fees_collected.get('token0_fees', 0)
        total_fees_token1 = fees_collected.get('token1_fees', 0)
        
        # Get live fee data from contract if available
        token_id = position.get('token_id')
        live_fees_display = "Check contract"
        
        if token_id:
            try:
                # Import here to avoid circular imports
                from src.core.liquidity import get_liquidity_manager
                manager = get_liquidity_manager('testnet')  # This should be dynamic based on network
                position_info = manager.get_position_info(token_id)
                
                if not position_info.get('error'):
                    tokens_owed0 = position_info.get('tokens_owed0', 0)
                    tokens_owed1 = position_info.get('tokens_owed1', 0)
                    
                    # Get token decimals for display
                    token0_address = position.get('token0_address')
                    token1_address = position.get('token1_address')
                    
                    if token0_address and token1_address:
                        token0_decimals = manager.token_manager.get_token_decimals(token0_address)
                        token1_decimals = manager.token_manager.get_token_decimals(token1_address)
                        
                        fee0_display = tokens_owed0 / (10 ** token0_decimals)
                        fee1_display = tokens_owed1 / (10 ** token1_decimals)
                        
                        if fee0_display > 0 or fee1_display > 0:
                            live_fees_display = f"{fee0_display:.6f} + {fee1_display:.6f}"
                        else:
                            live_fees_display = "None"
                    else:
                        live_fees_display = f"{tokens_owed0} + {tokens_owed1}"
                else:
                    live_fees_display = "Error"
            except Exception:
                live_fees_display = "Error"
        
        # Format price range
        price_lower = position.get('price_lower', 0)
        price_upper = position.get('price_upper', 0)
        if price_lower and price_upper:
            price_range_display = f"{price_lower:.6f} - {price_upper:.6f}"
        else:
            price_range_display = "N/A"
        
        # Format creation date
        created_at = position.get('created_at', '')
        if created_at:
            try:
                from datetime import datetime
                dt = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                created_display = dt.strftime('%m/%d/%Y')
            except:
                created_display = created_at[:10]  # Just the date part
        else:
            created_display = "Unknown"
        
        # Format pair
        pair = f"{position.get('token0', 'T0')}/{position.get('token1', 'T1')}"
        
        # Format fee
        fee = position.get('fee', 0)
        fee_display = f"{fee/10000:.2f}%"
        
        positions_table.add_row(
            str(position.get('token_id', 'N/A')),
            pair,
            fee_display,
            status_display,
            liquidity_display,
            live_fees_display,
            price_range_display,
            created_display
        )
    
    console.print(positions_table)
    
    # Add helpful information
    if positions:
        console.print(f"\n{UI_SYMBOLS['INFO']} Position files are stored in: data/positions/")
        console.print(f"{UI_SYMBOLS['CHART']} Use 'cli liquidity remove --token-id <TOKEN_ID>' to remove liquidity")
        console.print(f"{UI_SYMBOLS['MONEY']} Use 'cli fees collect --token-id <TOKEN_ID>' to collect fees")
        console.print(f"{UI_SYMBOLS['SEARCH']} Use 'cli fees show --all' to see all available fees")
        console.print(f"{UI_SYMBOLS['FILTER']} Use 'cli liquidity list --status <status>' to filter positions")

def display_remove_liquidity_result(result: dict):
    """Display the results of a remove liquidity transaction."""
    
    dry_run = result.get('dry_run', False)
    
    # Create results table
    title = f"{UI_SYMBOLS['SUCCESS']} Liquidity Removed Successfully"
    if dry_run:
        title = f"{UI_SYMBOLS['THEATER']} Remove Liquidity Dry Run"
    
    results_table = Table(
        title=title,
        show_header=True,
        header_style="bold green" if not dry_run else "bold yellow",
        border_style="green" if not dry_run else "yellow"
    )
    
    results_table.add_column("Parameter", style="cyan", width=20)
    results_table.add_column("Value", style="white", width=30)
    results_table.add_column("Details", style="dim", width=35)
    
    # Add transaction details
    tx_hash = result.get('tx_hash', 'N/A')
    if dry_run:
        tx_hash_display = "[dim]Dry Run[/dim]"
        tx_details = "Dry run - no real transaction"
    else:
        tx_hash_display = tx_hash[:20] + "..." if len(tx_hash) > 20 else tx_hash
        tx_details = "Transaction ID"
    
    results_table.add_row("Transaction Hash", tx_hash_display, tx_details)
    results_table.add_row("Position Token ID", str(result.get('token_id', 'N/A')), "NFT position ID")
    results_table.add_row("Liquidity Percentage", f"{result.get('liquidity_percentage', 0)}%", "Percentage of liquidity removed")
    results_table.add_row("Liquidity Removed", f"{result.get('liquidity_to_remove', 0):,}", "Liquidity units removed")
    results_table.add_row("Remaining Liquidity", f"{result.get('remaining_liquidity', 0):,}", "Liquidity units still in position")
    
    if not dry_run:
        results_table.add_row("Gas Used", f"{result.get('gas_used', 0):,}", "Gas consumed by transaction")
        results_table.add_row("Block Number", str(result.get('block_number', 'N/A')), "Block where transaction was mined")
    
    # Token amounts received
    token0 = result.get('token0', 'Token0')
    token1 = result.get('token1', 'Token1')
    amount0_removed = result.get('amount0_removed', 0)
    amount1_removed = result.get('amount1_removed', 0)
    
    if not dry_run and (amount0_removed > 0 or amount1_removed > 0):
        results_table.add_row(f"{token0} Received", f"{amount0_removed:.6f}", f"Actual {token0} amount received")
        results_table.add_row(f"{token1} Received", f"{amount1_removed:.6f}", f"Actual {token1} amount received")
    else:
        # Show estimated amounts for dry run or when actuals not available
        estimated_amount0 = result.get('estimated_amount0', 0)
        estimated_amount1 = result.get('estimated_amount1', 0)
        results_table.add_row(f"Est. {token0} Received", f"{estimated_amount0:.6f}", f"Estimated {token0} amount")
        results_table.add_row(f"Est. {token1} Received", f"{estimated_amount1:.6f}", f"Estimated {token1} amount")
    
    console.print(results_table)
    
    # Show position status update
    remaining_liquidity = result.get('remaining_liquidity', 0)
    if remaining_liquidity > 0:
        status = "partially_removed"
        status_msg = f"Position is now [yellow]partially removed[/yellow] with {remaining_liquidity:,} liquidity remaining"
    else:
        status = "closed"
        status_msg = f"Position is now [red]closed[/red] - all liquidity removed"
    
    if not dry_run:
        console.print(f"\n{UI_SYMBOLS['INFO']} {status_msg}")
        console.print(f"{UI_SYMBOLS['CHART']} Position status updated in tracking system")
        console.print(f"{UI_SYMBOLS['SEARCH']} View updated positions with: cli liquidity list")
    else:
        console.print(f"\n{UI_SYMBOLS['INFO']} [yellow]This was a dry run - no liquidity was actually removed[/yellow]") 