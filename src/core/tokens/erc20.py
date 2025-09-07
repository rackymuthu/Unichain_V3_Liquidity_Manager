"""
ERC20 token interaction utilities.
Provides classes and functions for interacting with ERC20 tokens on Ethereum networks.
Supports balance checking, transfers, approvals, and token management.
"""

from typing import Dict, List, Any, Optional
from decimal import Decimal

from src.core.web3.client import get_web3_client
from src.config import TOKENS
from src.config.constants import ETH_ADDRESS
from src.utils.logger import log_debug, log_error, log_info
from src.utils.exceptions import TokenError, NetworkError
from src.utils.price_fetcher import get_multiple_token_prices

# Standard ERC20 ABI
ERC20_ABI = [
    {
        "constant": True,
        "inputs": [{"name": "_owner", "type": "address"}],
        "name": "balanceOf",
        "outputs": [{"name": "balance", "type": "uint256"}],
        "type": "function"
    },
    {
        "constant": True,
        "inputs": [],
        "name": "decimals",
        "outputs": [{"name": "", "type": "uint8"}],
        "type": "function"
    },
    {
        "constant": True,
        "inputs": [],
        "name": "symbol",
        "outputs": [{"name": "", "type": "string"}],
        "type": "function"
    },
    {
        "constant": True,
        "inputs": [],
        "name": "name",
        "outputs": [{"name": "", "type": "string"}],
        "type": "function"
    },
    {
        "constant": True,
        "inputs": [],
        "name": "totalSupply",
        "outputs": [{"name": "", "type": "uint256"}],
        "type": "function"
    },
    {
        "constant": True,
        "inputs": [
            {"name": "_owner", "type": "address"},
            {"name": "_spender", "type": "address"}
        ],
        "name": "allowance",
        "outputs": [{"name": "", "type": "uint256"}],
        "type": "function"
    },
    {
        "constant": False,
        "inputs": [
            {"name": "_to", "type": "address"},
            {"name": "_value", "type": "uint256"}
        ],
        "name": "transfer",
        "outputs": [{"name": "", "type": "bool"}],
        "type": "function"
    },
    {
        "constant": False,
        "inputs": [
            {"name": "_spender", "type": "address"},
            {"name": "_value", "type": "uint256"}
        ],
        "name": "approve",
        "outputs": [{"name": "", "type": "bool"}],
        "type": "function"
    },
    {
        "constant": False,
        "inputs": [
            {"name": "_from", "type": "address"},
            {"name": "_to", "type": "address"},
            {"name": "_value", "type": "uint256"}
        ],
        "name": "transferFrom",
        "outputs": [{"name": "", "type": "bool"}],
        "type": "function"
    }
]

