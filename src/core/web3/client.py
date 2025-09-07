"""
Web3 client for blockchain interactions.
Provides connection management and basic blockchain operations.
"""

import os
from typing import Dict, Any, Optional
from web3 import Web3
from web3.middleware import ExtraDataToPOAMiddleware
from eth_account import Account
from eth_utils import is_address, to_checksum_address

from src.utils.logger import log_info, log_error, log_debug, log_network_operation
from src.utils.exceptions import NetworkError, WalletError
from src.config import NETWORKS, PRIVATE_KEY

class Web3Client:
    """Web3 client for blockchain interactions."""
    
    def __init__(self, network: str):
        self.network = network
        self.network_config = NETWORKS.get(network)
        
        if not self.network_config:
            raise NetworkError(f"Network '{network}' not found in configuration")
        
        self.w3 = None
        self.account = None
        self.address = None
        
        self._connect()
        self._setup_account()
    
    def _connect(self):
        """Connect to the blockchain network."""
        try:
            rpc_url = self.network_config['rpc_url']
            self.w3 = Web3(Web3.HTTPProvider(rpc_url))
            
            # Add PoA middleware for networks that require it
            if self.network_config.get('is_poa', False):
                self.w3.middleware_onion.inject(ExtraDataToPOAMiddleware, layer=0)
            
            # Test connection with a simple call
            try:
                chain_id = self.w3.eth.chain_id
                if chain_id != self.network_config['chain_id']:
                    raise NetworkError(f"Chain ID mismatch: expected {self.network_config['chain_id']}, got {chain_id}")
                
                log_network_operation(self.network, "connection", "success", {
                    "rpc_url": rpc_url,
                    "chain_id": chain_id
                })
                
            except Exception as e:
                log_network_operation(self.network, "connection", "failed", {
                    "rpc_url": rpc_url,
                    "error": str(e)
                })
                raise NetworkError(f"Failed to connect to {self.network}: {str(e)}")
                
        except Exception as e:
            log_network_operation(self.network, "connection", "failed", {
                "rpc_url": self.network_config.get('rpc_url', 'unknown'),
                "error": str(e)
            })
            raise NetworkError(f"Failed to initialize Web3 connection: {str(e)}")
    
    def _setup_account(self):
        """Setup account from private key."""
        if not PRIVATE_KEY:
            raise WalletError("Private key not found in environment variables")
        
        try:
            # Create account from private key
            self.account = Account.from_key(PRIVATE_KEY)
            self.address = self.account.address
            
            log_info(f"Wallet loaded: {self.address}")
            
        except Exception as e:
            raise WalletError(f"Failed to load wallet: {str(e)}")
    
    def get_balance(self, address: str = None) -> float:
        """Get ETH balance for an address."""
        try:
            target_address = address or self.address
            balance_wei = self.w3.eth.get_balance(target_address)
            balance_eth = self.w3.from_wei(balance_wei, 'ether')
            
            log_debug(f"ETH balance for {target_address}: {balance_eth}")
            return float(balance_eth)
            
        except Exception as e:
            log_error(f"Failed to get ETH balance: {str(e)}")
            raise NetworkError(f"Failed to get balance: {str(e)}")
    
    def get_transaction_count(self, address: str = None) -> int:
        """Get transaction count (nonce) for an address."""
        try:
            target_address = address or self.address
            nonce = self.w3.eth.get_transaction_count(target_address)
            return nonce
            
        except Exception as e:
            log_error(f"Failed to get transaction count: {str(e)}")
            raise NetworkError(f"Failed to get transaction count: {str(e)}")
    
    def get_gas_price(self) -> int:
        """Get current gas price."""
        try:
            gas_price = self.w3.eth.gas_price
            log_debug(f"Current gas price: {gas_price}")
            return gas_price
            
        except Exception as e:
            log_error(f"Failed to get gas price: {str(e)}")
            raise NetworkError(f"Failed to get gas price: {str(e)}")
    
    def send_transaction(self, transaction: Dict[str, Any]) -> str:
        """Send a transaction to the network."""
        try:
            # Sign transaction
            signed_txn = self.w3.eth.account.sign_transaction(transaction, PRIVATE_KEY)
            
            # Send transaction - use raw_transaction for web3.py v6+
            tx_hash = self.w3.eth.send_raw_transaction(signed_txn.raw_transaction)
            tx_hash_hex = tx_hash.hex()
            
            log_info(f"Transaction sent: {tx_hash_hex}")
            return tx_hash_hex
            
        except Exception as e:
            log_error(f"Failed to send transaction: {str(e)}")
            raise NetworkError(f"Failed to send transaction: {str(e)}")
    
    def wait_for_transaction(self, tx_hash: str, timeout: int = 120) -> Dict[str, Any]:
        """Wait for transaction confirmation."""
        try:
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=timeout)
            
            if receipt.status == 1:
                log_info(f"Transaction confirmed: {tx_hash}")
            else:
                log_error(f"Transaction failed: {tx_hash}")
            
            return dict(receipt)
            
        except Exception as e:
            log_error(f"Failed to wait for transaction: {str(e)}")
            raise NetworkError(f"Failed to wait for transaction: {str(e)}")
    
    def call_contract(self, contract_address: str, abi: list, function_name: str, *args, **kwargs) -> Any:
        """Call a contract function."""
        try:
            contract = self.w3.eth.contract(address=contract_address, abi=abi)
            function = getattr(contract.functions, function_name)
            result = function(*args, **kwargs).call()
            
            log_debug(f"Contract call successful: {function_name}")
            return result
            
        except Exception as e:
            log_error(f"Contract call failed: {str(e)}")
            raise NetworkError(f"Contract call failed: {str(e)}")
    
    def build_transaction(self, contract_address: str, abi: list, function_name: str, *args, **kwargs) -> Dict[str, Any]:
        """Build a transaction for a contract function."""
        try:
            contract = self.w3.eth.contract(address=contract_address, abi=abi)
            function = getattr(contract.functions, function_name)
            
            # Build transaction
            transaction = function(*args, **kwargs).build_transaction({
                'from': self.address,
                'nonce': self.get_transaction_count(),
                'gasPrice': self.get_gas_price(),
            })
            
            log_debug(f"Transaction built for {function_name}")
            return transaction
            
        except Exception as e:
            log_error(f"Failed to build transaction: {str(e)}")
            raise NetworkError(f"Failed to build transaction: {str(e)}")
    
    def get_contract(self, address: str, abi: list):
        """Get contract instance."""
        try:
            return self.w3.eth.contract(address=address, abi=abi)
            
        except Exception as e:
            log_error(f"Failed to get contract: {str(e)}")
            raise NetworkError(f"Failed to get contract: {str(e)}")
    
    def is_address(self, address: str) -> bool:
        """Check if string is a valid Ethereum address."""
        return is_address(address)
    
    def to_checksum_address(self, address: str) -> str:
        """Convert address to checksum format."""
        return to_checksum_address(address)
    
    @property
    def is_connected(self) -> bool:
        """Check if client is connected to the network."""
        try:
            return self.w3 and self.w3.is_connected()
        except:
            return False
    
    @property
    def chain_id(self) -> int:
        """Get the chain ID of the connected network."""
        return self.w3.eth.chain_id if self.w3 else None
    
    @property
    def block_number(self) -> int:
        """Get the latest block number."""
        return self.w3.eth.block_number if self.w3 else None

# Global client instances cache
_clients: Dict[str, Web3Client] = {}

def get_web3_client(network: str) -> Web3Client:
    """Get or create a Web3 client for the specified network."""
    if network not in _clients:
        _clients[network] = Web3Client(network)
    return _clients[network] 