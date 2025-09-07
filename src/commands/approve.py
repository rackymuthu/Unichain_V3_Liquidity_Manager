"""
Token approval command for ERC20 tokens.

This command provides comprehensive token approval functionality
including setting allowances, checking current allowances, and
managing token permissions for DeFi operations.
"""

import click
from typing import Optional
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

from src.core.tokens.erc20 import get_token_manager, ERC20Token
from src.core.web3.client import get_web3_client
from src.config.constants import ETH_ADDRESS, DEFAULT_TOKEN_DECIMALS
from src.config.display_constants import UI_SYMBOLS
from src.utils.logger import log_command_start, log_command_end, log_user_action
from src.utils.exceptions import handle_exceptions, TokenError, ValidationError
from src.utils.format import format_token_amount, format_address

console = Console()

# Common spender aliases that map to network configuration keys
SPENDER_ALIASES = {
    "v3_swap_router": "v3_swap_router_address",
    "swap_router": "v3_swap_router_address",
    "router": "v3_swap_router_address",
    "v3_position_manager": "v3_position_manager_address",
    "position_manager": "v3_position_manager_address",
    "nft_manager": "v3_position_manager_address",
    "v3_universal_router": "v3_universal_router_address",
    "universal_router": "v3_universal_router_address",
    "v3_quoter": "v3_quoter_v2_address",
    "quoter": "v3_quoter_v2_address",
    "permit2": "permit2_address"
}

@click.group()
@handle_exceptions
def approve():
    """Manage token approvals for DeFi operations."""
    pass

@approve.command()
@click.option('--token', '-t', required=True, help='Token symbol or address to approve')
@click.option('--spender', '-s', required=True, help='Spender address or alias (contract to approve)')
@click.option('--amount', '-a', help='Amount to approve (default: unlimited)')
@click.option('--network', '-n', help='Network to use (default: from context)')
@click.option('--confirm', is_flag=True, help='Skip confirmation prompt')
@click.option('--dry-run', is_flag=True, help='Show preview without executing')
@click.pass_context
@handle_exceptions
def set(ctx: click.Context, token: str, spender: str, amount: Optional[str], 
        network: Optional[str], confirm: bool, dry_run: bool):
    """
    Set token approval for a spender.
    
    Examples:
        cli approve set --token USDC --spender v3_position_manager
        cli approve set --token WETH --spender 0x1234... --amount 100
        cli approve set -t USDC -s swap_router -a 1000
    """
    log_command_start("approve_set", {
        "token": token,
        "spender": spender,
        "amount": amount or "unlimited",
        "network": network,
        "dry_run": dry_run
    })
    
    # Use network from context if not specified
    current_network = network or ctx.obj.get('network', 'testnet')
    
    console.print(f"{UI_SYMBOLS['SHIELD']} Setting Token Approval")
    console.print(f"{UI_SYMBOLS['NETWORK']} Network: {current_network}")
    console.print(f"{UI_SYMBOLS['TOKENS']} Token: {token}")
    
    try:
        # Get web3 client and token manager
        client = get_web3_client(current_network)
        token_manager = get_token_manager(current_network)
        
        # Resolve token address
        token_address = resolve_token_address(token, token_manager, current_network)
        
        # Resolve spender address
        spender_address = resolve_spender_address(spender, current_network)
        
        # Get token instance
        token_instance = ERC20Token(token_address, current_network)
        
        # Get current allowance
        current_allowance = token_instance.get_allowance(owner=client.address, spender=spender_address)
        
        # Determine approval amount
        if amount is None:
            # Unlimited approval
            approval_amount = float('inf')
            approval_amount_raw = 2**256 - 1  # Max uint256
            amount_display = "Unlimited"
        else:
            try:
                approval_amount = float(amount)
                approval_amount_raw = int(approval_amount * (10 ** token_instance.decimals))
                amount_display = f"{approval_amount:,.6f}".rstrip('0').rstrip('.')
            except ValueError:
                raise ValidationError(f"Invalid amount: {amount}")
        
        # Show approval preview
        show_approval_preview(
            token_instance, spender_address, spender, 
            approval_amount, amount_display, current_allowance, 
            current_network, client
        )
        
        if dry_run:
            console.print(f"\n{UI_SYMBOLS['INFO']} This was a simulation. Use --confirm to execute the transaction.")
            return
        
        # Confirmation
        if not confirm:
            if not click.confirm(f"\n{UI_SYMBOLS['ROCKET']} Execute approval transaction?"):
                console.print(f"{UI_SYMBOLS['INFO']} Transaction cancelled.")
                return
        
        # Execute approval
        console.print(f"\n{UI_SYMBOLS['GEAR']} Executing approval transaction...")
        
        tx_hash = token_instance.approve(spender_address, approval_amount)
        
        # Show success
        show_approval_success(tx_hash, token_instance.symbol, amount_display, spender, current_network)
        
        log_user_action("approve_set_completed", {
            "token": token,
            "spender": spender,
            "amount": amount_display,
            "network": current_network,
            "tx_hash": tx_hash,
            "success": True
        })
        
    except Exception as e:
        console.print(f"{UI_SYMBOLS['ERROR']} Error setting approval: {str(e)}", style="red")
        raise
    
    log_command_end("approve_set")