class ERC20Token:
    """ERC20 token interaction class."""
    
    def __init__(self, address: str, network: str = None):
        self.address = address
        self.client = get_web3_client(network)
        self.contract = self.client.get_contract(address, ERC20_ABI)
        
        # Cache token info
        self._symbol: Optional[str] = None
        self._name: Optional[str] = None
        self._decimals: Optional[int] = None
    
    @property
    def symbol(self) -> str:
        """Get token symbol."""
        if self._symbol is None:
            try:
                self._symbol = self.contract.functions.symbol().call()
            except Exception as e:
                log_error(f"Failed to get symbol for {self.address}: {str(e)}")
                self._symbol = "UNKNOWN"
        return self._symbol
    
    @property
    def name(self) -> str:
        """Get token name."""
        if self._name is None:
            try:
                self._name = self.contract.functions.name().call()
            except Exception as e:
                log_error(f"Failed to get name for {self.address}: {str(e)}")
                self._name = "Unknown Token"
        return self._name
    
    @property
    def decimals(self) -> int:
        """Get token decimals."""
        if self._decimals is None:
            try:
                self._decimals = self.contract.functions.decimals().call()
            except Exception as e:
                log_error(f"Failed to get decimals for {self.address}: {str(e)}")
                self._decimals = 18
        return self._decimals
    
    def get_balance(self, address: str = None) -> float:
        """Get token balance for an address."""
        if not address:
            address = self.client.address
        
        try:
            balance_raw = self.contract.functions.balanceOf(address).call()
            balance = balance_raw / (10 ** self.decimals)
            return float(balance)
            
        except Exception as e:
            raise TokenError(f"Failed to get balance for {self.symbol}: {str(e)}")
    
    def get_allowance(self, owner: str = None, spender: str = None) -> float:
        """Get allowance for a spender."""
        if not owner:
            owner = self.client.address
        
        try:
            allowance_raw = self.contract.functions.allowance(owner, spender).call()
            allowance = allowance_raw / (10 ** self.decimals)
            return float(allowance)
            
        except Exception as e:
            raise TokenError(f"Failed to get allowance for {self.symbol}: {str(e)}")
    
    def approve(self, spender: str, amount: float) -> str:
        """Approve tokens for spending."""
        try:
            # Handle unlimited approval (infinity)
            if amount == float('inf'):
                # Use maximum uint256 value for unlimited approval
                amount_raw = 2**256 - 1
            else:
                # Convert amount to raw units
                amount_raw = int(amount * (10 ** self.decimals))
            
            # Build transaction
            transaction = self.contract.functions.approve(spender, amount_raw).build_transaction({
                'from': self.client.address,
                'gas': 100000,
                'gasPrice': self.client.get_gas_price(),
                'nonce': self.client.get_transaction_count()
            })
            
            # Send transaction
            tx_hash = self.client.send_transaction(transaction)
            
            if amount == float('inf'):
                log_info(f"Approved unlimited {self.symbol} for {spender}")
            else:
                log_info(f"Approved {amount} {self.symbol} for {spender}")
            
            return tx_hash
            
        except Exception as e:
            raise TokenError(f"Failed to approve {self.symbol}: {str(e)}")
    
    def transfer(self, to: str, amount: float) -> str:
        """Transfer tokens to another address."""
        try:
            # Convert amount to raw units
            amount_raw = int(amount * (10 ** self.decimals))
            
            # Build transaction
            transaction = self.contract.functions.transfer(to, amount_raw).build_transaction({
                'from': self.client.address,
                'gas': 100000,
                'gasPrice': self.client.get_gas_price(),
                'nonce': self.client.get_transaction_count()
            })
            
            # Send transaction
            tx_hash = self.client.send_transaction(transaction)
            log_info(f"Transferred {amount} {self.symbol} to {to}")
            
            return tx_hash
            
        except Exception as e:
            raise TokenError(f"Failed to transfer {self.symbol}: {str(e)}")
    
    def get_total_supply(self) -> float:
        """Get total supply of the token."""
        try:
            supply_raw = self.contract.functions.totalSupply().call()
            supply = supply_raw / (10 ** self.decimals)
            return float(supply)
            
        except Exception as e:
            raise TokenError(f"Failed to get total supply for {self.symbol}: {str(e)}")

