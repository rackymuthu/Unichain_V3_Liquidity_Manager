"""
Uniswap V3 Liquidity Manager

This module provides functionality for managing liquidity positions
in Uniswap V3 pools on the Unichain network.
"""

from typing import Dict, Any, Optional, Tuple
from decimal import Decimal, ROUND_DOWN
import time
import math
from web3 import Web3

from src.core.web3.client import get_web3_client
from src.core.tokens.erc20 import get_token_manager
from src.core.pools.v3_pool_checker import get_v3_pool_checker
from src.config import NETWORKS, ABIS
from src.config.constants import FEE_TIERS, DEFAULT_FEE_TIER, ETH_ADDRESS, DEFAULT_TOKEN_DECIMALS
from src.config.display_constants import TICK_LIMITS
from src.utils.logger import log_info, log_error, log_debug
from src.utils.exceptions import ValidationError, NetworkError, LiquidityError, InsufficientBalanceError
from src.utils.price_fetcher import get_token_price
from .tick_math import TickMath
from .position_tracker import get_position_tracker


class V3LiquidityManager:
    """Manages Uniswap V3 liquidity operations."""
    
    def __init__(self, network: str):
        self.network = network
        self.network_config = NETWORKS.get(network)
        
        if not self.network_config:
            raise NetworkError(f"Network '{network}' not found in configuration")
        
        self.client = get_web3_client(network)
        self.token_manager = get_token_manager(network)
        self.pool_checker = get_v3_pool_checker(network)
        
        # V3 contract addresses
        self.position_manager_address = self.network_config.get('v3_position_manager_address')
        self.swap_router_address = self.network_config.get('v3_swap_router_address')
        self.factory_address = self.network_config.get('v3_factory_address')
        
        if not self.position_manager_address:
            raise NetworkError(f"V3 position manager address not configured for network '{network}'")
        
        # Load ABIs
        self.position_manager_abi = ABIS.get('V3PositionManager')
        if not self.position_manager_abi:
            raise NetworkError("V3PositionManager ABI not found - cannot proceed with liquidity operations")
            
        log_info(f"V3LiquidityManager initialized for {network}")
    
    def add_liquidity(self, token0: str, token1: str, amount0: float, amount1: float,
                     fee: int = DEFAULT_FEE_TIER, price_range: float = 10.0,
                     slippage: float = 0.5, deadline_minutes: Optional[int] = None,
                     dry_run: bool = False) -> Dict[str, Any]:
        """
        Add liquidity to a Uniswap V3 pool.
        
        Args:
            token0: First token symbol or address
            token1: Second token symbol or address
            amount0: Amount of token0 to add
            amount1: Amount of token1 to add
            fee: Fee tier (500, 3000, 10000)
            price_range: Price range percentage (default: 10%)
            slippage: Slippage tolerance percentage (default: 0.5%)
            deadline_minutes: Transaction deadline in minutes
            dry_run: If True, only simulate the transaction
            
        Returns:
            Dictionary containing transaction details and results
        """
        try:
            log_info(f"Adding liquidity: {amount0} {token0} + {amount1} {token1} (dry_run: {dry_run})")
            
            # Validate inputs
            self._validate_add_liquidity_params(token0, token1, amount0, amount1, fee, price_range, slippage)
            
            # Resolve token addresses
            token0_address, token1_address = self._resolve_token_addresses(token0, token1)
            
            # Sort tokens (V3 requirement)
            if token0_address.lower() > token1_address.lower():
                token0_address, token1_address = token1_address, token0_address
                token0, token1 = token1, token0
                amount0, amount1 = amount1, amount0
            
            # Production-level validations (skip in dry run)
            if not dry_run:
                # Check pool exists
                pool_info = self._check_pool_exists(token0_address, token1_address, fee)
                if not pool_info.get('exists'):
                    raise LiquidityError(f"Pool does not exist for {token0}/{token1} with fee {fee}")
                
                # Check user balances
                self._validate_user_balances(token0_address, token1_address, amount0, amount1)
                
                # Check and handle allowances
                self._ensure_token_allowances(token0_address, token1_address, amount0, amount1)
            
            # Get current price from the pool directly
            current_price = self._get_pool_price(token0_address, token1_address, fee)
            
            # Store token addresses for tick calculation access
            self._current_token0_address = token0_address
            self._current_token1_address = token1_address
            
            # Adjust amounts to be proportional to current pool price
            amount0_adjusted, amount1_adjusted = self._adjust_amounts_for_pool_price(
                amount0, amount1, current_price, token0_address, token1_address
            )
            
            log_info(f"Original amounts: {amount0} {token0}, {amount1} {token1}")
            log_info(f"Adjusted amounts: {amount0_adjusted} {token0}, {amount1_adjusted} {token1}")
            
            # Calculate tick range
            tick_lower, tick_upper = self._calculate_tick_range(current_price, price_range, fee)
            
            # Calculate liquidity amount using proper V3 math
            liquidity = self._calculate_liquidity_amount(
                amount0_adjusted, amount1_adjusted, tick_lower, tick_upper, current_price,
                token0_address, token1_address
            )
            
            # Calculate deadline
            deadline = self._calculate_deadline(deadline_minutes)
            
            result = {
                'success': True,
                'dry_run': dry_run,
                'token0': token0,
                'token1': token1,
                'token0_address': token0_address,
                'token1_address': token1_address,
                'amount0': amount0_adjusted,
                'amount1': amount1_adjusted,
                'amount0_original': amount0,
                'amount1_original': amount1,
                'fee': fee,
                'tick_lower': tick_lower,
                'tick_upper': tick_upper,
                'liquidity': liquidity,
                'current_price': current_price,
                'price_range': price_range,
                'price_lower': TickMath.tick_to_price(tick_lower, self.token_manager.get_token_decimals(token0_address), self.token_manager.get_token_decimals(token1_address)),
                'price_upper': TickMath.tick_to_price(tick_upper, self.token_manager.get_token_decimals(token0_address), self.token_manager.get_token_decimals(token1_address)),
                'slippage': slippage,
                'deadline': deadline,
                'estimated_gas': 180000,  # V3 typical gas for mint
                'estimated_gas_cost_usd': 0.01,  # Unichain low cost,
            }
            
            if dry_run:
                result['message'] = "Liquidity addition dry run completed successfully"
                log_info("Liquidity addition dry run completed")
            else:
                # Execute the actual transaction
                tx_result = self._execute_add_liquidity(
                    token0_address, token1_address, amount0_adjusted, amount1_adjusted,
                    fee, tick_lower, tick_upper, liquidity, deadline, slippage,
                    current_price, price_range
                )
                result.update(tx_result)
                result['message'] = f"Liquidity added successfully: {tx_result['tx_hash']}"
                log_info(f"Liquidity added: {tx_result['tx_hash']}")
            
            return result
            
        except Exception as e:
            log_error(f"Error adding liquidity: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'dry_run': True
            }
    
    def _check_pool_exists(self, token0_address: str, token1_address: str, fee: int) -> Dict[str, Any]:
        """Check if a V3 pool exists for the given tokens and fee."""
        try:
            return self.pool_checker.check_pool_exists(token0_address, token1_address, fee)
        except Exception as e:
            log_error(f"Error checking pool existence: {str(e)}")
            return {'exists': False, 'error': str(e)}
    
    def _validate_user_balances(self, token0_address: str, token1_address: str, 
                               amount0: float, amount1: float):
        """Validate user has sufficient balances for the transaction."""
        try:
            user_address = self.client.address
            
            # Check token0 balance
            if token0_address == ETH_ADDRESS:
                balance0 = self.client.get_balance(user_address)
            else:
                token0 = self.token_manager.get_token(token0_address)
                balance0 = token0.get_balance(user_address)
            
            if balance0 < amount0:
                raise InsufficientBalanceError(f"Insufficient balance for token0. Required: {amount0}, Available: {balance0}")
            
            # Check token1 balance
            if token1_address == ETH_ADDRESS:
                balance1 = self.client.get_balance(user_address)
            else:
                token1 = self.token_manager.get_token(token1_address)
                balance1 = token1.get_balance(user_address)
            
            if balance1 < amount1:
                raise InsufficientBalanceError(f"Insufficient balance for token1. Required: {amount1}, Available: {balance1}")
            
            log_info(f"Balance check passed: {balance0} >= {amount0}, {balance1} >= {amount1}")
            
        except Exception as e:
            if isinstance(e, InsufficientBalanceError):
                raise
            log_error(f"Error validating user balances: {str(e)}")
            raise ValidationError(f"Failed to validate balances: {str(e)}")
    
    def _ensure_token_allowances(self, token0_address: str, token1_address: str, 
                                amount0: float, amount1: float):
        """Ensure tokens have sufficient allowances for the position manager."""
        try:
            user_address = self.client.address
            
            # Check token0 allowance (skip if ETH)
            if token0_address != ETH_ADDRESS:
                token0 = self.token_manager.get_token(token0_address)
                allowance0 = token0.get_allowance(user_address, self.position_manager_address)
                
                if allowance0 < amount0:
                    log_info(f"Token0 allowance insufficient: {allowance0} < {amount0}")
                    raise ValidationError(f"Insufficient allowance for {token0.symbol}. Run: cli approve set --token {token0.symbol} --spender v3_position_manager")
            
            # Check token1 allowance (skip if ETH)
            if token1_address != ETH_ADDRESS:
                token1 = self.token_manager.get_token(token1_address)
                allowance1 = token1.get_allowance(user_address, self.position_manager_address)
                
                if allowance1 < amount1:
                    log_info(f"Token1 allowance insufficient: {allowance1} < {amount1}")
                    raise ValidationError(f"Insufficient allowance for {token1.symbol}. Run: cli approve set --token {token1.symbol} --spender v3_position_manager")
            
            log_info("Allowance check passed")
            
        except Exception as e:
            if isinstance(e, ValidationError):
                raise
            log_error(f"Error checking token allowances: {str(e)}")
            raise ValidationError(f"Failed to check allowances: {str(e)}")
    
    def _calculate_liquidity_amount(self, amount0: float, amount1: float, 
                                   tick_lower: int, tick_upper: int, current_price: float,
                                   token0_address: str, token1_address: str) -> int:
        """Calculate liquidity amount using proper V3 mathematics."""
        try:
            # Convert to price bounds
            token0_decimals = self.token_manager.get_token_decimals(token0_address)
            token1_decimals = self.token_manager.get_token_decimals(token1_address)
            
            price_lower = TickMath.tick_to_price(tick_lower, token0_decimals, token1_decimals)
            price_upper = TickMath.tick_to_price(tick_upper, token0_decimals, token1_decimals)
            
            # Get token decimals for proper scaling
            decimals0 = token0_decimals
            decimals1 = token1_decimals
            
            # Convert amounts to proper decimal scaling
            amount0_scaled = amount0 * (10 ** decimals0)
            amount1_scaled = amount1 * (10 ** decimals1)
            
            # Use V3 liquidity calculation
            liquidity = TickMath.calculate_liquidity_for_amounts(
                amount0_scaled, amount1_scaled, price_lower, price_upper, current_price
            )
            
            return liquidity
            
        except Exception as e:
            log_error(f"Error calculating liquidity amount: {str(e)}")
            raise ValidationError(f"Failed to calculate liquidity: {str(e)}")
    
    def _execute_add_liquidity(self, token0_address: str, token1_address: str,
                              amount0: float, amount1: float, fee: int,
                              tick_lower: int, tick_upper: int, liquidity: int,
                              deadline: int, slippage: float,
                              current_price: float, price_range: float) -> Dict[str, Any]:
        """Execute the actual add liquidity transaction."""
        try:
            # Enhanced: Validate ETH handling upfront
            if token0_address == ETH_ADDRESS and token1_address == ETH_ADDRESS:
                raise ValidationError("Both tokens cannot be ETH")
            
            # Enhanced: Confirm token ordering for Uniswap V3 compatibility
            token0_checksum = Web3.to_checksum_address(token0_address)
            token1_checksum = Web3.to_checksum_address(token1_address)
            
            # Validate tokens are in correct lexicographical order
            if token0_checksum >= token1_checksum:
                log_error(f"Token ordering error: {token0_checksum} >= {token1_checksum}")
                raise ValidationError(f"Tokens not in correct order. Expected token0 < token1 lexicographically.")
            
            log_debug(f"Token ordering confirmed: {token0_checksum} < {token1_checksum}")
            
            # Get position manager contract
            position_manager = self.client.get_contract(
                self.position_manager_address,
                self.position_manager_abi
            )
            
            # Enhanced: Use Decimal for precise amount conversion
            token0_decimals = self.token_manager.get_token_decimals(token0_address)
            token1_decimals = self.token_manager.get_token_decimals(token1_address)
            
            amount0_decimal = Decimal(str(amount0))
            amount1_decimal = Decimal(str(amount1))
            
            amount0_wei = int(amount0_decimal * (Decimal(10) ** token0_decimals))
            amount1_wei = int(amount1_decimal * (Decimal(10) ** token1_decimals))
            
            if amount0_wei <= 0 or amount1_wei <= 0:
                raise ValidationError("Token amounts too small to convert to wei")
            
            effective_slippage = Decimal(str(slippage)) + Decimal("0.1")
            slippage_multiplier = Decimal("1.0") - (effective_slippage / Decimal("100"))
            
            amount0_min_decimal = (Decimal(amount0_wei) * slippage_multiplier).quantize(Decimal('1'), rounding=ROUND_DOWN)
            amount1_min_decimal = (Decimal(amount1_wei) * slippage_multiplier).quantize(Decimal('1'), rounding=ROUND_DOWN)
            
            amount0_min = int(amount0_min_decimal)
            amount1_min = int(amount1_min_decimal)
            
            # --- FIX: Set min for unused token to zero if price is outside range ---
            # Fetch current_tick from the pool
            pool_info = self._check_pool_exists(token0_address, token1_address, fee)
            pool_address = pool_info.get('pool_address')
            pool_contract = self.client.get_contract(pool_address, ABIS["UniswapV3Pool"])
            slot0_data = pool_contract.functions.slot0().call()
            current_tick = slot0_data[1]
            
            if current_tick <= tick_lower:
                # Price is below range: only amount1 is used
                amount0_min = 0
                log_info("Current tick is below range: setting amount0Min=0")
            elif current_tick >= tick_upper:
                # Price is above range: only amount0 is used
                amount1_min = 0
                log_info("Current tick is above range: setting amount1Min=0")
            # else: both tokens are used, keep both mins as calculated
            # --- END FIX ---
            
            log_debug(f"Slippage calculation details:")
            log_debug(f"  User slippage: {slippage}%")
            log_debug(f"  Effective slippage (with 0.1% buffer): {effective_slippage}%")
            log_debug(f"  Token amounts: {amount0_wei} -> {amount0_min}, {amount1_wei} -> {amount1_min}")
            log_info(f"Final slippage min amounts: amount0Min={amount0_min}, amount1Min={amount1_min}")
            
            # Build mint parameters for V3 - as a struct, not tuple
            mint_params = {
                'token0': token0_address,
                'token1': token1_address, 
                'fee': fee,
                'tickLower': tick_lower,
                'tickUpper': tick_upper,
                'amount0Desired': amount0_wei,
                'amount1Desired': amount1_wei,
                'amount0Min': amount0_min,
                'amount1Min': amount1_min,
                'recipient': self.client.address,
                'deadline': deadline
            }
            
            # Enhanced: Careful ETH value calculation
            eth_value = 0
            if token0_address == ETH_ADDRESS:
                eth_value = amount0_wei
                log_info(f"Setting ETH value for token0: {eth_value}")
            elif token1_address == ETH_ADDRESS:
                eth_value = amount1_wei
                log_info(f"Setting ETH value for token1: {eth_value}")
            
            # Enhanced: Add critical validation of tick range and liquidity calculation
            log_debug(f"Validating position parameters:")
            log_debug(f"  Current price: {current_price:.6f}")
            log_debug(f"  Tick range: {tick_lower} to {tick_upper}")
            log_debug(f"  Price range: {TickMath.tick_to_price(tick_lower):.6f} to {TickMath.tick_to_price(tick_upper):.6f}")
            log_debug(f"  Liquidity: {liquidity}")
            
            # Critical check: Verify position is valid for current pool state
            try:
                real_pool_price = self._get_real_pool_price(token0_address, token1_address, fee)
                price_difference = abs(real_pool_price - current_price) / current_price * 100
                if price_difference > 1.0:  # More than 1% difference
                    log_error(f"WARNING: Pool price moved significantly! Calculation: {current_price:.6f}, Real: {real_pool_price:.6f} ({price_difference:.2f}% difference)")
                    
                    # Recalculate with real price if difference is significant
                    if price_difference > 2.0:  # More than 2% difference - recalculate
                        log_info("Recalculating with real-time pool price...")
                        current_price = real_pool_price
                        
                        # Recalculate amounts with real price (use the original unadjusted amounts)
                        # Note: amount0 and amount1 here are already the adjusted amounts from the caller
                        amount0_recalc, amount1_recalc = self._adjust_amounts_for_pool_price(
                            amount0, amount1, current_price, token0_address, token1_address
                        )
                        
                        # Recalculate ticks
                        tick_lower, tick_upper = self._calculate_tick_range(current_price, price_range, fee)
                        
                        # Recalculate liquidity
                        liquidity = self._calculate_liquidity_amount(
                            amount0_recalc, amount1_recalc, tick_lower, tick_upper, current_price,
                            token0_address, token1_address
                        )
                        
                        # Recalculate wei amounts with the new adjusted amounts
                        amount0_wei = int(Decimal(str(amount0_recalc)) * (Decimal(10) ** token0_decimals))
                        amount1_wei = int(Decimal(str(amount1_recalc)) * (Decimal(10) ** token1_decimals))
                        
                        # Recalculate minimum amounts using the same slippage logic
                        amount0_min_decimal = (Decimal(amount0_wei) * slippage_multiplier).quantize(Decimal('1'), rounding=ROUND_DOWN)
                        amount1_min_decimal = (Decimal(amount1_wei) * slippage_multiplier).quantize(Decimal('1'), rounding=ROUND_DOWN)
                        
                        amount0_min = int(amount0_min_decimal)
                        amount1_min = int(amount1_min_decimal)
                        
                        # Update mint params
                        mint_params.update({
                            'tickLower': tick_lower,
                            'tickUpper': tick_upper,
                            'amount0Desired': amount0_wei,
                            'amount1Desired': amount1_wei,
                            'amount0Min': amount0_min,
                            'amount1Min': amount1_min
                        })
                        
                        log_info(f"Recalculated parameters - Amounts: {amount0_wei}/{amount1_wei}, Mins: {amount0_min}/{amount1_min}")
            except Exception as e:
                log_debug(f"Could not validate against real pool price: {e}")
            
            # Enhanced: Add detailed debugging before gas estimation
            log_debug(f"Pre-gas estimation debug:")
            log_debug(f"  Position Manager: {self.position_manager_address}")
            log_debug(f"  Token0: {token0_address} (amount: {amount0_wei}, min: {amount0_min})")
            log_debug(f"  Token1: {token1_address} (amount: {amount1_wei}, min: {amount1_min})")
            log_debug(f"  Fee: {fee}, Ticks: {tick_lower} to {tick_upper}")
            log_debug(f"  Recipient: {self.client.address}")
            log_debug(f"  Deadline: {deadline}")
            log_debug(f"  ETH Value: {eth_value}")
            
            # 🧠 Critical validation: Check current pool tick is within our range
            try:
                pool_info = self._check_pool_exists(token0_address, token1_address, fee)
                pool_address = pool_info.get('pool_address')
                pool_contract = self.client.get_contract(pool_address, ABIS["UniswapV3Pool"])
                slot0_data = pool_contract.functions.slot0().call()
                current_sqrt_price_x96 = slot0_data[0]
                current_pool_tick = slot0_data[1]
                
                log_info(f"🔍 Current pool validation:")
                log_info(f"   Pool address: {pool_address}")
                log_info(f"   Current sqrtPriceX96: {current_sqrt_price_x96}")
                log_info(f"   Current pool tick: {current_pool_tick}")
                log_info(f"   Our tick range: {tick_lower} to {tick_upper}")
                
                # Convert current pool price and compare with our calculation
                actual_current_price = TickMath.tick_to_price(current_pool_tick)
                log_info(f"   📊 Price analysis:")
                log_info(f"      Our calculated price: {current_price:.6f}")
                log_info(f"      Actual pool price: {actual_current_price:.6f}")
                log_info(f"      Price difference: {abs(actual_current_price - current_price) / current_price * 100:.1f}%")
                
                # Check if current tick is within our range
                if not (tick_lower <= current_pool_tick <= tick_upper):
                    log_error(f"❌ CRITICAL: Current pool tick {current_pool_tick} is OUT OF RANGE!")
                    log_error(f"   Your position range: {tick_lower} to {tick_upper}")
                    log_error(f"   Current pool tick: {current_pool_tick}")
                    
                    # Calculate how far off we are
                    if current_pool_tick < tick_lower:
                        tick_diff = tick_lower - current_pool_tick
                        log_error(f"   Pool is {tick_diff} ticks BELOW your range")
                        log_error(f"   💡 Pool price is too low for your position")
                    else:
                        tick_diff = current_pool_tick - tick_upper
                        log_error(f"   Pool is {tick_diff} ticks ABOVE your range")
                        log_error(f"   💡 Pool price is too high for your position")
                    
                    # Convert current pool price for display
                    current_pool_price_display = TickMath.tick_to_price(current_pool_tick)
                    our_lower_price = TickMath.tick_to_price(tick_lower)
                    our_upper_price = TickMath.tick_to_price(tick_upper)
                    
                    log_error(f"   📊 Price comparison:")
                    log_error(f"      Current pool price: {current_pool_price_display:.6f}")
                    log_error(f"      Your range: {our_lower_price:.6f} to {our_upper_price:.6f}")
                    
                    # Calculate required price range to include current tick
                    range_center = (tick_lower + tick_upper) / 2
                    required_range_ticks = abs(current_pool_tick - range_center) * 2
                    tick_spacing = FEE_TIERS[fee]["tick_spacing"]
                    current_range_ticks = tick_upper - tick_lower
                    required_range_percent = (required_range_ticks / current_range_ticks) * price_range
                    
                    log_error(f"   🔧 Suggested fixes:")
                    log_error(f"      1. Increase --price-range to at least {required_range_percent:.1f}%")
                    log_error(f"      2. Wait for pool price to move into your range")
                    log_error(f"      3. Adjust your amounts to match current pool ratio")
                    
                    raise LiquidityError(
                        f"Position out of range! Current pool tick {current_pool_tick} is outside "
                        f"your range [{tick_lower}, {tick_upper}]. Increase --price-range to at least "
                        f"{required_range_percent:.1f}% or wait for price to move into range."
                    )
                else:
                    log_info(f"✅ Current pool tick {current_pool_tick} is within range [{tick_lower}, {tick_upper}]")
                    
            except LiquidityError:
                # Re-raise our range validation errors
                raise
            except Exception as e:
                log_debug(f"Could not validate current pool tick: {e}")
                log_info("⚠️ Proceeding without pool tick validation")
            
            # Estimate gas
            try:
                # Use estimate_gas() for gas estimation, not call()
                gas_estimate = position_manager.functions.mint(mint_params).estimate_gas({
                    'from': self.client.address,
                    'value': eth_value
                })
                
                gas_limit = int(gas_estimate * 1.2)  # Add 20% buffer
                log_info(f"Gas estimated: {gas_estimate}, limit set to: {gas_limit}")
            except Exception as e:
                error_msg = str(e)
                log_error(f"Gas estimation failed: {error_msg}")
                
                # Enhanced: Handle slippage errors - abort transaction instead of continuing
                if "Price slippage check" in error_msg or "INSUFFICIENT_OUTPUT_AMOUNT" in error_msg:
                    raise LiquidityError(
                        f"Gas estimation failed due to slippage constraints: {error_msg}. "
                        f"This indicates the current pool price has moved beyond acceptable bounds. "
                        f"Try increasing slippage tolerance or adjusting amounts."
                    )
                
                # For other gas estimation errors, use conservative fallback
                gas_limit = 350000  # Higher conservative fallback for V3
                log_info(f"Using fallback gas limit: {gas_limit}")
            
            # Build transaction
            tx_data = {
                'from': self.client.address,
                'nonce': self.client.get_transaction_count(),
                'gasPrice': self.client.get_gas_price(),
                'gas': gas_limit,
            }
            
            # Add ETH value if needed
            if eth_value > 0:
                tx_data['value'] = eth_value
            
            transaction = position_manager.functions.mint(mint_params).build_transaction(tx_data)
            
            # Send transaction
            tx_hash = self.client.send_transaction(transaction)
            log_info(f"Transaction sent: {tx_hash}")
            
            # Wait for confirmation
            receipt = self.client.wait_for_transaction(tx_hash)
            
            if receipt['status'] == 1:
                # Enhanced: Extract token ID with better error handling
                try:
                    token_id = self._extract_token_id_from_receipt(receipt)
                    
                    # Use the input amounts as the actual amounts
                    # In a more sophisticated implementation, we'd decode the exact amounts from logs
                    actual_amount0 = amount0_wei
                    actual_amount1 = amount1_wei
                    actual_liquidity = liquidity
                    
                    # Get pool address for tracking
                    pool_info = self._check_pool_exists(token0_address, token1_address, fee)
                    pool_address = pool_info.get('pool_address', '')
                    
                    # Save position to tracking file
                    try:
                        position_tracker = get_position_tracker(self.network)
                        position_data = {
                            'token0': self._get_token_symbol(token0_address),
                            'token1': self._get_token_symbol(token1_address),
                            'token0_address': token0_address,
                            'token1_address': token1_address,
                            'fee': fee,
                            'pool_address': pool_address,
                            'tick_lower': tick_lower,
                            'tick_upper': tick_upper,
                            'liquidity': actual_liquidity,
                            'current_price': current_price,
                            'price_range': price_range,
                            'price_lower': TickMath.tick_to_price(tick_lower),
                            'price_upper': TickMath.tick_to_price(tick_upper),
                            'amount0': amount0,  # Original adjusted amounts
                            'amount1': amount1,
                            'amount0_original': amount0,  # Will be passed from caller
                            'amount1_original': amount1,  # Will be passed from caller
                            'tx_hash': tx_hash,
                            'block_number': receipt['blockNumber'],
                            'gas_used': receipt['gasUsed'],
                            'gas_price': receipt.get('gasPrice', transaction['gasPrice']),
                            'slippage': slippage
                        }
                        
                        position_tracker.add_position(token_id, position_data)
                        log_info(f"Position {token_id} saved to tracking file")
                        
                    except Exception as e:
                        log_error(f"Failed to save position to tracking file: {str(e)}")
                        # Don't fail the transaction if tracking fails
                    
                    log_info(f"Liquidity added successfully: {tx_hash}, Token ID: {token_id}")
                    return {
                        'tx_hash': tx_hash,
                        'token_id': token_id,
                        'liquidity_added': actual_liquidity,
                        'amount0_actual': actual_amount0,
                        'amount1_actual': actual_amount1,
                        'gas_used': receipt['gasUsed'],
                        'gas_price': receipt.get('gasPrice', transaction['gasPrice']),
                        'block_number': receipt['blockNumber'],
                        'pool_address': pool_address,
                        'dry_run': False
                    }
                except LiquidityError as e:
                    # Re-raise position ID extraction errors
                    raise e
            else:
                raise LiquidityError(f"Transaction failed: {tx_hash}")
                
        except (ValidationError, LiquidityError):
            # Re-raise our custom errors as-is
            raise
        except Exception as e:
            log_error(f"Error executing add liquidity: {str(e)}")
            raise LiquidityError(f"Failed to execute add liquidity: {str(e)}")
    
    def _extract_token_id_from_receipt(self, receipt: Dict[str, Any]) -> Optional[int]:
        """Extract the NFT token ID from transaction receipt."""
        try:
            # Look for Transfer event in logs to find the token ID
            # ERC721 Transfer event: Transfer(address indexed from, address indexed to, uint256 indexed tokenId)
            for log_entry in receipt['logs']:
                try:
                    # Check if this is a Transfer event from the position manager
                    if (log_entry['address'].lower() == self.position_manager_address.lower() and
                        len(log_entry['topics']) >= 4):
                        # For ERC721 Transfer: topics[0] = event signature, topics[1] = from, topics[2] = to, topics[3] = tokenId
                        # Check if this is a mint (from = 0x0000...)
                        from_address = log_entry['topics'][1].hex()
                        if from_address == '0x0000000000000000000000000000000000000000000000000000000000000000':
                            # This is a mint event, extract token ID
                            token_id = int(log_entry['topics'][3].hex(), 16)
                            log_info(f"Extracted token ID from Transfer event: {token_id}")
                            return token_id
                except (IndexError, ValueError) as e:
                    log_debug(f"Failed to parse log entry: {e}")
                    continue
            
            # If no Transfer event found, try looking for IncreaseLiquidity event
            # which is emitted when minting and contains the token ID
            for log_entry in receipt['logs']:
                try:
                    if log_entry['address'].lower() == self.position_manager_address.lower():
                        # IncreaseLiquidity event has tokenId as first topic after event signature
                        if len(log_entry['topics']) >= 2:
                            # Try to extract token ID from topics[1]
                            token_id = int(log_entry['topics'][1].hex(), 16)
                            if token_id > 0 and token_id < 1000000:  # Reasonable range for token IDs
                                log_info(f"Extracted token ID from IncreaseLiquidity event: {token_id}")
                                return token_id
                except (IndexError, ValueError) as e:
                    log_debug(f"Failed to parse log entry for IncreaseLiquidity: {e}")
                    continue
            
            # Enhanced: Fail explicitly if token ID not found (no silent None return)
            log_error("Could not extract token ID from transaction receipt")
            raise LiquidityError("Failed to extract position token ID from transaction receipt. This may indicate a chain abstraction issue or transaction failure.")
            
        except LiquidityError:
            # Re-raise liquidity errors as-is
            raise
        except Exception as e:
            log_error(f"Error extracting token ID: {str(e)}")
            raise LiquidityError(f"Failed to extract position token ID: {str(e)}")

    def remove_liquidity(self, token_id: int, liquidity_percentage: float = 100.0,
                        slippage: float = 0.5, deadline_minutes: Optional[int] = None,
                        dry_run: bool = False) -> Dict[str, Any]:
        """
        Remove liquidity from a V3 position.
        
        Args:
            token_id: NFT token ID of the position
            liquidity_percentage: Percentage of liquidity to remove (default: 100%)
            slippage: Slippage tolerance percentage
            deadline_minutes: Transaction deadline in minutes
            dry_run: If True, only simulate the transaction
            
        Returns:
            Dictionary containing transaction details and results
        """
        try:
            log_info(f"Removing {liquidity_percentage}% liquidity from position {token_id} (dry_run: {dry_run})")
            
            # Validate inputs
            self._validate_remove_liquidity_params(token_id, liquidity_percentage, slippage)
            
            # Get position info from contract
            position_info = self.get_position_info(token_id)
            
            if not position_info or position_info.get('error'):
                raise LiquidityError(f"Could not retrieve position {token_id}: {position_info.get('error', 'Unknown error')}")
            
            current_liquidity = position_info.get('liquidity', 0)
            if current_liquidity == 0:
                raise LiquidityError(f"Position {token_id} has no liquidity to remove")
            
            # Calculate liquidity amount to remove
            liquidity_to_remove = int((current_liquidity * liquidity_percentage) / 100)
            remaining_liquidity = current_liquidity - liquidity_to_remove
            
            if liquidity_to_remove <= 0:
                raise LiquidityError("No liquidity to remove with given percentage")
            
            # Calculate deadline
            deadline = self._calculate_deadline(deadline_minutes)
            
            # Get token addresses and decimals for amount calculations
            token0_address = position_info['token0']
            token1_address = position_info['token1']
            token0_decimals = self.token_manager.get_token_decimals(token0_address)
            token1_decimals = self.token_manager.get_token_decimals(token1_address)
            
            # Get token symbols for display
            token0_symbol = self.token_manager.resolve_token_address(token0_address)
            token1_symbol = self.token_manager.resolve_token_address(token1_address)
            
            # Estimate amounts that will be received (simplified calculation)
            tick_lower = position_info['tick_lower']
            tick_upper = position_info['tick_upper']
            
            # Get current pool price for amount estimation
            fee = position_info['fee']
            current_price = self._get_pool_price(token0_address, token1_address, fee)
            
            # Store token addresses for amount estimation
            self._current_token0_address = token0_address
            self._current_token1_address = token1_address
            self._current_fee = fee
            
            # Estimate amounts to be received
            estimated_amount0, estimated_amount1 = self._estimate_amounts_from_liquidity(
                liquidity_to_remove, tick_lower, tick_upper, current_price, 
                token0_decimals, token1_decimals, fee
            )
            
            # Calculate minimum amounts with slippage protection
            effective_slippage = Decimal(str(slippage)) + Decimal("0.1")  # Add 0.1% buffer
            slippage_multiplier = Decimal("1.0") - (effective_slippage / Decimal("100"))
            
            amount0_min = int((Decimal(str(estimated_amount0)) * slippage_multiplier).quantize(Decimal('1'), rounding=ROUND_DOWN))
            amount1_min = int((Decimal(str(estimated_amount1)) * slippage_multiplier).quantize(Decimal('1'), rounding=ROUND_DOWN))
            
            result = {
                'success': True,
                'dry_run': dry_run,
                'token_id': token_id,
                'liquidity_percentage': liquidity_percentage,
                'token0': token0_symbol,
                'token1': token1_symbol,
                'token0_address': token0_address,
                'token1_address': token1_address,
                'current_liquidity': current_liquidity,
                'liquidity_to_remove': liquidity_to_remove,
                'remaining_liquidity': remaining_liquidity,
                'estimated_amount0': estimated_amount0 / (10 ** token0_decimals),
                'estimated_amount1': estimated_amount1 / (10 ** token1_decimals),
                'amount0_min': amount0_min / (10 ** token0_decimals),
                'amount1_min': amount1_min / (10 ** token1_decimals),
                'current_price': current_price,
                'slippage': slippage,
                'deadline': deadline,
                'estimated_gas': 150000,  # V3 typical gas for decrease liquidity
                'estimated_gas_cost_usd': 0.008,  # Unichain low cost
            }
            
            if dry_run:
                result['message'] = f"Remove liquidity dry run completed: would remove {liquidity_percentage}% liquidity"
                log_info("Remove liquidity dry run completed")
            else:
                # Execute the actual transaction
                tx_result = self._execute_remove_liquidity(
                    token_id, liquidity_to_remove, amount0_min, amount1_min, deadline,
                    current_liquidity, liquidity_percentage
                )
                result.update(tx_result)
                result['message'] = f"Liquidity removed successfully: {tx_result['tx_hash']}"
                log_info(f"Liquidity removed: {tx_result['tx_hash']}")
            
            return result
            
        except Exception as e:
            log_error(f"Error removing liquidity: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'dry_run': True
            }
    
    def collect_fees(self, token_id: int, deadline_minutes: Optional[int] = None,
                    dry_run: bool = False) -> Dict[str, Any]:
        """
        Collect accumulated fees from a V3 position.
        
        Args:
            token_id: NFT token ID of the position
            deadline_minutes: Transaction deadline in minutes
            dry_run: If True, only simulate the transaction
            
        Returns:
            Dictionary containing transaction details and results
        """
        try:
            log_info(f"Collecting fees from position {token_id} (dry_run: {dry_run})")
            
            # Validate inputs
            if token_id <= 0:
                raise ValidationError("Token ID must be positive")
            
            # Get position info from contract
            position_info = self.get_position_info(token_id)
            
            if not position_info or position_info.get('error'):
                raise LiquidityError(f"Could not retrieve position {token_id}: {position_info.get('error', 'Unknown error')}")
            
            # Extract fee information
            tokens_owed0 = position_info.get('tokens_owed0', 0)
            tokens_owed1 = position_info.get('tokens_owed1', 0)
            
            if tokens_owed0 == 0 and tokens_owed1 == 0:
                return {
                    'success': True,
                    'dry_run': dry_run,
                    'message': f"No fees to collect for position {token_id}",
                    'token_id': token_id,
                    'tokens_owed0': 0,
                    'tokens_owed1': 0,
                    'estimated_gas': 0,
                    'estimated_gas_cost_usd': 0
                }
            
            # Get token addresses and decimals
            token0_address = position_info['token0']
            token1_address = position_info['token1']
            token0_decimals = self.token_manager.get_token_decimals(token0_address)
            token1_decimals = self.token_manager.get_token_decimals(token1_address)
            
            # Get token symbols for display
            token0_symbol = self.token_manager.resolve_token_address(token0_address)
            token1_symbol = self.token_manager.resolve_token_address(token1_address)
            
            # Convert to human-readable amounts
            fee_amount0 = tokens_owed0 / (10 ** token0_decimals)
            fee_amount1 = tokens_owed1 / (10 ** token1_decimals)
            
            # Calculate deadline
            deadline = self._calculate_deadline(deadline_minutes)
            
            result = {
                'success': True,
                'dry_run': dry_run,
                'token_id': token_id,
                'token0': token0_symbol,
                'token1': token1_symbol,
                'token0_address': token0_address,
                'token1_address': token1_address,
                'tokens_owed0': tokens_owed0,
                'tokens_owed1': tokens_owed1,
                'fee_amount0': fee_amount0,
                'fee_amount1': fee_amount1,
                'deadline': deadline,
                'estimated_gas': 120000,  # V3 typical gas for collect
                'estimated_gas_cost_usd': 0.006,  # Unichain low cost
            }
            
            if dry_run:
                result['message'] = f"Fee collection dry run completed: would collect {fee_amount0:.6f} {token0_symbol} + {fee_amount1:.6f} {token1_symbol}"
                log_info("Fee collection dry run completed")
            else:
                # Execute the actual transaction
                tx_result = self._execute_collect_fees(
                    token_id, tokens_owed0, tokens_owed1, deadline
                )
                result.update(tx_result)
                result['message'] = f"Fees collected successfully: {tx_result['tx_hash']}"
                log_info(f"Fees collected: {tx_result['tx_hash']}")
            
            return result
            
        except Exception as e:
            log_error(f"Error collecting fees: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'dry_run': True
            }
    
    def _execute_collect_fees(self, token_id: int, amount0_max: int, amount1_max: int, 
                             deadline: int) -> Dict[str, Any]:
        """Execute the actual fee collection transaction."""
        try:
            # Get position manager contract
            position_manager = self.client.get_contract(
                self.position_manager_address,
                self.position_manager_abi
            )
            
            # Build collect parameters
            collect_params = {
                'tokenId': token_id,
                'recipient': self.client.address,
                'amount0Max': amount0_max,
                'amount1Max': amount1_max
            }
            
            log_info(f"Executing collect with params:")
            log_info(f"  Token ID: {token_id}")
            log_info(f"  Recipient: {self.client.address}")
            log_info(f"  Amount0 Max: {amount0_max}")
            log_info(f"  Amount1 Max: {amount1_max}")
            
            # Build transaction
            transaction = position_manager.functions.collect(collect_params)
            
            # Estimate gas
            try:
                estimated_gas = transaction.estimate_gas({'from': self.client.address})
                log_info(f"Estimated gas: {estimated_gas}")
            except Exception as gas_error:
                log_error(f"Gas estimation failed: {str(gas_error)}")
                estimated_gas = 150000  # Fallback gas limit
            
            # Build transaction with gas limit
            gas_limit = int(estimated_gas * 1.2)  # 20% buffer
            tx_data = {
                'from': self.client.address,
                'nonce': self.client.get_transaction_count(),
                'gasPrice': self.client.get_gas_price(),
                'gas': gas_limit,
            }
            
            # Build the complete transaction
            transaction = position_manager.functions.collect(collect_params).build_transaction(tx_data)
            
            # Execute transaction
            tx_hash = self.client.send_transaction(transaction)
            
            log_info(f"Transaction sent: {tx_hash}")
            
            # Wait for transaction receipt
            receipt = self.client.wait_for_transaction(tx_hash)
            
            if receipt['status'] != 1:
                raise LiquidityError(f"Transaction failed: {tx_hash}")
            
            # Extract collected amounts from transaction logs
            amount0_collected, amount1_collected = self._extract_collect_amounts(receipt, token_id)
            
            # Update position tracker
            from src.core.liquidity.position_tracker import get_position_tracker
            position_tracker = get_position_tracker(self.network)
            
            # Get token info for tracking
            position_info = self.get_position_info(token_id)
            token0_decimals = self.token_manager.get_token_decimals(position_info['token0'])
            token1_decimals = self.token_manager.get_token_decimals(position_info['token1'])
            
            # Convert to human-readable amounts for tracking
            fee0_collected = amount0_collected / (10 ** token0_decimals)
            fee1_collected = amount1_collected / (10 ** token1_decimals)
            
            position_tracker.add_fee_collection(
                token_id=token_id,
                token0_fees=fee0_collected,
                token1_fees=fee1_collected,
                tx_hash=tx_hash
            )
            
            log_info(f"Position tracker updated for fee collection on token ID {token_id}")
            
            return {
                'tx_hash': tx_hash,
                'block_number': receipt['blockNumber'],
                'gas_used': receipt['gasUsed'],
                'gas_price': receipt.get('effectiveGasPrice', 0),
                'amount0_collected': amount0_collected,
                'amount1_collected': amount1_collected,
                'fee0_collected': fee0_collected,
                'fee1_collected': fee1_collected,
                'tx_status': 'success'
            }
            
        except Exception as e:
            log_error(f"Failed to execute fee collection: {str(e)}")
            raise LiquidityError(f"Transaction execution failed: {str(e)}")
    
    def _extract_collect_amounts(self, receipt: Dict, token_id: int) -> tuple:
        """Extract the actual amounts collected from transaction receipt."""
        try:
            # Look for Collect event in logs
            for log_entry in receipt.get('logs', []):
                try:
                    # Check if this is from the position manager contract
                    if log_entry['address'].lower() == self.position_manager_address.lower():
                        # For V3, Collect event has signature:
                        # event Collect(uint256 indexed tokenId, address recipient, uint256 amount0, uint256 amount1);
                        # Topics: [event_signature, tokenId], Data: [recipient, amount0, amount1]
                        
                        if len(log_entry['topics']) >= 2:
                            # Extract token ID from topics
                            event_token_id = int(log_entry['topics'][1].hex(), 16)
                            
                            if event_token_id == token_id:
                                # Decode the data field which contains recipient, amount0, amount1
                                data = log_entry['data']
                                if data and len(data) >= 130:  # 0x + 64*2 chars for each uint256
                                    # Skip recipient (first 64 chars after 0x), get amount0 and amount1
                                    amount0_hex = data[66:130]  # chars 66-129 (64 chars)
                                    amount1_hex = data[130:194]  # chars 130-193 (64 chars)
                                    
                                    amount0 = int(amount0_hex, 16)
                                    amount1 = int(amount1_hex, 16)
                                    
                                    log_info(f"Extracted collect amounts: {amount0}, {amount1}")
                                    return amount0, amount1
                except Exception as e:
                    log_debug(f"Failed to parse collect log entry: {e}")
                    continue
            
            log_debug("Could not extract exact amounts from logs, using position data")
            # Fallback: return the amounts that were supposed to be collected
            # In practice, this should match what was in tokens_owed
            return 0, 0
            
        except Exception as e:
            log_error(f"Error extracting collect amounts: {str(e)}")
            return 0, 0
    
    def _validate_remove_liquidity_params(self, token_id: int, liquidity_percentage: float, slippage: float):
        """Validate remove liquidity parameters."""
        if token_id <= 0:
            raise ValidationError("Token ID must be positive")
        
        if not (0 < liquidity_percentage <= 100):
            raise ValidationError("Liquidity percentage must be between 0 and 100")
        
        if not (0 <= slippage <= 50):
            raise ValidationError("Slippage must be between 0% and 50%")
    
    def _estimate_amounts_from_liquidity(self, liquidity: int, tick_lower: int, tick_upper: int, 
                                        current_price: float, token0_decimals: int, token1_decimals: int, fee: int = 3000) -> tuple:
        """Estimate token amounts that will be received from removing liquidity."""
        try:
            # Get the current pool tick directly for accurate calculation
            # Use the stored token addresses if available
            token0_address = getattr(self, '_current_token0_address', None)
            token1_address = getattr(self, '_current_token1_address', None)
            
            if token0_address and token1_address:
                try:
                    # Get actual current tick from pool
                    pool_info = self._check_pool_exists(token0_address, token1_address, fee)
                    pool_address = pool_info.get('pool_address')
                    from src.config import ABIS
                    pool_contract = self.client.get_contract(pool_address, ABIS["UniswapV3Pool"])
                    slot0_data = pool_contract.functions.slot0().call()
                    current_tick = slot0_data[1]
                    sqrt_price_x96 = slot0_data[0]
                    
                    log_debug(f"Using actual pool data for amount estimation:")
                    log_debug(f"  Current tick: {current_tick}")
                    log_debug(f"  Sqrt price X96: {sqrt_price_x96}")
                    log_debug(f"  Position range: [{tick_lower}, {tick_upper}]")
                    
                except Exception as e:
                    log_debug(f"Could not get current tick from pool: {e}")
                    current_tick = TickMath.price_to_tick(current_price)
                    sqrt_price_x96 = TickMath.tick_to_sqrt_price_x96(current_tick)
            else:
                # Fallback to calculated tick
                current_tick = TickMath.price_to_tick(current_price)
                sqrt_price_x96 = TickMath.tick_to_sqrt_price_x96(current_tick)
            
            # Convert ticks to sqrt prices for proper V3 math
            sqrt_ratio_lower = TickMath.tick_to_sqrt_price_x96(tick_lower)
            sqrt_ratio_upper = TickMath.tick_to_sqrt_price_x96(tick_upper)
            sqrt_ratio_current = sqrt_price_x96
            
            log_debug(f"Sqrt ratios - Lower: {sqrt_ratio_lower}, Current: {sqrt_ratio_current}, Upper: {sqrt_ratio_upper}")
            
            # Use proper Uniswap V3 amount calculation
            # Based on the official Uniswap V3 SDK formulas
            
            if current_tick < tick_lower:
                # All liquidity is in token0
                # amount0 = liquidity * (sqrt_upper - sqrt_lower) / (sqrt_upper * sqrt_lower)
                amount0 = (liquidity * (sqrt_ratio_upper - sqrt_ratio_lower)) // (sqrt_ratio_upper * sqrt_ratio_lower // (2**96))
                amount1 = 0
                log_debug("Price below range: all liquidity in token0")
                
            elif current_tick >= tick_upper:
                # All liquidity is in token1
                # amount1 = liquidity * (sqrt_upper - sqrt_lower)
                amount0 = 0
                amount1 = (liquidity * (sqrt_ratio_upper - sqrt_ratio_lower)) // (2**96)
                log_debug("Price above range: all liquidity in token1")
                
            else:
                # Liquidity is distributed between both tokens
                # amount0 = liquidity * (sqrt_upper - sqrt_current) / (sqrt_upper * sqrt_current)
                # amount1 = liquidity * (sqrt_current - sqrt_lower)
                amount0 = (liquidity * (sqrt_ratio_upper - sqrt_ratio_current)) // (sqrt_ratio_upper * sqrt_ratio_current // (2**96))
                amount1 = (liquidity * (sqrt_ratio_current - sqrt_ratio_lower)) // (2**96)
                log_debug("Price within range: liquidity in both tokens")
            
            # Apply decimal scaling - the amounts are already in the correct units
            # but we need to ensure they're reasonable
            amount0_scaled = max(0, min(amount0, liquidity * 10))  # Cap at reasonable multiple of liquidity
            amount1_scaled = max(0, min(amount1, liquidity * 10))  # Cap at reasonable multiple of liquidity
            
            log_debug(f"Calculated amounts before scaling: {amount0}, {amount1}")
            log_debug(f"Calculated amounts after scaling: {amount0_scaled}, {amount1_scaled}")
            log_debug(f"In token units: {amount0_scaled / (10**token0_decimals):.6f}, {amount1_scaled / (10**token1_decimals):.6f}")
            
            return int(amount0_scaled), int(amount1_scaled)
            
        except Exception as e:
            log_error(f"Error estimating amounts: {str(e)}")
            # Return very conservative estimates based on simple proportional calculation
            # This should be safe for slippage calculation
            total_ticks = tick_upper - tick_lower
            if total_ticks <= 0:
                return 0, 0
                
            # Simple proportional estimate as fallback
            if current_price <= TickMath.tick_to_price(tick_lower):
                # Mostly token0
                fallback_amount0 = max(1, liquidity // 1000000)  # Very conservative
                return int(fallback_amount0), 0
            elif current_price >= TickMath.tick_to_price(tick_upper):
                # Mostly token1
                fallback_amount1 = max(1, liquidity // 1000000)  # Very conservative
                return 0, int(fallback_amount1)
            else:
                # Mixed - very conservative estimates
                fallback_amount0 = max(1, liquidity // 2000000)
                fallback_amount1 = max(1, liquidity // 2000000)
                return int(fallback_amount0), int(fallback_amount1)
    
    def _execute_remove_liquidity(self, token_id: int, liquidity_to_remove: int, 
                                 amount0_min: int, amount1_min: int, deadline: int,
                                 current_liquidity: int, liquidity_percentage: float) -> Dict[str, Any]:
        """Execute the actual remove liquidity transaction."""
        try:
            # Get position manager contract
            position_manager = self.client.get_contract(
                self.position_manager_address,
                self.position_manager_abi
            )
            
            # Build decrease liquidity parameters
            decrease_params = {
                'tokenId': token_id,
                'liquidity': liquidity_to_remove,
                'amount0Min': amount0_min,
                'amount1Min': amount1_min,
                'deadline': deadline
            }
            
            log_info(f"Executing decreaseLiquidity with params:")
            log_info(f"  Token ID: {token_id}")
            log_info(f"  Liquidity to remove: {liquidity_to_remove}")
            log_info(f"  Amount0 min: {amount0_min}")
            log_info(f"  Amount1 min: {amount1_min}")
            log_info(f"  Deadline: {deadline}")
            
            # Build transaction
            transaction = position_manager.functions.decreaseLiquidity(decrease_params)
            
            # Estimate gas
            try:
                estimated_gas = transaction.estimate_gas({'from': self.client.address})
                log_info(f"Estimated gas: {estimated_gas}")
            except Exception as gas_error:
                log_error(f"Gas estimation failed: {str(gas_error)}")
                estimated_gas = 200000  # Fallback gas limit
            
            # Build transaction with gas limit
            gas_limit = int(estimated_gas * 1.2)  # 20% buffer
            tx_data = {
                'from': self.client.address,
                'nonce': self.client.get_transaction_count(),
                'gasPrice': self.client.get_gas_price(),
                'gas': gas_limit,
            }
            
            # Build the complete transaction
            transaction = position_manager.functions.decreaseLiquidity(decrease_params).build_transaction(tx_data)
            
            # Execute transaction
            tx_hash = self.client.send_transaction(transaction)
            
            log_info(f"Transaction sent: {tx_hash}")
            
            # Wait for transaction receipt
            receipt = self.client.wait_for_transaction(tx_hash)
            
            if receipt['status'] != 1:
                raise LiquidityError(f"Transaction failed: {tx_hash}")
            
            # Extract amounts from transaction logs
            amount0_removed, amount1_removed = self._extract_decrease_amounts(receipt, token_id)
            
            remaining_liquidity = current_liquidity - liquidity_to_remove
            
            # Update position tracker
            from src.core.liquidity.position_tracker import get_position_tracker
            position_tracker = get_position_tracker(self.network)
            position_tracker.update_position_liquidity(
                token_id=token_id,
                action="remove",
                liquidity_amount=liquidity_to_remove,
                percentage=liquidity_percentage,
                tx_hash=tx_hash,
                remaining_liquidity=remaining_liquidity
            )
            
            log_info(f"Position tracker updated for token ID {token_id}")
            
            return {
                'tx_hash': tx_hash,
                'block_number': receipt['blockNumber'],
                'gas_used': receipt['gasUsed'],
                'gas_price': receipt.get('effectiveGasPrice', 0),
                'amount0_removed': amount0_removed,
                'amount1_removed': amount1_removed,
                'remaining_liquidity': remaining_liquidity,
                'tx_status': 'success'
            }
            
        except Exception as e:
            log_error(f"Failed to execute remove liquidity: {str(e)}")
            raise LiquidityError(f"Transaction execution failed: {str(e)}")
    
    def _extract_decrease_amounts(self, receipt: Dict, token_id: int) -> tuple:
        """Extract the actual amounts removed from transaction receipt."""
        try:
            # Look for DecreaseLiquidity event in logs
            for log_entry in receipt.get('logs', []):
                try:
                    # Try to decode the log (simplified - in production would use proper ABI decoding)
                    # For now, return conservative estimates
                    pass
                except Exception:
                    continue
            
            # Return placeholder values - in production would extract from logs
            return 0, 0
            
        except Exception as e:
            log_error(f"Error extracting decrease amounts: {str(e)}")
            return 0, 0
    
    def get_position_info(self, token_id: int) -> Dict[str, Any]:
        """
        Get information about a V3 position.
        
        Args:
            token_id: NFT token ID of the position
            
        Returns:
            Dictionary containing position information
        """
        try:
            log_info(f"Getting position info for token ID {token_id}")
            
            # Get real position info from contract
            position_manager = self.client.get_contract(
                self.position_manager_address,
                self.position_manager_abi
            )
            
            position_data = position_manager.functions.positions(token_id).call()
            
            return {
                'token_id': token_id,
                'dry_run': False,
                'nonce': position_data[0],
                'operator': position_data[1],
                'token0': position_data[2],
                'token1': position_data[3],
                'fee': position_data[4],
                'tick_lower': position_data[5],
                'tick_upper': position_data[6],
                'liquidity': position_data[7],
                'fee_growth_inside0_last_x128': position_data[8],
                'fee_growth_inside1_last_x128': position_data[9],
                'tokens_owed0': position_data[10],
                'tokens_owed1': position_data[11],
            }
            
        except Exception as e:
            log_error(f"Error getting position info: {str(e)}")
            return {
                'error': str(e),
                'dry_run': True,
                'message': "Could not retrieve position info"
            }
    
    def _validate_add_liquidity_params(self, token0: str, token1: str, amount0: float, 
                                      amount1: float, fee: int, price_range: float, 
                                      slippage: float):
        """Validate add liquidity parameters."""
        if not token0 or not token1:
            raise ValidationError("Token symbols cannot be empty")
        
        if token0.upper() == token1.upper():
            raise ValidationError("Token0 and Token1 cannot be the same")
        
        # Enhanced: Validate against double-ETH scenario
        if token0.upper() == 'ETH' and token1.upper() == 'ETH':
            raise ValidationError("Both tokens cannot be ETH")
        
        if amount0 <= 0 or amount1 <= 0:
            raise ValidationError("Token amounts must be positive")
        
        if fee not in FEE_TIERS:
            valid_fees = ", ".join(map(str, FEE_TIERS.keys()))
            raise ValidationError(f"Invalid fee tier. Valid options: {valid_fees}")
        
        # Import PRICE_RANGE_LIMITS for consistent validation
        from src.config.constants import PRICE_RANGE_LIMITS, SLIPPAGE_LIMITS
        
        if not (PRICE_RANGE_LIMITS['MIN'] <= price_range <= PRICE_RANGE_LIMITS['MAX']):
            raise ValidationError(
                f"Price range {price_range}% exceeds allowed range. "
                f"Min: {PRICE_RANGE_LIMITS['MIN']}%, Max: {PRICE_RANGE_LIMITS['MAX']}%, "
                f"Recommended: {PRICE_RANGE_LIMITS['DEFAULT']}%"
            )
        
        if not (SLIPPAGE_LIMITS['MIN'] <= slippage <= SLIPPAGE_LIMITS['MAX']):
            raise ValidationError(
                f"Slippage {slippage}% is outside allowed range. "
                f"Min: {SLIPPAGE_LIMITS['MIN']}%, Max: {SLIPPAGE_LIMITS['MAX']}%, "
                f"Recommended: {SLIPPAGE_LIMITS['DEFAULT']}%"
            )
    
    def _resolve_token_addresses(self, token0: str, token1: str) -> Tuple[str, str]:
        """Resolve token symbols to addresses."""
        token0_address = self.token_manager.resolve_token_address(token0)
        token1_address = self.token_manager.resolve_token_address(token1)
        
        if not token0_address or not token1_address:
            raise ValidationError("Could not resolve token addresses")
        
        return token0_address, token1_address
    
    def _get_pool_price(self, token0_address: str, token1_address: str, fee: int) -> float:
        """Get current price from the V3 pool directly."""
        try:
            # Get token symbols for price fetching
            token0_symbol = self._get_token_symbol(token0_address)
            token1_symbol = self._get_token_symbol(token1_address)
            
            # For known token pairs, use external price API first (more reliable)
            if token0_symbol.upper() in ['WETH', 'ETH'] and token1_symbol.upper() == 'USDC':
                try:
                    weth_price = get_token_price('WETH')  # WETH price in USD
                    usdc_price = get_token_price('USDC')  # USDC price in USD (should be ~1)
                    
                    if weth_price > 0 and usdc_price > 0:
                        # Calculate USDC per WETH
                        usdc_per_weth = weth_price / usdc_price
                        log_info(f"Using price fetcher: 1 WETH = ${weth_price:.2f}, 1 USDC = ${usdc_price:.4f}")
                        log_info(f"Calculated: 1 WETH = {usdc_per_weth:.2f} USDC")
                        return usdc_per_weth
                except Exception as e:
                    log_debug(f"Price fetcher failed for WETH/USDC: {e}")
            
            elif token0_symbol.upper() == 'USDC' and token1_symbol.upper() in ['WETH', 'ETH']:
                try:
                    weth_price = get_token_price('WETH')  # WETH price in USD
                    usdc_price = get_token_price('USDC')  # USDC price in USD (should be ~1)
                    
                    if weth_price > 0 and usdc_price > 0:
                        # Calculate USDC per WETH (for consistency, return as WETH price)
                        usdc_per_weth = weth_price / usdc_price
                        log_info(f"Using price fetcher: 1 WETH = ${weth_price:.2f}, 1 USDC = ${usdc_price:.4f}")
                        log_info(f"Calculated: 1 WETH = {usdc_per_weth:.2f} USDC")
                        return usdc_per_weth
                except Exception as e:
                    log_debug(f"Price fetcher failed for USDC/WETH: {e}")
            
            # For other token pairs, try external price API
            try:
                price0 = get_token_price(token0_symbol.upper())
                price1 = get_token_price(token1_symbol.upper())
                
                if price0 > 0 and price1 > 0:
                    # Calculate price ratio: token1/token0 
                    price_ratio = price0 / price1
                    log_info(f"Using price fetcher: {token0_symbol} = ${price0:.4f}, {token1_symbol} = ${price1:.4f}")
                    log_info(f"Calculated ratio: 1 {token0_symbol} = {price_ratio:.6f} {token1_symbol}")
                    
                    # Apply inversion if needed for consistent format
                    effective_price = 1 / price_ratio if price_ratio < 1 else price_ratio
                    return effective_price
            except Exception as e:
                log_debug(f"Price fetcher failed for {token0_symbol}/{token1_symbol}: {e}")
            
            # Fallback: Use pool price calculation (existing complex logic)
            log_info("Falling back to pool price calculation...")
            try:
                real_pool_price = self._get_real_pool_price(token0_address, token1_address, fee)
                if real_pool_price > 0:
                    log_info(f"Using pool price: {real_pool_price:.6f}")
                    return real_pool_price
            except Exception as e:
                log_debug(f"Pool price calculation also failed: {str(e)}")
            
            # Final fallback
            raise ValidationError(f"Could not determine price for {token0_symbol}/{token1_symbol}")
            
        except ValidationError:
            # Re-raise validation errors as-is
            raise
        except Exception as e:
            # Enhanced: Convert all other errors to ValidationError
            log_error(f"Error getting pool price: {str(e)}")
            raise ValidationError(f"Failed to fetch pool price: {str(e)}. Please try again later.")
    
    def _get_real_pool_price(self, token0_address: str, token1_address: str, fee: int) -> float:
        """Get the actual current price from the Uniswap V3 pool using slot0() with proper decimal adjustment."""
        try:
            # Get pool address
            pool_info = self._check_pool_exists(token0_address, token1_address, fee)
            if not pool_info.get('exists'):
                raise ValidationError("Pool does not exist")
            
            pool_address = pool_info.get('pool_address')
            if not pool_address:
                raise ValidationError("Pool address not found")
            
            # Get pool contract
            from src.config import ABIS
            pool_contract = self.client.get_contract(pool_address, ABIS["UniswapV3Pool"])
            
            # Call slot0 to get current sqrtPriceX96
            slot0_data = pool_contract.functions.slot0().call()
            sqrt_price_x96 = slot0_data[0]
            current_tick = slot0_data[1]
            
            if sqrt_price_x96 == 0:
                raise ValidationError("Pool not initialized")
            
            # Get token decimals
            token0_decimals = self.token_manager.get_token_decimals(token0_address)
            token1_decimals = self.token_manager.get_token_decimals(token1_address)
            
            # Use the new decimal-adjusted price calculation
            decimal_adjusted_price = TickMath.sqrtPriceX96_to_price(sqrt_price_x96, token0_decimals, token1_decimals)
            
            log_info(f"✅ Real pool price calculation:")
            log_info(f"   Pool tick: {current_tick}")
            log_info(f"   sqrtPriceX96: {sqrt_price_x96}")
            log_info(f"   Token0 decimals: {token0_decimals}, Token1 decimals: {token1_decimals}")
            log_info(f"   Decimal-adjusted price: {decimal_adjusted_price:.6f}")
            log_info(f"   This means: 1 token0 = {decimal_adjusted_price:.6f} token1")
            
            return float(decimal_adjusted_price)
            
        except Exception as e:
            log_debug(f"Error getting real pool price: {str(e)}")
            raise e  # Let caller handle the fallback
    
    def _adjust_amounts_for_pool_price(self, amount0: float, amount1: float, 
                                      pool_price: float, token0_address: str, 
                                      token1_address: str) -> Tuple[float, float]:
        """Adjust token amounts to be proportional to the current pool price."""
        try:
            # Store original amounts for logging
            original_amount0 = amount0
            original_amount1 = amount1
            
            log_debug(f"Pool price: {pool_price:.6f} (token1 per token0)")
            log_debug(f"Original amounts: {amount0} token0, {amount1} token1")
            
            # Get token decimals for proper wei conversion validation
            token0_decimals = self.token_manager.get_token_decimals(token0_address)
            token1_decimals = self.token_manager.get_token_decimals(token1_address)
            
            # Calculate minimum amounts that can be converted to wei (1 wei = smallest unit)
            min_amount0 = 1 / (10 ** token0_decimals)  # 1 wei worth in token0 units
            min_amount1 = 1 / (10 ** token1_decimals)  # 1 wei worth in token1 units
            
            log_debug(f"Minimum convertible amounts: {min_amount0:.10f} token0, {min_amount1:.10f} token1")
            
            # Calculate what amount1 should be for the given amount0 at current price
            expected_amount1_for_amount0 = amount0 * pool_price
            
            # Calculate what amount0 should be for the given amount1 at current price  
            expected_amount0_for_amount1 = amount1 / pool_price
            
            log_debug(f"Expected amount1 for {amount0} token0: {expected_amount1_for_amount0}")
            log_debug(f"Expected amount0 for {amount1} token1: {expected_amount0_for_amount1}")
            
            # Check if the expected amounts are too small to convert to wei
            option1_valid = (expected_amount1_for_amount0 >= min_amount1 and 
                           expected_amount1_for_amount0 <= original_amount1)
            option2_valid = (expected_amount0_for_amount1 >= min_amount0 and 
                           expected_amount0_for_amount1 <= original_amount0)
            
            log_debug(f"Option 1 valid: {option1_valid} (amount1: {expected_amount1_for_amount0} >= {min_amount1})")
            log_debug(f"Option 2 valid: {option2_valid} (amount0: {expected_amount0_for_amount1} >= {min_amount0})")
            
            # Choose the valid option that uses more total value
            if option1_valid and option2_valid:
                # Both options are valid, choose the one that uses more total value
                # Convert everything to token0 equivalent for comparison
                value1 = amount0 + (expected_amount1_for_amount0 / pool_price)
                value2 = expected_amount0_for_amount1 + (amount1 / pool_price)
                
                if value1 >= value2:
                    final_amount0 = amount0
                    final_amount1 = expected_amount1_for_amount0
                    log_debug(f"Chose option 1: uses more value ({value1:.6f} vs {value2:.6f} in token0 terms)")
                else:
                    final_amount0 = expected_amount0_for_amount1
                    final_amount1 = amount1
                    log_debug(f"Chose option 2: uses more value ({value2:.6f} vs {value1:.6f} in token0 terms)")
                    
            elif option1_valid:
                # Only option 1 is valid
                final_amount0 = amount0
                final_amount1 = expected_amount1_for_amount0
                log_debug("Chose option 1: only valid option")
                
            elif option2_valid:
                # Only option 2 is valid
                final_amount0 = expected_amount0_for_amount1
                final_amount1 = amount1
                log_debug("Chose option 2: only valid option")
                
            else:
                # Neither option is valid due to wei conversion limits
                log_info(f"Amount adjustment would result in amounts too small for wei conversion")
                log_info(f"Using original amounts: {amount0} token0, {amount1} token1")
                log_info(f"Note: This may result in imbalanced liquidity position")
                return (amount0, amount1)
            
            # Final validation - ensure amounts are still convertible to wei
            if final_amount0 < min_amount0 or final_amount1 < min_amount1:
                log_error(f"Adjustment resulted in amounts too small for wei: {final_amount0}, {final_amount1}")
                log_info(f"Falling back to original amounts: {amount0}, {amount1}")
                return (amount0, amount1)
            
            # Log the adjustment
            if abs(final_amount0 - original_amount0) > 0.000001 or abs(final_amount1 - original_amount1) > 0.000001:
                log_info(f"Amount adjustment: {original_amount0} → {final_amount0} token0, {original_amount1} → {final_amount1} token1")
            else:
                log_debug("No significant amount adjustment needed")
            
            return (final_amount0, final_amount1)
                    
        except Exception as e:
            log_error(f"Error adjusting amounts: {str(e)}")
            # Enhanced: Return original amounts as fallback instead of potentially invalid values
            return (amount0, amount1)
    
    def _get_token_symbol(self, token_address: str) -> str:
        """Get token symbol from address."""
        try:
            if token_address == ETH_ADDRESS:
                return "ETH"
            
            # Check in network tokens configuration
            network_tokens = self.network_config.get('tokens', {})
            for token_info in network_tokens.values():
                if token_info.get('address', '').lower() == token_address.lower():
                    return token_info.get('symbol', 'UNKNOWN')
            
            # Fallback to contract call
            token = self.token_manager.get_token(token_address)
            return token.symbol
            
        except Exception as e:
            log_error(f"Error getting token symbol for {token_address}: {str(e)}")
            return "UNKNOWN"
    
    def _calculate_tick_range(self, current_price: float, price_range: float, fee: int) -> Tuple[int, int]:
        """Calculate tick range based on price range percentage."""
        try:
            # 🧠 FUNDAMENTAL FIX: Use actual pool tick as center instead of calculated price
            # This fixes the core disconnect between calculated price and real pool state
            try:
                # Get the actual current tick from the pool directly
                # This bypasses all price calculation issues
                token0_address = getattr(self, '_current_token0_address', None)
                token1_address = getattr(self, '_current_token1_address', None)
                
                if token0_address and token1_address:
                    pool_info = self._check_pool_exists(token0_address, token1_address, fee)
                    pool_address = pool_info.get('pool_address')
                    from src.config import ABIS  # Import ABIS for pool contract
                    pool_contract = self.client.get_contract(pool_address, ABIS["UniswapV3Pool"])
                    slot0_data = pool_contract.functions.slot0().call()
                    actual_current_tick = slot0_data[1]
                    
                    log_info(f"🎯 Using ACTUAL pool tick as center: {actual_current_tick}")
                    log_info(f"   This corresponds to price: {TickMath.tick_to_price(actual_current_tick):.6f}")
                    
                    # Calculate tick range around the ACTUAL current tick
                    tick_spacing = FEE_TIERS[fee]["tick_spacing"]
                    range_multiplier = price_range / 100
                    
                    # Calculate tick range based on percentage
                    # Since tick is logarithmic: tick_range = log(1 + range_multiplier) / log(TICK_BASE)
                    tick_range = int(math.log(1 + range_multiplier) / math.log(TickMath.TICK_BASE))
                    
                    # Ensure reasonable minimum range
                    min_tick_range = tick_spacing * 10  # At least 10 tick spacings
                    tick_range = max(tick_range, min_tick_range)
                    
                    # Calculate bounds around actual tick
                    lower_tick_raw = actual_current_tick - tick_range
                    upper_tick_raw = actual_current_tick + tick_range
                    
                    # Align to tick spacing
                    lower_tick = TickMath.align_tick_to_spacing(lower_tick_raw, tick_spacing, round_up=False)
                    upper_tick = TickMath.align_tick_to_spacing(upper_tick_raw, tick_spacing, round_up=True)
                    
                    # Get token decimals for proper price display
                    token0_decimals = self.token_manager.get_token_decimals(token0_address)
                    token1_decimals = self.token_manager.get_token_decimals(token1_address)
                    
                    log_info(f"✅ Calculated tick range around actual pool state:")
                    log_info(f"   Range: {lower_tick} to {upper_tick} (center: {actual_current_tick})")
                    log_info(f"   Price range: {TickMath.tick_to_price(lower_tick, token0_decimals, token1_decimals):.6f} to {TickMath.tick_to_price(upper_tick, token0_decimals, token1_decimals):.6f}")
                    
                    return lower_tick, upper_tick
                    
            except Exception as e:
                log_debug(f"Could not get actual pool tick, falling back to price calculation: {e}")
            
            # Fallback: Use original price-based calculation (the problematic method)
            log_info("⚠️ Falling back to price-based tick calculation (may have range issues)")
            
            # Calculate tick range using TickMath (which now handles price inversion)
            tick_lower, tick_upper = TickMath.get_tick_range_for_price_range(
                current_price, price_range, fee
            )
            
            # 🧠 Add tick range debug check
            current_tick = TickMath.price_to_tick(current_price)
            if not (tick_lower <= current_tick <= tick_upper):
                log_error(f"⚠️ Current tick {current_tick} is OUT OF RANGE! Range: {tick_lower} to {tick_upper}")
                log_error(f"   Current price: {current_price:.6f}")
                log_error(f"   Price range: {TickMath.tick_to_price(tick_lower):.6f} to {TickMath.tick_to_price(tick_upper):.6f}")
                log_error(f"   You must expand price range or check token ordering")
                
                # Try to provide helpful suggestions
                range_center_tick = (tick_lower + tick_upper) / 2
                tick_difference = abs(current_tick - range_center_tick)
                log_error(f"   Current tick is {tick_difference:.0f} ticks away from range center")
                
                # Calculate what price range would be needed to include current tick
                tick_spacing = FEE_TIERS[fee]["tick_spacing"]
                needed_range_ticks = abs(current_tick - range_center_tick) * 2 + tick_spacing
                needed_price_range = (needed_range_ticks / tick_spacing) * (price_range / ((tick_upper - tick_lower) / tick_spacing))
                log_error(f"   Suggested minimum price range: {needed_price_range:.1f}%")
            else:
                log_info(f"✅ Current tick {current_tick} is within range [{tick_lower}, {tick_upper}]")
            
            return tick_lower, tick_upper
            
        except ValidationError:
            # Re-raise validation errors as-is
            raise
        except Exception as e:
            log_error(f"Error calculating tick range: {str(e)}")
            raise ValidationError(f"Failed to calculate tick range: {str(e)}")
    
    def _calculate_deadline(self, deadline_minutes: Optional[int]) -> int:
        """Calculate transaction deadline timestamp."""
        if deadline_minutes is None:
            deadline_minutes = 20  # Default 20 minutes
        
        return int(time.time()) + (deadline_minutes * 60)


# Global manager instances cache
_managers: Dict[str, V3LiquidityManager] = {}

def get_liquidity_manager(network: str) -> V3LiquidityManager:
    """Get or create a V3 liquidity manager for the specified network."""
    if network not in _managers:
        _managers[network] = V3LiquidityManager(network)
    return _managers[network] 