@approve.command()
@click.option('--token', '-t', required=True, help='Token symbol or address to check')
@click.option('--spender', '-s', help='Spender address or alias to check (optional)')
@click.option('--network', '-n', help='Network to use (default: from context)')
@click.pass_context
@handle_exceptions
def check(ctx: click.Context, token: str, spender: Optional[str], network: Optional[str]):
    """
    Check current token allowances.
    
    Examples:
        cli approve check --token USDC
        cli approve check --token WETH --spender v3_position_manager
        cli approve check -t USDC -s 0x1234...
    """
    log_command_start("approve_check", {
        "token": token,
        "spender": spender,
        "network": network
    })
    
    # Use network from context if not specified
    current_network = network or ctx.obj.get('network', 'testnet')
    
    console.print(f"{UI_SYMBOLS['SEARCH']} Checking Token Allowances")
    console.print(f"{UI_SYMBOLS['NETWORK']} Network: {current_network}")
    console.print(f"{UI_SYMBOLS['TOKENS']} Token: {token}")
    
    try:
        # Get web3 client and token manager
        client = get_web3_client(current_network)
        token_manager = get_token_manager(current_network)
        
        # Resolve token address
        token_address = resolve_token_address(token, token_manager, current_network)
        
        # Get token instance
        token_instance = ERC20Token(token_address, current_network)
        
        if spender:
            # Check specific spender
            spender_address = resolve_spender_address(spender, current_network)
            allowance = token_instance.get_allowance(owner=client.address, spender=spender_address)
            
            show_single_allowance(token_instance, spender_address, spender, allowance, current_network)
        else:
            # Check all common spenders
            show_all_allowances(token_instance, current_network, client)
        
        log_user_action("approve_check_completed", {
            "token": token,
            "spender": spender,
            "network": current_network,
            "success": True
        })
        
    except Exception as e:
        console.print(f"{UI_SYMBOLS['ERROR']} Error checking allowances: {str(e)}", style="red")
        raise
    
    log_command_end("approve_check")

@approve.command()
@click.option('--token', '-t', required=True, help='Token symbol or address to revoke')
@click.option('--spender', '-s', required=True, help='Spender address or alias to revoke')
@click.option('--network', '-n', help='Network to use (default: from context)')
@click.option('--confirm', is_flag=True, help='Skip confirmation prompt')
@click.pass_context
@handle_exceptions
def revoke(ctx: click.Context, token: str, spender: str, network: Optional[str], confirm: bool):
    """
    Revoke token approval (set allowance to 0).
    
    Examples:
        cli approve revoke --token USDC --spender v3_position_manager
        cli approve revoke -t WETH -s 0x1234...
    """
    log_command_start("approve_revoke", {
        "token": token,
        "spender": spender,
        "network": network
    })
    
    # Use network from context if not specified
    current_network = network or ctx.obj.get('network', 'testnet')
    
    console.print(f"{UI_SYMBOLS['SHIELD']} Revoking Token Approval")
    console.print(f"{UI_SYMBOLS['NETWORK']} Network: {current_network}")
    console.print(f"{UI_SYMBOLS['TOKENS']} Token: {token}")
    
    try:
        # Get web3 client and token manager
        client = get_web3_client(current_network)
        token_manager = get_token_manager(current_network)
        
        # Resolve addresses
        token_address = resolve_token_address(token, token_manager, current_network)
        spender_address = resolve_spender_address(spender, current_network)
        
        # Get token instance
        token_instance = ERC20Token(token_address, current_network)
        
        # Check current allowance
        current_allowance = token_instance.get_allowance(owner=client.address, spender=spender_address)
        
        if current_allowance == 0:
            console.print(f"{UI_SYMBOLS['INFO']} No approval exists for this spender.")
            return
        
        # Show revoke preview
        show_revoke_preview(token_instance, spender_address, spender, current_allowance, current_network)
        
        # Confirmation
        if not confirm:
            if not click.confirm(f"\n{UI_SYMBOLS['WARNING']} Revoke approval for {spender}?"):
                console.print(f"{UI_SYMBOLS['INFO']} Revocation cancelled.")
                return
        
        # Execute revocation (approve 0)
        console.print(f"\n{UI_SYMBOLS['GEAR']} Executing revocation transaction...")
        
        tx_hash = token_instance.approve(spender_address, 0)
        
        # Show success
        show_revoke_success(tx_hash, token_instance.symbol, spender, current_network)
        
        log_user_action("approve_revoke_completed", {
            "token": token,
            "spender": spender,
            "network": current_network,
            "tx_hash": tx_hash,
            "success": True
        })
        
    except Exception as e:
        console.print(f"{UI_SYMBOLS['ERROR']} Error revoking approval: {str(e)}", style="red")
        raise
    
    log_command_end("approve_revoke")