class TokenManager:
    """Manager for multiple token operations."""
    
    def __init__(self, network: str = None):
        self.network = network
        self.client = get_web3_client(network)
        self.tokens: Dict[str, ERC20Token] = {}
        
        # Load configured tokens
        self._load_configured_tokens()
    
    def _load_configured_tokens(self):
        """Load tokens from configuration."""
        # Filter tokens for current network from the new structure
        network_prefix = f"{self.network}_"
        
        for token_key, token_info in TOKENS.items():
            # Check if this token belongs to current network
            if token_key.startswith(network_prefix):
                symbol = token_info.get("symbol")
                address = token_info.get("address")
                
                if symbol and address and address != ETH_ADDRESS:
                    # Only add ERC20 tokens (skip native ETH with 0x000... address)
                    self.tokens[symbol] = ERC20Token(address, self.network)
    
    def get_token(self, symbol_or_address: str) -> ERC20Token:
        """Get token by symbol or address."""
        # Check if it's a symbol
        if symbol_or_address.upper() in self.tokens:
            return self.tokens[symbol_or_address.upper()]
        
        # Check if it's an address
        if self.client.is_address(symbol_or_address):
            address = self.client.to_checksum_address(symbol_or_address)
            return ERC20Token(address, self.network)
        
        raise TokenError(f"Token not found: {symbol_or_address}")
    
    def resolve_token_address(self, symbol_or_address: str) -> str:
        """Resolve token symbol to address, or return address if already an address."""
        # If it's already an address, return it
        if self.client.is_address(symbol_or_address):
            return self.client.to_checksum_address(symbol_or_address)
        
        # Handle ETH special case
        if symbol_or_address.upper() == 'ETH':
            return ETH_ADDRESS
        
        # Check if it's a configured token symbol
        if symbol_or_address.upper() in self.tokens:
            return self.tokens[symbol_or_address.upper()].address
        
        # Check in network tokens configuration
        network_prefix = f"{self.network}_"
        for token_key, token_info in TOKENS.items():
            if token_key.startswith(network_prefix):
                if token_info.get("symbol", "").upper() == symbol_or_address.upper():
                    return token_info.get("address")
        
        raise TokenError(f"Could not resolve token address for: {symbol_or_address}")
    
    def get_token_decimals(self, address: str) -> int:
        """Get token decimals by address."""
        if address == ETH_ADDRESS:
            return 18
        
        # Check if we have this token cached
        for token in self.tokens.values():
            if token.address.lower() == address.lower():
                return token.decimals
        
        # Create a temporary token instance to get decimals
        try:
            temp_token = ERC20Token(address, self.network)
            return temp_token.decimals
        except Exception as e:
            log_error(f"Failed to get decimals for {address}: {str(e)}")
            return 18  # Default to 18 decimals

    def get_all_balances(self, address: str = None) -> List[Dict[str, Any]]:
        """Get balances for all configured tokens."""
        if not address:
            address = self.client.address
        
        balances = []
        
        # Get ETH balance
        eth_balance = self.client.get_balance(address)
        balances.append({
            "symbol": "ETH",
            "name": "Ethereum",
            "balance": eth_balance,
            "decimals": 18,
            "address": "",
            "price": 0,
            "usd_value": 0
        })
        
        # Get token balances
        for symbol, token in self.tokens.items():
            try:
                balance = token.get_balance(address)
                balances.append({
                    "symbol": symbol,
                    "name": token.name,
                    "balance": balance,
                    "decimals": token.decimals,
                    "address": token.address,
                    "price": 0,
                    "usd_value": 0
                })
            except Exception as e:
                log_error(f"Failed to get balance for {symbol}: {str(e)}")
                balances.append({
                    "symbol": symbol,
                    "name": "Unknown",
                    "balance": 0,
                    "decimals": 18,
                    "address": token.address if symbol in self.tokens else "",
                    "price": 0,
                    "usd_value": 0
                })
        
        return balances
    
    def get_balances_with_prices(self, address: str = None) -> List[Dict[str, Any]]:
        """Get balances with USD prices."""
        balances = self.get_all_balances(address)
        
        # Get symbols for price fetching
        symbols = [balance["symbol"] for balance in balances]
        
        try:
            # Fetch prices
            prices = get_multiple_token_prices(symbols)
            
            # Update balances with prices
            for balance in balances:
                symbol = balance["symbol"]
                price = prices.get(symbol, 0)
                balance["price"] = price
                balance["usd_value"] = balance["balance"] * price
                
        except Exception as e:
            log_error(f"Failed to fetch prices: {str(e)}")
        
        return balances
    
    def add_token(self, symbol: str, address: str):
        """Add a new token to the manager."""
        if self.client.is_address(address):
            address = self.client.to_checksum_address(address)
            self.tokens[symbol.upper()] = ERC20Token(address, self.network)
        else:
            raise TokenError(f"Invalid token address: {address}")
    
    def get_token_info(self, symbol_or_address: str) -> Dict[str, Any]:
        """Get detailed token information."""
        token = self.get_token(symbol_or_address)
        
        return {
            "symbol": token.symbol,
            "name": token.name,
            "decimals": token.decimals,
            "address": token.address,
            "total_supply": token.get_total_supply()
        }

# Global token manager instances cache
_token_managers: Dict[str, TokenManager] = {}

def get_token_manager(network: str) -> TokenManager:
    """Get or create a token manager for the specified network."""
    if network not in _token_managers:
        _token_managers[network] = TokenManager(network)
    return _token_managers[network] 