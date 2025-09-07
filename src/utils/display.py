"""
Display utilities for the Unichain CLI application.

This module handles all terminal output formatting, tables, and visual displays
using the Rich library for enhanced user experience.
"""

from decimal import Decimal
from typing import Dict, List, Optional, Any
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.columns import Columns
from rich.text import Text

from src.config.constants import DEFAULT_TOKEN_DECIMALS
from src.config.display_constants import (
    VERSION_CONFIG, UI_SYMBOLS, DISPLAY_FORMATS, DISPLAY_MESSAGES
)

console = Console()

class BalanceDisplay:
    """Handle balance-related display formatting."""
    
    @staticmethod
    def show_balance_table(balances: List[Dict], network: str, address: str):
        """Static method to display balance table."""
        display = BalanceDisplay()
        
        if not balances or all(b.get('balance', 0) == 0 for b in balances):
            # Show empty balance display
            empty_panel = display.create_empty_balance_display()
            console.print(empty_panel)
        else:
            # Show balance table
            table = display.create_balance_table(balances, network)
            console.print(table)
    
    def create_balance_table(self, balances: List[Dict], network: str) -> Table:
        """Create a formatted table for token balances."""
        table = Table(
            title=f"{UI_SYMBOLS['MONEY']} Wallet Balance - {network.upper()}",
            show_header=True,
            header_style="bold magenta"
        )
        
        table.add_column("Token", style="cyan", width=12)
        table.add_column("Symbol", style="yellow", width=8)
        table.add_column("Balance", style="green", justify="right", width=18)
        table.add_column("USD Value", style="bright_green", justify="right", width=12)
        table.add_column("Address", style="dim", width=20)
        
        total_usd_value = 0.0
        
        for balance_data in balances:
            symbol = balance_data.get('symbol', 'Unknown')
            name = balance_data.get('name', symbol)
            balance_amount = balance_data.get('balance', 0.0)
            usd_value = balance_data.get('usd_value', 0.0)
            address = balance_data.get('address', 'N/A')
            
            # Format balance display based on threshold
            if balance_amount < DISPLAY_FORMATS["MIN_BALANCE_THRESHOLD"]:
                if balance_amount == 0:
                    balance_str = DISPLAY_FORMATS["ZERO_BALANCE_DISPLAY"]
                else:
                    balance_str = f"<{DISPLAY_FORMATS['MIN_BALANCE_THRESHOLD']}"
            else:
                balance_str = f"{balance_amount:.6f}"
            
            # Format USD value
            if usd_value == 0:
                usd_str = DISPLAY_FORMATS["ZERO_USD_DISPLAY"]
            else:
                if usd_value < DISPLAY_FORMATS["MIN_PRICE_THRESHOLD"]:
                    usd_str = f"<${DISPLAY_FORMATS['MIN_PRICE_THRESHOLD']:.2f}"
                else:
                    usd_str = f"${usd_value:.2f}"
            
            # Format address for display
            if symbol == "ETH":
                display_address = DISPLAY_FORMATS["NATIVE_TOKEN_DISPLAY"]
            else:
                display_address = f"{address[:8]}...{address[-6:]}" if len(address) > 20 else address
            
            table.add_row(name, symbol, balance_str, usd_str, display_address)
            total_usd_value += usd_value
        
        # Add total row if there are balances
        if balances:
            table.add_row()
            table.add_row(
                "[bold]TOTAL[/bold]", 
                "", 
                "", 
                f"[bold green]${total_usd_value:.2f}[/bold green]", 
                ""
            )
        
        return table

    def create_empty_balance_display(self) -> Panel:
        """Create display for when no balances are found."""
        empty_table = Table(show_header=False, box=None)
        empty_table.add_column("", justify="center", style="dim")
        
        empty_table.add_row("No tokens found")
        empty_table.add_row(f"{DISPLAY_FORMATS['DIM_STYLE']}Make sure you have ETH or ERC20 tokens in your wallet{DISPLAY_FORMATS['DIM_CLOSE']}")
        empty_table.add_row(f"{DISPLAY_FORMATS['DIM_STYLE']}Network might not have any token balances{DISPLAY_FORMATS['DIM_CLOSE']}")
        
        return Panel(
            empty_table,
            title=f"{UI_SYMBOLS['WARNING']} No Balances Found",
            border_style="yellow"
        )