def resolve_token_address(token: str, token_manager, network: str) -> str:
    """Resolve token symbol to address."""
    if token.startswith('0x') and len(token) == 42:
        return token
    
    # Look up in token manager
    try:
        token_info = token_manager.get_token_info(token)
        return token_info['address']
    except:
        # Try network config
        from src.config import NETWORKS
        network_config = NETWORKS.get(network, {})
        tokens = network_config.get('tokens', {})
        
        for symbol, token_data in tokens.items():
            if symbol.upper() == token.upper():
                return token_data['address']
        
        raise ValidationError(f"Token '{token}' not found in network configuration")

def resolve_spender_address(spender: str, network: str) -> str:
    """Resolve spender alias to address using network configuration."""
    if spender.startswith('0x') and len(spender) == 42:
        return spender
    
    # Get network configuration
    from src.config import NETWORKS
    network_config = NETWORKS.get(network, {})
    
    # Look up by exact alias
    if spender in SPENDER_ALIASES:
        config_key = SPENDER_ALIASES[spender]
        if config_key in network_config:
            return network_config[config_key]
    
    # Try partial matching
    for alias, config_key in SPENDER_ALIASES.items():
        if spender.lower() in alias.lower():
            if config_key in network_config:
                return network_config[config_key]
    
    raise ValidationError(f"Spender '{spender}' not recognized. Use full address or supported alias: {', '.join(SPENDER_ALIASES.keys())}")

def show_approval_preview(token_instance, spender_address: str, spender_alias: str, 
                         approval_amount: float, amount_display: str, 
                         current_allowance: float, network: str, client):
    """Show approval transaction preview."""
    
    preview_table = Table(
        title=f"{UI_SYMBOLS['SHIELD']} Approval Preview",
        show_header=True,
        header_style="bold cyan",
        border_style="blue"
    )
    
    preview_table.add_column("Parameter", style="cyan", width=20)
    preview_table.add_column("Value", style="white", width=40)
    preview_table.add_column("Details", style="dim", width=25)
    
    preview_table.add_row("Token", f"{token_instance.symbol}", f"Decimals: {token_instance.decimals}")
    preview_table.add_row("Spender", format_address(spender_address), spender_alias)
    preview_table.add_row("Current Allowance", format_token_amount(current_allowance), "Current approved amount")
    preview_table.add_row("New Allowance", amount_display, "Amount to approve")
    preview_table.add_row("Network", network.title(), f"Chain ID: {client.chain_id}")
    
    console.print(preview_table)
    
    # Show gas estimate
    gas_estimate = 50000  # Typical approve gas
    gas_price_gwei = client.w3.eth.gas_price / 1e9
    gas_cost_eth = (gas_estimate * client.w3.eth.gas_price) / 1e18
    
    console.print(f"\n{UI_SYMBOLS['CHART']} Gas Estimate: {gas_estimate:,} units")
    console.print(f"{UI_SYMBOLS['CHART']} Gas Cost: {gas_cost_eth:.6f} ETH (${gas_cost_eth * 3000:.2f})")

def show_single_allowance(token_instance, spender_address: str, spender_alias: str, 
                         allowance: float, network: str):
    """Show allowance for a single spender."""
    
    allowance_table = Table(
        title=f"{UI_SYMBOLS['SEARCH']} Token Allowance",
        show_header=True,
        header_style="bold green",
        border_style="green"
    )
    
    allowance_table.add_column("Property", style="cyan", width=20)
    allowance_table.add_column("Value", style="white", width=50)
    
    allowance_table.add_row("Token", token_instance.symbol)
    allowance_table.add_row("Spender", f"{format_address(spender_address)} ({spender_alias})")
    allowance_table.add_row("Allowance", format_token_amount(allowance))
    allowance_table.add_row("Status", "✅ Approved" if allowance > 0 else "❌ Not Approved")
    
    console.print(allowance_table)

