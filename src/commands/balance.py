"""
Balance command for checking ETH and ERC20 token balances.
"""

import click
from typing import Optional

from src.core.tokens.erc20 import get_token_manager
from src.core.web3.client import get_web3_client
from src.utils.display import BalanceDisplay
from src.utils.logger import log_user_action, log_operation_start, log_operation_success, print_step, log_command_start, log_command_end
from src.utils.exceptions import handle_exceptions, ExceptionContext
from src.config import DEFAULT_NETWORK

@click.command()
@click.option('--network', '-n', default=DEFAULT_NETWORK, help=f'Network to use (default: {DEFAULT_NETWORK})')
@click.option('--address', '-a', help='Address to check (default: your wallet address)')
@handle_exceptions
def balance(network: str, address: Optional[str]):
    """Display wallet balance information for ETH and ERC20 tokens."""
    
    # Log command start with clear separator
    log_command_start("balance", {"network": network, "address": address or "own"})
    
    with ExceptionContext("Balance Check"):
        # Log the operation
        log_user_action("balance_check", {
            "network": network, 
            "address": address or "own",
            "operation": "balance_query"
        })
        
        # Connect to blockchain
        print_step("Connecting to blockchain", f"Network: {network}")
        log_operation_start("blockchain_connection", {
            "network": network,
            "operation_type": "balance_check"
        })
        
        client = get_web3_client(network)
        token_manager = get_token_manager(network)
        
        log_operation_success("blockchain_connection", {
            "network": network,
            "chain_id": client.chain_id,
            "block_number": client.block_number
        })
        
        # Determine target address
        target_address = address or client.address
        
        # Validate address format
        if not target_address.startswith('0x') or len(target_address) != 42:
            raise click.ClickException(f"Invalid Ethereum address format: {target_address}")
        
        # Fetch balances
        print_step("Fetching balances", f"Address: {target_address}")
        log_operation_start("balance_fetch", {
            "address": target_address, 
            "network": network,
            "operation_type": "balance_aggregation"
        })
        
        balances = token_manager.get_balances_with_prices(target_address)
        
        log_operation_success("balance_fetch", {
            "address": target_address, 
            "network": network,
            "tokens_found": len(balances),
            "tokens_with_balance": len([b for b in balances if b.get("balance", 0) > 0])
        })
        
        # Display results
        BalanceDisplay.show_balance_table(balances, network, target_address)
        
        # Log command completion
        log_command_end("balance", success=True, details={
            "network": network,
            "address": target_address,
            "tokens_found": len(balances),
            "tokens_with_balance": len([b for b in balances if b.get("balance", 0) > 0])
        }) 