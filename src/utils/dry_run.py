"""
Dry run simulation utilities for Unichain CLI operations.

This module provides transaction preview and cost estimation without
executing actual blockchain transactions.
"""

from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from src.config.constants import LIQUIDITY_CONSTANTS, PRICE_CONSTANTS, DEADLINE_SETTINGS
from src.config.display_constants import (
    VERSION_CONFIG, UI_SYMBOLS, BUSINESS_METRICS, NETWORK_CONSTANTS, 
    DISPLAY_MESSAGES, get_network_display, get_chain_id_display,
    get_deadline_display_minutes, get_gas_cost_display,
    get_liquidity_estimate_display, get_fee_earnings_display
)

console = Console()

def show_add_liquidity_preview(token0: str, token1: str, amount0: float, amount1: float, 
                               fee: int, tick_lower: int, tick_upper: int, 
                               network: str, client,
                               price_range: float = 10.0,
                               slippage: float = 0.5,
                               deadline: int = 20):
    """Show a detailed preview of add liquidity operation."""
    
    preview_table = Table(
        title=f"{UI_SYMBOLS['CHART']} Add Liquidity Preview",
        show_header=True,
        header_style="bold cyan",
        border_style="blue"
    )
    
    preview_table.add_column("Parameter", style="cyan", width=20)
    preview_table.add_column("Value", style="white", width=30)
    preview_table.add_column("Details", style="dim", width=35)
    
    # Add preview rows
    preview_table.add_row("Network", get_network_display(network, client.chain_id), get_chain_id_display(client.chain_id))
    preview_table.add_row("Pool", f"{token0}/{token1}", f"Fee: {int(fee)/10000}%")
    
    eth_price = PRICE_CONSTANTS["ETH_PRICE_USD"]
    preview_table.add_row("Token0 Amount", f"{amount0} {token0}", f"≈ ${amount0 * eth_price:.2f}" if token0.upper() == "ETH" else "Market value")
    preview_table.add_row("Token1 Amount", f"{amount1} {token1}", f"≈ ${amount1:.2f}" if token1.upper() == "USDC" else "Market value")
    preview_table.add_row("Tick Range", f"{tick_lower} to {tick_upper}", f"±{price_range / 2}% around current price")
    preview_table.add_row("Slippage", f"{slippage}%", "Slippage tolerance")
    preview_table.add_row("Deadline", get_deadline_display_minutes(deadline or DEADLINE_SETTINGS["DEFAULT_MINUTES"]), DISPLAY_MESSAGES["DEADLINE_DESCRIPTION"])
    
    console.print(preview_table)
    console.print()
    
    # Gas estimation
    estimated_gas = NETWORK_CONSTANTS["GAS_ESTIMATES"]["add_liquidity"]
    gas_price_gwei = BUSINESS_METRICS["CONFIRMATION_TIME_SECONDS"]  # Use low gas price constant
    gas_cost_eth = (estimated_gas * gas_price_gwei) / 1e9
    gas_cost_usd = gas_cost_eth * eth_price
    
    # Transaction summary
    summary_text = (
        f"{UI_SYMBOLS['CHART']} Gas Estimate: {estimated_gas:,} units\n"
        f"{UI_SYMBOLS['FUEL']} Gas Price: {gas_price_gwei} gwei\n"
        f"{get_gas_cost_display(gas_cost_eth, gas_cost_usd)}\n"
        f"{DISPLAY_MESSAGES['SAVINGS_MESSAGE']}\n\n"
        
        f"{UI_SYMBOLS['DIAMOND']} [bold green]Expected Position Details[/bold green]\n"
        f"{get_liquidity_estimate_display(LIQUIDITY_CONSTANTS['ESTIMATED_LIQUIDITY_UNITS'])}\n"
        f"{get_fee_earnings_display(BUSINESS_METRICS['DEFAULT_APY_PERCENT'])}\n"
        f"{DISPLAY_MESSAGES['INSTANT_CONFIRMATION']}\n\n"
        
        f"{UI_SYMBOLS['WARNING']} [bold yellow]Risk Factors[/bold yellow]\n"
        f"{UI_SYMBOLS['EXCHANGE']} Impermanent Loss: Standard DeFi risk\n"
        f"{UI_SYMBOLS['FUEL']} {DISPLAY_MESSAGES['GAS_RISK_MESSAGE']}\n"
        f"{UI_SYMBOLS['EXCHANGE']} Price Range Risk: ±{price_range / 2}% range\n"
        f"{UI_SYMBOLS['FUEL']} {DISPLAY_MESSAGES['GAS_RISK_MESSAGE']}\n"
        f"{UI_SYMBOLS['SHIELD']} {DISPLAY_MESSAGES['MEV_PROTECTION_MESSAGE']}"
    )
    
    summary_panel = Panel(
        summary_text,
        title=f"{UI_SYMBOLS['ROCKET']} Transaction Summary",
        border_style="green",
        padding=(1, 2)
    )
    
    console.print(summary_panel)