class InfoDisplay:
    """Handle general information displays."""
    
    def show_network_status(self, network: str, chain_id: int, connected: bool) -> Table:
        """Show network connection status."""
        table = Table(
            title=f"{UI_SYMBOLS['NETWORK']} Network Information",
            show_header=False,
            box=None,
            padding=(1, 2)
        )
        
        table.add_column("Item", style="bold cyan")
        table.add_column("Value", style="bright_green" if connected else "red")
        
        table.add_row("Network", network.title())
        table.add_row("Chain ID", str(chain_id))
        table.add_row("Status", "Connected" if connected else "Disconnected")
        
        return table

    def show_welcome_message(self):
        """Display welcome message."""
        welcome_text = Text(DISPLAY_MESSAGES["WELCOME_TEXT"], style="bold blue")
        
        info_panel = Panel(
            welcome_text,
            border_style="blue",
            padding=(1, 2)
        )
        
        console.print(info_panel)

    def show_network_info(self, network: str, network_data: dict):
        """Display network configuration information."""
        info_table = Table(show_header=False, box=None, padding=(0, 1))
        info_table.add_column("", style="cyan", width=20)
        info_table.add_column("", style="white")
        
        info_table.add_row("Network:", network.upper())
        info_table.add_row("Name:", network_data.get('name', 'Unknown'))
        info_table.add_row("Chain ID:", str(network_data.get('chain_id', 'Unknown')))
        info_table.add_row("RPC URL:", network_data.get('rpc_url', 'Not configured'))
        
        if network_data.get('is_poa'):
            info_table.add_row("Type:", "Proof of Authority")
        
        if 'tokens' in network_data:
            token_count = len(network_data['tokens'])
            info_table.add_row("Tokens:", f"{token_count} configured")
        
        network_panel = Panel(
            info_table,
            title=f"{UI_SYMBOLS['NETWORK']} Network Information",
            border_style="blue",
            padding=(1, 2)
        )
        
        console.print(network_panel)

    def show_gas_estimate(self, operation: str, estimate: str):
        """Display gas cost estimation for an operation."""
        estimate_table = Table(show_header=False, box=None)
        estimate_table.add_column("", style="cyan")
        estimate_table.add_column("", style="white")
        
        estimate_table.add_row("Operation:", operation)
        estimate_table.add_row("Gas Estimate:", estimate)
        
        console.print(estimate_table)

def format_token_amount(amount: float, decimals: int = None) -> str:
    """Format token amount with appropriate precision."""
    if decimals is None:
        decimals = DEFAULT_TOKEN_DECIMALS["DEFAULT"]
    
    if amount == 0:
        return DISPLAY_FORMATS["ZERO_BALANCE_DISPLAY"]
    
    if amount < DISPLAY_FORMATS["MIN_BALANCE_THRESHOLD"]:
        return f"<{DISPLAY_FORMATS['MIN_BALANCE_THRESHOLD']}"
    
    # Format based on magnitude
    if amount >= 1000000:
        return f"{amount/1000000:.2f}M"
    elif amount >= 1000:
        return f"{amount/1000:.2f}K"
    else:
        return f"{amount:.6f}"

def format_usd_amount(amount: float) -> str:
    """Format USD amount with appropriate precision."""
    if amount == 0:
        return DISPLAY_FORMATS["ZERO_USD_DISPLAY"]
    
    if amount < DISPLAY_FORMATS["MIN_PRICE_THRESHOLD"]:
        return f"<${DISPLAY_FORMATS['MIN_PRICE_THRESHOLD']:.2f}"
    
    if amount >= 1000000:
        return f"${amount/1000000:.2f}M"
    elif amount >= 1000:
        return f"${amount/1000:.1f}K"
    else:
        return f"${amount:.2f}"

def format_address_display(address: str, symbol: str = None) -> str:
    """Format address for display purposes."""
    if not address or address == "N/A":
        return "N/A"
        
    # Check if it's a proper Ethereum address
    if not address.startswith(DISPLAY_FORMATS["ADDRESS_PREFIX"]) or len(address) != DISPLAY_FORMATS["ADDRESS_LENGTH"]:
        return address
    
    # Special handling for ETH
    if symbol and symbol.upper() == "ETH":
        return DISPLAY_FORMATS["NATIVE_TOKEN_DISPLAY"]
    
    # Truncate long addresses
    return f"{address[:8]}...{address[-6:]}"

def create_error_display(error_message: str, title: str = None) -> Panel:
    """Create a formatted error display panel."""
    if title is None:
        title = f"{UI_SYMBOLS['ERROR']} Error"
    
    return Panel(
        error_message,
        title=title,
        border_style="red",
        padding=(1, 2)
    )

def create_success_display(message: str, title: str = None) -> Panel:
    """Create a formatted success display panel."""
    if title is None:
        title = f"{UI_SYMBOLS['SUCCESS']} Success"
    
    return Panel(
        message,
        title=title,
        border_style="green",
        padding=(1, 2)
    )

def create_warning_display(message: str, title: str = None) -> Panel:
    """Create a formatted warning display panel."""
    if title is None:
        title = f"{UI_SYMBOLS['WARNING']} Warning"
    
    return Panel(
        message,
        title=title,
        border_style="yellow",
        padding=(1, 2)
    ) 