def show_all_allowances(token_instance, network: str, client):
    """Show allowances for all common spenders."""
    
    from src.config import NETWORKS
    network_config = NETWORKS.get(network, {})
    
    allowances_table = Table(
        title=f"{UI_SYMBOLS['SEARCH']} {token_instance.symbol} Allowances",
        show_header=True,
        header_style="bold green",
        border_style="green"
    )
    
    allowances_table.add_column("Spender", style="cyan", width=25)
    allowances_table.add_column("Address", style="dim", width=20)
    allowances_table.add_column("Allowance", style="white", width=20)
    allowances_table.add_column("Status", style="white", width=15)
    
    for alias, config_key in SPENDER_ALIASES.items():
        spender_address = network_config.get(config_key)
        if spender_address:
            try:
                allowance = token_instance.get_allowance(owner=client.address, spender=spender_address)
                status = "✅ Approved" if allowance > 0 else "❌ Not Approved"
                allowances_table.add_row(
                    alias.replace('_', ' ').title(),
                    format_address(spender_address),
                    format_token_amount(allowance),
                    status
                )
            except Exception as e:
                allowances_table.add_row(
                    alias.replace('_', ' ').title(),
                    format_address(spender_address),
                    "Error",
                    "❌ Error"
                )
    
    console.print(allowances_table)

def show_approval_success(tx_hash: str, token_symbol: str, amount_display: str, 
                         spender_alias: str, network: str):
    """Show successful approval transaction."""
    
    success_table = Table(
        title=f"{UI_SYMBOLS['SUCCESS']} Approval Successful",
        show_header=True,
        header_style="bold green",
        border_style="green"
    )
    
    success_table.add_column("Parameter", style="cyan", width=20)
    success_table.add_column("Value", style="white", width=50)
    
    success_table.add_row("Transaction Hash", tx_hash)
    success_table.add_row("Token", token_symbol)
    success_table.add_row("Amount Approved", amount_display)
    success_table.add_row("Spender", spender_alias)
    success_table.add_row("Network", network.title())
    
    console.print(success_table)
    console.print(f"\n{UI_SYMBOLS['TROPHY']} Approval completed successfully!")
    console.print(f"{UI_SYMBOLS['INFO']} You can now use {token_symbol} with {spender_alias}")

def show_revoke_preview(token_instance, spender_address: str, spender_alias: str, 
                       current_allowance: float, network: str):
    """Show revoke transaction preview."""
    
    preview_table = Table(
        title=f"{UI_SYMBOLS['WARNING']} Revoke Approval Preview",
        show_header=True,
        header_style="bold yellow",
        border_style="yellow"
    )
    
    preview_table.add_column("Parameter", style="cyan", width=20)
    preview_table.add_column("Value", style="white", width=50)
    
    preview_table.add_row("Token", token_instance.symbol)
    preview_table.add_row("Spender", f"{format_address(spender_address)} ({spender_alias})")
    preview_table.add_row("Current Allowance", format_token_amount(current_allowance))
    preview_table.add_row("New Allowance", "0 (Revoked)")
    preview_table.add_row("Network", network.title())
    
    console.print(preview_table)
    console.print(f"\n{UI_SYMBOLS['WARNING']} This will revoke all approval for {spender_alias}")

def show_revoke_success(tx_hash: str, token_symbol: str, spender_alias: str, network: str):
    """Show successful revoke transaction."""
    
    success_table = Table(
        title=f"{UI_SYMBOLS['SUCCESS']} Approval Revoked",
        show_header=True,
        header_style="bold green",
        border_style="green"
    )
    
    success_table.add_column("Parameter", style="cyan", width=20)
    success_table.add_column("Value", style="white", width=50)
    
    success_table.add_row("Transaction Hash", tx_hash)
    success_table.add_row("Token", token_symbol)
    success_table.add_row("Spender", spender_alias)
    success_table.add_row("Status", "❌ Revoked")
    success_table.add_row("Network", network.title())
    
    console.print(success_table)
    console.print(f"\n{UI_SYMBOLS['SHIELD']} Approval revoked successfully!")
    console.print(f"{UI_SYMBOLS['INFO']} {spender_alias} can no longer spend your {token_symbol}") 