def show_remove_liquidity_preview(result: dict):
    """Show a detailed preview of remove liquidity operation."""
    
    preview_table = Table(
        title=f"{UI_SYMBOLS['CHART']} Remove Liquidity Preview",
        show_header=True,
        header_style="bold cyan",
        border_style="blue"
    )
    
    preview_table.add_column("Parameter", style="cyan", width=20)
    preview_table.add_column("Value", style="white", width=30)
    preview_table.add_column("Details", style="dim", width=35)
    
    # Extract data from result
    token0 = result.get('token0', 'N/A')
    token1 = result.get('token1', 'N/A')
    token_id = result.get('token_id', 'N/A')
    liquidity_percentage = result.get('liquidity_percentage', 100.0)
    current_liquidity = result.get('current_liquidity', 0)
    liquidity_to_remove = result.get('liquidity_to_remove', 0)
    estimated_amount0 = result.get('estimated_amount0', 0)
    estimated_amount1 = result.get('estimated_amount1', 0)
    amount0_min = result.get('amount0_min', 0)
    amount1_min = result.get('amount1_min', 0)
    current_price = result.get('current_price', 0)
    slippage = result.get('slippage', 0.5)
    
    eth_price = PRICE_CONSTANTS["ETH_PRICE_USD"]
    
    # Add preview rows
    preview_table.add_row("Position ID", str(token_id), "NFT token ID")
    preview_table.add_row("Pool", f"{token0}/{token1}", "Token pair")
    preview_table.add_row("Liquidity %", f"{liquidity_percentage}%", f"Removing {liquidity_percentage}% of position")
    preview_table.add_row("Current Liquidity", f"{current_liquidity:,} units", "Total liquidity in position")
    preview_table.add_row("Liquidity to Remove", f"{liquidity_to_remove:,} units", "Amount to be removed")
    preview_table.add_row("Est. Token0 Received", f"~{estimated_amount0:.6f} {token0}", f"≈ ${estimated_amount0 * eth_price:.2f}" if token0.upper() in ["ETH", "WETH"] else "Market value")
    preview_table.add_row("Est. Token1 Received", f"~{estimated_amount1:.6f} {token1}", f"≈ ${estimated_amount1:.2f}" if token1.upper() == "USDC" else "Market value")
    preview_table.add_row("Min Token0 Amount", f"{amount0_min:.6f} {token0}", "Minimum guaranteed with slippage")
    preview_table.add_row("Min Token1 Amount", f"{amount1_min:.6f} {token1}", "Minimum guaranteed with slippage")
    preview_table.add_row("Current Price", f"{current_price:.6f}", f"{token1} per {token0}")
    preview_table.add_row("Slippage", f"{slippage}%", "Price protection tolerance")
    preview_table.add_row("Deadline", get_deadline_display_minutes(DEADLINE_SETTINGS["DEFAULT_MINUTES"]), DISPLAY_MESSAGES["DEADLINE_DESCRIPTION"])
    
    console.print(preview_table)
    console.print()
    
    # Gas estimation for remove liquidity
    estimated_gas = result.get('estimated_gas', NETWORK_CONSTANTS["GAS_ESTIMATES"]["remove_liquidity"])
    gas_price_gwei = BUSINESS_METRICS["CONFIRMATION_TIME_SECONDS"]  # Use low gas price constant
    gas_cost_eth = (estimated_gas * gas_price_gwei) / 1e9
    gas_cost_usd = gas_cost_eth * eth_price
    
    # Fee calculations
    estimated_fees_token0 = current_liquidity * 0.00001  # Simplified fee calculation
    estimated_fees_token1 = current_liquidity * BUSINESS_METRICS["DEFAULT_APY_PERCENT"] / 10000   # Use APY constant
    total_fees_usd = (estimated_fees_token0 * eth_price) + estimated_fees_token1 if token0.upper() in ["ETH", "WETH"] and token1.upper() == "USDC" else 0
    
    # Transaction summary
    summary_text = (
        f"{UI_SYMBOLS['CHART']} Gas Estimate: {estimated_gas:,} units\n"
        f"{UI_SYMBOLS['FUEL']} Gas Price: {gas_price_gwei} gwei\n"
        f"{get_gas_cost_display(gas_cost_eth, gas_cost_usd)}\n"
        f"{DISPLAY_MESSAGES['SAVINGS_MESSAGE']}\n\n"
        f"{UI_SYMBOLS['DIAMOND']} [bold green]Expected Returns[/bold green]\n"
        f"{UI_SYMBOLS['MONEY']} Position Value: ~${(estimated_amount0 * eth_price) + estimated_amount1:.2f}\n"
        f"{UI_SYMBOLS['MONEY']} Unclaimed Fees: ~{estimated_fees_token0:.5f} {token0} + ~{estimated_fees_token1:.3f} {token1}\n"
        f"{UI_SYMBOLS['MONEY']} Total Fees USD: ~${total_fees_usd:.2f}\n"
        f"{DISPLAY_MESSAGES['SETTLEMENT_TIME']}\n\n"
        
        f"{UI_SYMBOLS['WARNING']} [bold yellow]Transaction Risks[/bold yellow]\n"
        f"{UI_SYMBOLS['EXCHANGE']} Price Impact: Minimal for standard sizes\n"
        f"{UI_SYMBOLS['FUEL']} {DISPLAY_MESSAGES['GAS_RISK_MESSAGE']}\n"
        f"{UI_SYMBOLS['SHIELD']} {DISPLAY_MESSAGES['MEV_PROTECTION_MESSAGE']}\n\n"
        
        f"{UI_SYMBOLS['CHART']} Position Status: Will be closed/reduced"
    )
    
    summary_panel = Panel(
        summary_text,
        title=f"{UI_SYMBOLS['MONEY']} Withdrawal Summary",
        border_style="green",
        padding=(1, 2)
    )
    
    console.print(summary_panel) 

