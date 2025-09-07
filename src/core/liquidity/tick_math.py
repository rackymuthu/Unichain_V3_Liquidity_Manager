"""
Tick and price calculation utilities for Uniswap V4.

This module provides mathematical functions for converting between
prices and ticks in Uniswap V4 pools.
"""

import math
from typing import Tuple
from decimal import Decimal, getcontext

from src.config.constants import UNISWAP_V4_CONSTANTS, FEE_TIERS
from src.config.display_constants import TICK_LIMITS
from src.utils.exceptions import ValidationError

# Set decimal precision for calculations
getcontext().prec = 50

class TickMath:
    """Utility class for tick and price calculations in Uniswap V4."""
    
    # Constants from Uniswap V4
    TICK_BASE = UNISWAP_V4_CONSTANTS["TICK_BASE"]
    MIN_TICK = TICK_LIMITS["MIN_TICK"]
    MAX_TICK = TICK_LIMITS["MAX_TICK"]
    
    @classmethod
    def price_to_tick(cls, price: float, decimals0: int = 18, decimals1: int = 6) -> int:
        """
        Convert a price to the corresponding tick with proper decimal adjustment.
        
        Args:
            price: The price ratio (token1/token0) already adjusted for decimals
            decimals0: Decimals for token0 (default: 18 for WETH) 
            decimals1: Decimals for token1 (default: 6 for USDC)
            
        Returns:
            The corresponding tick
            
        Raises:
            ValidationError: If price is invalid
        """
        if price <= 0:
            raise ValidationError(f"Price must be positive, got {price}")
        
        try:
            # If the price is already decimal-adjusted, we need to convert it back to raw price for tick calculation
            # Raw price = decimal_adjusted_price * (10 ** decimals1) / (10 ** decimals0)
            raw_price = price * (10 ** decimals1) / (10 ** decimals0)
            
            # Calculate tick using logarithm of raw price
            tick = math.log(raw_price) / math.log(cls.TICK_BASE)
            tick_int = int(round(tick))
            
            # Ensure tick is within bounds
            if tick_int < cls.MIN_TICK:
                tick_int = cls.MIN_TICK
            elif tick_int > cls.MAX_TICK:
                tick_int = cls.MAX_TICK
                
            return tick_int
            
        except (ValueError, OverflowError) as e:
            raise ValidationError(f"Invalid price for tick conversion: {price}") from e
    
    @classmethod
    def tick_to_price(cls, tick: int, decimals0: int = 18, decimals1: int = 6) -> float:
        """
        Convert a tick to the corresponding price with proper decimal adjustment.
        
        Args:
            tick: The tick value
            decimals0: Decimals for token0 (default: 18 for WETH)
            decimals1: Decimals for token1 (default: 6 for USDC)
            
        Returns:
            The corresponding price ratio (token1/token0) adjusted for decimals
            
        Raises:
            ValidationError: If tick is invalid
        """
        if tick < cls.MIN_TICK or tick > cls.MAX_TICK:
            raise ValidationError(f"Tick {tick} is out of range [{cls.MIN_TICK}, {cls.MAX_TICK}]")
        
        try:
            # Calculate raw price: price = 1.0001 ** tick
            raw_price = cls.TICK_BASE ** tick
            
            # Adjust for token decimals: price = raw_price * (10 ** decimals0) / (10 ** decimals1)
            decimal_adjusted_price = raw_price * (10 ** decimals0) / (10 ** decimals1)
            
            return float(decimal_adjusted_price)
            
        except (ValueError, OverflowError) as e:
            raise ValidationError(f"Invalid tick for price conversion: {tick}") from e
    
    @classmethod
    def sqrtPriceX96_to_price(cls, sqrtPriceX96: int, decimals0: int = 18, decimals1: int = 6) -> float:
        """
        Convert sqrtPriceX96 to price with proper decimal adjustment.
        
        Args:
            sqrtPriceX96: The sqrtPriceX96 value from pool
            decimals0: Decimals for token0 (default: 18 for WETH)
            decimals1: Decimals for token1 (default: 6 for USDC)
            
        Returns:
            The price ratio (token1/token0) adjusted for decimals
        """
        if sqrtPriceX96 <= 0:
            raise ValidationError(f"sqrtPriceX96 must be positive, got {sqrtPriceX96}")
        
        try:
            # Convert sqrtPriceX96 to raw price
            sqrt_price = sqrtPriceX96 / (1 << 96)  # Divide by 2^96
            raw_price = sqrt_price ** 2
            
            # Adjust for token decimals
            decimal_adjusted_price = raw_price * (10 ** decimals0) / (10 ** decimals1)
            
            return float(decimal_adjusted_price)
            
        except (ValueError, OverflowError) as e:
            raise ValidationError(f"Invalid sqrtPriceX96 for price conversion: {sqrtPriceX96}") from e
    
    @classmethod
    def tick_to_sqrt_price_x96(cls, tick: int) -> int:
        """
        Convert a tick to its corresponding sqrtPriceX96 value.
        
        Args:
            tick: The tick value
            
        Returns:
            The sqrtPriceX96 value
            
        Raises:
            ValidationError: If tick is invalid
        """
        if tick < cls.MIN_TICK or tick > cls.MAX_TICK:
            raise ValidationError(f"Tick {tick} is out of range [{cls.MIN_TICK}, {cls.MAX_TICK}]")
        
        try:
            # Calculate raw price: price = 1.0001 ** tick
            raw_price = cls.TICK_BASE ** tick
            
            # Convert to sqrt price
            sqrt_price = math.sqrt(raw_price)
            
            # Convert to sqrtPriceX96 (multiply by 2^96)
            sqrt_price_x96 = int(sqrt_price * (1 << 96))
            
            return sqrt_price_x96
            
        except (ValueError, OverflowError) as e:
            raise ValidationError(f"Invalid tick for sqrtPriceX96 conversion: {tick}") from e
    
    @classmethod
    def get_tick_range_for_price_range(cls, current_price: float, price_range_percent: float, 
                                       fee_tier: int) -> Tuple[int, int]:
        """
        Calculate tick range for a given price range percentage.
        
        Args:
            current_price: Current price of the pool
            price_range_percent: Price range as percentage (e.g., 10 for ±10%)
            fee_tier: Fee tier to determine tick spacing
            
        Returns:
            Tuple of (lower_tick, upper_tick)
            
        Raises:
            ValidationError: If parameters are invalid
        """
        if price_range_percent <= 0 or price_range_percent > 5000:
            raise ValidationError(f"Price range percent must be between 0 and 1000, got {price_range_percent}")
        
        if fee_tier not in FEE_TIERS:
            raise ValidationError(f"Invalid fee tier: {fee_tier}")
        
        try:
            # ✅ Invert price if it's quoted as token0/token1 (current_price < 1)
            # But skip inversion if price is already very large (likely testnet with correct format)
            if current_price < 1 and current_price > 0.001:
                effective_price = 1 / current_price
            else:
                effective_price = current_price  # Use as-is for very large prices or very small ones

            # Calculate price bounds
            range_multiplier = price_range_percent / 100
            lower_price = effective_price * (1 - range_multiplier)
            upper_price = effective_price * (1 + range_multiplier)
            
            # Handle edge cases where range is too wide
            if lower_price <= 0:
                # If lower price would be negative, use a very small positive price
                lower_price = effective_price * 0.001  # 0.1% of current price
                
            # Ensure prices are reasonable for tick conversion
            if upper_price <= 0:
                upper_price = effective_price * 2  # Default to 2x current price
                
            if lower_price >= upper_price:
                # Swap if somehow inverted
                lower_price, upper_price = upper_price * 0.5, lower_price * 2

            # Convert to ticks
            lower_tick = cls.price_to_tick(lower_price)
            upper_tick = cls.price_to_tick(upper_price)

            # Align to tick spacing
            tick_spacing = FEE_TIERS[fee_tier]["tick_spacing"]
            lower_tick = cls.align_tick_to_spacing(lower_tick, tick_spacing, round_up=False)
            upper_tick = cls.align_tick_to_spacing(upper_tick, tick_spacing, round_up=True)

            return lower_tick, upper_tick

        except Exception as e:
            raise ValidationError(f"Error calculating tick range: {str(e)}") from e
    
    @classmethod
    def align_tick_to_spacing(cls, tick: int, tick_spacing: int, round_up: bool = False) -> int:
        """
        Align a tick to the required tick spacing.
        
        Args:
            tick: The tick to align
            tick_spacing: The required tick spacing
            round_up: Whether to round up (True) or down (False)
            
        Returns:
            The aligned tick
        """
        if tick_spacing <= 0:
            raise ValidationError(f"Tick spacing must be positive, got {tick_spacing}")
        
        if round_up:
            aligned_tick = math.ceil(tick / tick_spacing) * tick_spacing
        else:
            aligned_tick = math.floor(tick / tick_spacing) * tick_spacing
        
        # Ensure within bounds
        aligned_tick = max(cls.MIN_TICK, min(cls.MAX_TICK, aligned_tick))
        
        return aligned_tick
    
    @classmethod
    def get_sqrt_price_x96(cls, price: float) -> int:
        """
        Convert price to sqrtPriceX96 format used by Uniswap V4.
        
        Args:
            price: The price ratio
            
        Returns:
            The price in sqrtPriceX96 format
        """
        if price <= 0:
            raise ValidationError(f"Price must be positive, got {price}")
        
        try:
            sqrt_price = math.sqrt(price)
            sqrt_price_x96 = int(sqrt_price * (2 ** 96))
            return sqrt_price_x96
            
        except (ValueError, OverflowError) as e:
            raise ValidationError(f"Invalid price for sqrtPriceX96 conversion: {price}") from e
    
    @classmethod
    def calculate_liquidity_for_amounts(cls, amount0: float, amount1: float, 
                                        price_lower: float, price_upper: float, 
                                        current_price: float) -> int:
        """
        Calculate liquidity amount for given token amounts and price range.
        
        This is a simplified calculation for demonstration purposes.
        In production, this would use the exact Uniswap V4 math.
        
        Args:
            amount0: Amount of token0
            amount1: Amount of token1
            price_lower: Lower price bound
            price_upper: Upper price bound
            current_price: Current price
            
        Returns:
            Calculated liquidity amount
        """
        if amount0 <= 0 and amount1 <= 0:
            raise ValidationError("At least one token amount must be positive")
        
        if price_lower >= price_upper:
            raise ValidationError("Lower price must be less than upper price")
        
        try:
            # Simplified liquidity calculation
            # In reality, this would use complex Uniswap V4 math
            
            # If current price is within range, calculate based on both amounts
            if price_lower <= current_price <= price_upper:
                # Use the more constraining amount
                liquidity_from_0 = amount0 * math.sqrt(current_price * price_upper) / (price_upper - current_price)
                liquidity_from_1 = amount1 / math.sqrt(current_price)
                liquidity = min(liquidity_from_0, liquidity_from_1) if liquidity_from_0 > 0 and liquidity_from_1 > 0 else max(liquidity_from_0, liquidity_from_1)
            elif current_price < price_lower:
                # Only token0 is active
                liquidity = amount0 * math.sqrt(price_lower * price_upper) / (price_upper - price_lower)
            else:
                # Only token1 is active
                liquidity = amount1 / (math.sqrt(price_upper) - math.sqrt(price_lower))
            
            return int(liquidity * 1e18)  # Convert to wei-like units
            
        except (ValueError, OverflowError, ZeroDivisionError) as e:
            raise ValidationError(f"Error calculating liquidity: {str(e)}") from e
    
    @classmethod
    def validate_tick_range(cls, tick_lower: int, tick_upper: int, tick_spacing: int) -> bool:
        """
        Validate that a tick range is valid for the given tick spacing.
        
        Args:
            tick_lower: Lower tick
            tick_upper: Upper tick
            tick_spacing: Required tick spacing
            
        Returns:
            True if valid, False otherwise
        """
        if tick_lower >= tick_upper:
            return False
        
        if tick_lower < cls.MIN_TICK or tick_upper > cls.MAX_TICK:
            return False
        
        if tick_lower % tick_spacing != 0 or tick_upper % tick_spacing != 0:
            return False
        
        return True 