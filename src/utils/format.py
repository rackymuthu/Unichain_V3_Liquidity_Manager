"""
Formatting utilities for Unichain CLI.

This module provides functions for formatting various data types
including token amounts, addresses, and other display elements.
"""

from typing import Union

def format_token_amount(amount: Union[float, int]) -> str:
    """
    Format token amount for display.
    
    Args:
        amount: Token amount to format
        
    Returns:
        Formatted amount string
    """
    if amount == 0:
        return "0"
    
    # Handle very large numbers (unlimited approvals)
    if amount >= 1e30:
        return "Unlimited"
    
    # Format based on magnitude
    if amount >= 1e6:
        return f"{amount / 1e6:.2f}M"
    elif amount >= 1e3:
        return f"{amount / 1e3:.2f}K"
    elif amount >= 1:
        return f"{amount:.6f}".rstrip('0').rstrip('.')
    else:
        return f"{amount:.8f}".rstrip('0').rstrip('.')

def format_address(address: str) -> str:
    """
    Format Ethereum address for display.
    
    Args:
        address: Ethereum address
        
    Returns:
        Formatted address string
    """
    if not address or len(address) < 10:
        return address
    
    return f"{address[:6]}...{address[-4:]}"

def format_percentage(value: float, decimals: int = 2) -> str:
    """
    Format percentage for display.
    
    Args:
        value: Percentage value
        decimals: Number of decimal places
        
    Returns:
        Formatted percentage string
    """
    return f"{value:.{decimals}f}%"

def format_usd_amount(amount: float) -> str:
    """
    Format USD amount for display.
    
    Args:
        amount: USD amount
        
    Returns:
        Formatted USD string
    """
    if amount >= 1e6:
        return f"${amount / 1e6:.2f}M"
    elif amount >= 1e3:
        return f"${amount / 1e3:.2f}K"
    else:
        return f"${amount:.2f}"

def format_gas_amount(gas: int) -> str:
    """
    Format gas amount for display.
    
    Args:
        gas: Gas amount
        
    Returns:
        Formatted gas string
    """
    if gas >= 1e6:
        return f"{gas / 1e6:.2f}M"
    elif gas >= 1e3:
        return f"{gas / 1e3:.1f}K"
    else:
        return f"{gas:,}"

def format_wei_to_eth(wei_amount: int) -> str:
    """
    Format wei amount to ETH for display.
    
    Args:
        wei_amount: Amount in wei
        
    Returns:
        Formatted ETH string
    """
    eth_amount = wei_amount / 1e18
    return f"{eth_amount:.6f}".rstrip('0').rstrip('.')

def format_transaction_hash(tx_hash: str) -> str:
    """
    Format transaction hash for display.
    
    Args:
        tx_hash: Transaction hash
        
    Returns:
        Formatted transaction hash
    """
    if not tx_hash or len(tx_hash) < 10:
        return tx_hash
    
    return f"{tx_hash[:10]}...{tx_hash[-6:]}" 