def show_collect_fees_preview(result):
    """Show a detailed preview of fee collection operation."""
    
    preview_table = Table(
        title=f"{UI_SYMBOLS['MONEY']} Fee Collection Preview",
        show_header=True,
        header_style="bold cyan",
        border_style="green"
    )
    
    preview_table.add_column("Parameter", style="cyan", width=20)
    preview_table.add_column("Value", style="white", width=30)
    preview_table.add_column("Details", style="dim", width=35)
    
    # Extract data from result
    token_id = result.get('token_id', 'N/A')
    token0 = result.get('token0', 'Token0')
    token1 = result.get('token1', 'Token1')
    fee_amount0 = result.get('fee_amount0', 0)
    fee_amount1 = result.get('fee_amount1', 0)
    estimated_gas = result.get('estimated_gas', 120000)
    estimated_gas_cost_usd = result.get('estimated_gas_cost_usd', 0.006)
    
    # Add preview rows
    preview_table.add_row("Position ID", str(token_id), "NFT token ID")
    preview_table.add_row("Fee Token0", f"{fee_amount0:.6f} {token0}", "Accumulated trading fees")
    preview_table.add_row("Fee Token1", f"{fee_amount1:.6f} {token1}", "Accumulated trading fees")
    
    # Calculate approximate USD value if possible
    if token0.upper() in ['ETH', 'WETH'] and token1.upper() == 'USDC':
        eth_price = PRICE_CONSTANTS.get("ETH_PRICE_USD", 2600)
        total_usd = (fee_amount0 * eth_price) + fee_amount1
        preview_table.add_row("Total Value", f"~${total_usd:.4f}", "Approximate USD value")
    elif token1.upper() == 'USDC':
        preview_table.add_row("Total Value", f"~${fee_amount1:.4f}", "Approximate USD value")
    else:
        preview_table.add_row("Total Value", "Variable", "Market dependent")
    
    preview_table.add_row("Gas Estimate", f"{estimated_gas:,} units", "Blockchain transaction cost")
    preview_table.add_row("Gas Cost", f"~${estimated_gas_cost_usd:.4f}", "Unichain low-cost execution")
    
    console.print(preview_table)
    
    # Transaction summary
    if fee_amount0 > 0 or fee_amount1 > 0:
        summary_text = (
            f"{UI_SYMBOLS['CHART']} Gas Estimate: {estimated_gas:,} units\n"
            f"{UI_SYMBOLS['FUEL']} Gas Price: 1.0 gwei\n"
            f"{UI_SYMBOLS['MONEY']} Total Gas Cost: ~${estimated_gas_cost_usd:.4f}\n"
            f"{DISPLAY_MESSAGES['SAVINGS_MESSAGE']}\n\n"
            f"{UI_SYMBOLS['DIAMOND']} [bold green]Fee Collection[/bold green]\n"
            f"{UI_SYMBOLS['MONEY']} {token0} Fees: {fee_amount0:.6f}\n"
            f"{UI_SYMBOLS['MONEY']} {token1} Fees: {fee_amount1:.6f}\n"
            f"{DISPLAY_MESSAGES['SETTLEMENT_TIME']}\n\n"
            
            f"{UI_SYMBOLS['INFO']} [bold cyan]Transaction Details[/bold cyan]\n"
            f"{UI_SYMBOLS['LIGHTNING']} Instant execution on Unichain\n"
            f"{UI_SYMBOLS['SHIELD']} No slippage (fee collection)\n"
            f"{UI_SYMBOLS['FUEL']} Minimal gas cost\n\n"
            
            f"{UI_SYMBOLS['CHART']} Fees will be transferred to your wallet"
        )
    else:
        summary_text = (
            f"{UI_SYMBOLS['INFO']} [bold yellow]No Fees Available[/bold yellow]\n"
            f"{UI_SYMBOLS['CHART']} This position has no accumulated fees to collect\n"
            f"{UI_SYMBOLS['MONEY']} Fees are earned from trading activity in your price range\n"
            f"{UI_SYMBOLS['CLOCK']} Check back later as trading volume increases"
        )
    
    summary_panel = Panel(
        summary_text,
        title=f"{UI_SYMBOLS['MONEY']} Fee Collection Summary",
        border_style="green",
        padding=(1, 2)
    )
    
    console.print(summary_panel) 