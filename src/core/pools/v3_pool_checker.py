"""
Uniswap V3 Pool Checker

This module provides functionality to check if Uniswap V3 pools exist
and retrieve pool information from the Uniswap V3 Factory contract.
"""

from typing import Dict, Any, Optional, List
from src.core.web3.client import get_web3_client
from src.config import NETWORKS, ABIS
from src.utils.logger import log_info, log_error, log_debug
from src.utils.exceptions import NetworkError, PoolError
from src.config.constants import FEE_TIERS, ETH_ADDRESS


class V3PoolChecker:
    """Uniswap V3 pool existence checker."""
    
    def __init__(self, network: str):
        self.network = network
        self.network_config = NETWORKS.get(network)
        
        if not self.network_config:
            raise NetworkError(f"Network '{network}' not found in configuration")
        
        self.v3_factory_address = self.network_config.get('v3_factory_address')
        if not self.v3_factory_address:
            raise NetworkError(f"V3 factory address not configured for network '{network}'")
        
        self.client = get_web3_client(network)
        self.v3_factory_abi = ABIS.get('UniswapV3Factory')
        
        if not self.v3_factory_abi:
            raise NetworkError("UniswapV3Factory ABI not found")
        
        # Check if the factory contract exists at the address
        try:
            code = self.client.w3.eth.get_code(self.v3_factory_address)
            if code == b'':
                raise NetworkError(f"No contract found at V3 factory address {self.v3_factory_address} on network '{network}'. Uniswap V3 may not be deployed on this network.")
        except Exception as e:
            raise NetworkError(f"Failed to check V3 factory contract: {str(e)}")
        
        self.factory_contract = self.client.get_contract(
            self.v3_factory_address, 
            self.v3_factory_abi
        )
    
    def check_pool_exists(self, token0: str, token1: str, fee: int) -> Dict[str, Any]:
        """
        Check if a Uniswap V3 pool exists for the given token pair and fee.
        
        Args:
            token0: Address of the first token
            token1: Address of the second token  
            fee: Fee tier (500, 3000, 10000)
            
        Returns:
            Dict containing pool existence info and details
        """
        try:
            # Convert ETH address to zero address for native token
            if token0.upper() == "ETH" or token0 == ETH_ADDRESS:
                token0 = self.network_config.get('wrapped_native', ETH_ADDRESS)
            if token1.upper() == "ETH" or token1 == ETH_ADDRESS:
                token1 = self.network_config.get('wrapped_native', ETH_ADDRESS)
            
            # Validate addresses
            if not self.client.is_address(token0):
                raise PoolError(f"Invalid token0 address: {token0}")
            if not self.client.is_address(token1):
                raise PoolError(f"Invalid token1 address: {token1}")
            
            # Convert to checksum addresses
            token0 = self.client.to_checksum_address(token0)
            token1 = self.client.to_checksum_address(token1)
            
            # Validate fee tier
            if fee not in FEE_TIERS:
                raise PoolError(f"Invalid fee tier: {fee}. Valid tiers: {list(FEE_TIERS.keys())}")
            
            # Get pool address from factory
            pool_address = self.factory_contract.functions.getPool(
                token0, token1, fee
            ).call()
            
            # Check if pool exists (non-zero address)
            pool_exists = pool_address != ETH_ADDRESS
            
            result = {
                "exists": pool_exists,
                "pool_address": pool_address if pool_exists else None,
                "token0": token0,
                "token1": token1,
                "fee": fee,
                "fee_percentage": fee / 10000,
                "network": self.network,
                "factory_address": self.v3_factory_address
            }
            
            if pool_exists:
                log_info(f"V3 Pool found: {token0}/{token1} (fee: {fee/10000}%) at {pool_address}")
            else:
                log_info(f"V3 Pool does not exist: {token0}/{token1} (fee: {fee/10000}%)")
            
            return result
            
        except Exception as e:
            log_error(f"Error checking V3 pool existence: {str(e)}")
            raise PoolError(f"Failed to check pool existence: {str(e)}")
    
    def check_multiple_pools(self, token0: str, token1: str, fees: List[int] = None) -> List[Dict[str, Any]]:
        """
        Check multiple fee tiers for a token pair.
        
        Args:
            token0: Address of the first token
            token1: Address of the second token
            fees: List of fee tiers to check (default: all standard fees)
            
        Returns:
            List of pool existence results for each fee tier
        """
        if fees is None:
            fees = list(FEE_TIERS.keys())
        
        results = []
        for fee in fees:
            try:
                result = self.check_pool_exists(token0, token1, fee)
                results.append(result)
            except Exception as e:
                log_error(f"Error checking pool for fee {fee}: {str(e)}")
                results.append({
                    "exists": False,
                    "error": str(e),
                    "fee": fee,
                    "token0": token0,
                    "token1": token1
                })
        
        return results
    
    def get_pool_info(self, token0: str, token1: str, fee: int) -> Dict[str, Any]:
        """
        Get detailed information about a V3 pool if it exists.
        
        Args:
            token0: Address of the first token
            token1: Address of the second token
            fee: Fee tier
            
        Returns:
            Dict containing detailed pool information
        """
        pool_check = self.check_pool_exists(token0, token1, fee)
        
        if not pool_check["exists"]:
            return pool_check
        
        try:
            # Add additional pool information
            pool_check.update({
                "fee_tier_name": FEE_TIERS[fee]["name"],
                "tick_spacing": FEE_TIERS[fee]["tick_spacing"],
                "explorer_url": f"{self.network_config.get('explorer_url', '')}/address/{pool_check['pool_address']}"
            })
            
            return pool_check
            
        except Exception as e:
            log_error(f"Error getting detailed pool info: {str(e)}")
            pool_check["error"] = str(e)
            return pool_check


def get_v3_pool_checker(network: str) -> V3PoolChecker:
    """Get or create a V3 pool checker for the specified network."""
    return V3PoolChecker(network) 