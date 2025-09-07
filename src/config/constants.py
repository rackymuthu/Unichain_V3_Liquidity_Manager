"""
Constants Configuration for Unichain V4 MVP

This module centralizes all hardcoded values used throughout the application
to make them configurable and maintainable.
"""

import os
from typing import Dict, Any

# ============================================================================
# MATHEMATICAL CONSTANTS
# ============================================================================

# Uniswap V4 mathematical constants
UNISWAP_V4_CONSTANTS = {
    "TICK_BASE": 1.0001,  # Base for tick-to-price conversion
    "X96_SHIFT": 96,      # Bit shift for X96 format
    "SQRT_PRICE_X96_MULTIPLIER": 2 ** 96,  # Multiplier for X96 format
}

# Gas settings - using basic settings, detailed gas config is in constants.py
GAS_LIMIT = 500000

# Default token decimals
DEFAULT_TOKEN_DECIMALS = {
    "ETH": 18,
    "USDC": 6,
    "USDT": 6,
    "DAI": 18,
    "WETH": 18,
    "DEFAULT": 18,
}

# ETH address representation
ETH_ADDRESS = "0x0000000000000000000000000000000000000000"

# ============================================================================
# FEE TIERS AND TICK SPACING
# ============================================================================

# Supported fee tiers with their tick spacing
FEE_TIERS = {
    500: {"tick_spacing": 10, "name": "0.05%"},
    3000: {"tick_spacing": 60, "name": "0.30%"},
    10000: {"tick_spacing": 200, "name": "1.00%"}
}

# Default fee tier
DEFAULT_FEE_TIER = 3000

# ============================================================================
# VALIDATION LIMITS
# ============================================================================

# Slippage validation limits
SLIPPAGE_LIMITS = {
    "MIN": float(os.getenv("MIN_SLIPPAGE", "0.1")),  # 0.1%
    "MAX": float(os.getenv("MAX_SLIPPAGE", "50.0")),  # 50%
    "DEFAULT": float(os.getenv("DEFAULT_SLIPPAGE", "0.5")),  # 0.5%
}

# Price range validation limits
PRICE_RANGE_LIMITS = {
    "MIN": float(os.getenv("MIN_PRICE_RANGE", "1.0")),  # 1%
    "MAX": float(os.getenv("MAX_PRICE_RANGE", "1000.0")),  # 1000% for testnet debugging
    "DEFAULT": float(os.getenv("DEFAULT_PRICE_RANGE", "10.0")),  # 10%
}

# ============================================================================
# TIME-BASED CONSTANTS
# ============================================================================

# Transaction deadline settings
DEADLINE_SETTINGS = {
    "DEFAULT_MINUTES": int(os.getenv("DEFAULT_DEADLINE_MINUTES", "20")),  # 20 minutes
    "MAX_HOURS": int(os.getenv("MAX_DEADLINE_HOURS", "1")),  # 1 hour
    "SECONDS_PER_MINUTE": 60,
}

# Cache and timeout settings
TIMEOUT_SETTINGS = {
    "PRICE_API_TIMEOUT": int(os.getenv("PRICE_API_TIMEOUT", "10")),  # 10 seconds
    "PRICE_CACHE_DURATION": int(os.getenv("PRICE_CACHE_DURATION", "300")),  # 5 minutes
    "CONTRACT_CALL_TIMEOUT": int(os.getenv("CONTRACT_CALL_TIMEOUT", "30")),  # 30 seconds
}

# ============================================================================
# GAS ESTIMATION CONSTANTS
# ============================================================================

# Gas estimation settings
GAS_ESTIMATES = {
    "BASE_GAS": {
        "add_liquidity": int(os.getenv("GAS_ADD_LIQUIDITY", "180000")),
        "remove_liquidity": int(os.getenv("GAS_REMOVE_LIQUIDITY", "150000")),
        "swap": int(os.getenv("GAS_SWAP", "120000")),
        "minimum": int(os.getenv("GAS_MINIMUM", "21000")),
    },
    "GAS_PRICE_GWEI": float(os.getenv("GAS_PRICE_GWEI", "0.1")),  # Unichain low gas price
    "GAS_LIMIT_MULTIPLIER": float(os.getenv("GAS_LIMIT_MULTIPLIER", "1.2")),  # 20% buffer
}

# ============================================================================
# LIQUIDITY CALCULATION CONSTANTS
# ============================================================================

# Liquidity calculation multipliers (simplified calculations)
LIQUIDITY_CONSTANTS = {
    "AMOUNT_TO_LIQUIDITY_MULTIPLIER": int(os.getenv("LIQUIDITY_MULTIPLIER", "1000")),
    "ESTIMATED_LIQUIDITY_UNITS": int(os.getenv("ESTIMATED_LIQUIDITY_UNITS", "1000000000")),
    "POSITION_PERCENTAGE_DIVISOR": int(os.getenv("POSITION_PERCENTAGE_DIVISOR", "1000000000")),
}

# ============================================================================
# PRICE ESTIMATION AND FALLBACKS
# ============================================================================

# Price estimation constants
PRICE_CONSTANTS = {
    "FALLBACK_PRICE": float(os.getenv("FALLBACK_PRICE", "1.0")),
    "FALLBACK_TICK": int(os.getenv("FALLBACK_TICK", "0")),
    "ETH_PRICE_USD": float(os.getenv("ETH_PRICE_USD", "2600")),  # Fallback ETH price
}

# Token price estimation multipliers for dry run
DRY_RUN_ESTIMATES = {
    "TOKEN0_AMOUNT_MULTIPLIER": float(os.getenv("TOKEN0_ESTIMATE_MULTIPLIER", "1.0")),
    "TOKEN1_AMOUNT_MULTIPLIER": float(os.getenv("TOKEN1_ESTIMATE_MULTIPLIER", "0.26")),
    "FEE_ESTIMATE_MULTIPLIER": float(os.getenv("FEE_ESTIMATE_MULTIPLIER", "0.0026")),
}

# ============================================================================
# DISPLAY AND FORMATTING CONSTANTS
# ============================================================================

# Display settings
DISPLAY_CONSTANTS = {
    "TABLE_MAX_WIDTH": int(os.getenv("TABLE_MAX_WIDTH", "120")),
    "DECIMAL_PLACES": int(os.getenv("DECIMAL_PLACES", "6")),
    "PRICE_DECIMAL_PLACES": int(os.getenv("PRICE_DECIMAL_PLACES", "4")),
    "PERCENTAGE_DECIMAL_PLACES": int(os.getenv("PERCENTAGE_DECIMAL_PLACES", "2")),
}

# Transaction hash generation (for simulation)
SIMULATION_CONSTANTS = {
    "TX_HASH_LENGTH": int(os.getenv("TX_HASH_LENGTH", "64")),
    "CONFIRMATION_BLOCKS": int(os.getenv("CONFIRMATION_BLOCKS", "1")),
}

# ============================================================================
# VALIDATION ERROR MESSAGES
# ============================================================================

# Error message templates
ERROR_MESSAGES = {
    "INVALID_SLIPPAGE": "Slippage must be between {min}% and {max}%, got {value}%",
    "INVALID_PRICE_RANGE": "Price range must be between {min}% and {max}%, got {value}%",
    "INVALID_FEE_TIER": "Fee tier must be one of {tiers}, got {value}",
    "INVALID_TICK_RANGE": "Lower tick ({lower}) must be less than upper tick ({upper})",
    "POOL_NOT_INITIALIZED": "Pool exists but is not initialized for {token0}/{token1} with {fee}% fee",
    "POOL_NOT_FOUND": "Pool does not exist for {token0}/{token1} with {fee}% fee",
}

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_token_decimals(token_symbol: str) -> int:
    """Get token decimals with fallback to default."""
    return DEFAULT_TOKEN_DECIMALS.get(token_symbol.upper(), DEFAULT_TOKEN_DECIMALS["DEFAULT"])

def is_eth_address(address: str) -> bool:
    """Check if address represents ETH."""
    return address == ETH_ADDRESS 