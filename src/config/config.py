"""
Configuration Management for Unichain CLI

This module handles all configuration settings including environment variables,
network configurations, token definitions, and validation.
"""

import os
import json
from pathlib import Path
from typing import Dict, Any
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Project directories
PROJECT_ROOT = Path(__file__).parent.parent.parent
DATA_DIR = PROJECT_ROOT / "data"
LOGS_DIR = PROJECT_ROOT / "logs"
LOGS_DIR.mkdir(exist_ok=True)

# Environment variables
PRIVATE_KEY = os.getenv("PRIVATE_KEY", "")
DEFAULT_NETWORK = os.getenv("DEFAULT_NETWORK", "testnet")
COINGECKO_API_KEY = os.getenv("COINGECKO_API_KEY", "")
ETHERSCAN_API_KEY = os.getenv("ETHERSCAN_API_KEY", "")

# Logging configuration
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_TO_FILE = os.getenv("LOG_TO_FILE", "true").lower() == "true"

def load_networks() -> Dict[str, Any]:
    """Load network configurations from JSON file."""
    networks_file = DATA_DIR / "config" / "networks.json"
    if networks_file.exists():
        try:
            with open(networks_file, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            print(f"Warning: Failed to load networks.json: {e}")
            return {}
    return {}

def load_abis() -> Dict[str, Any]:
    """Load ABI configurations from JSON files."""
    erc20_file = DATA_DIR / "abis" / "erc20.json"
    v3_factory_file = DATA_DIR / "abis" / "UniswapV3Factory.json"
    v3_pool_file = DATA_DIR / "abis" / "UniswapV3Pool.json"
    pool_manager_file = DATA_DIR / "abis" / "PoolManager.json"
    v3_position_manager_file = DATA_DIR / "abis" / "V3NonfungiblePositionManager.json"
    abis = {}
    
    if erc20_file.exists():
        try:
            with open(erc20_file, "r") as f:
                abis["ERC20"] = json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            print(f"Warning: Failed to load erc20.json: {e}")
    
    if v3_factory_file.exists():
        try:
            with open(v3_factory_file, "r") as f:
                abis["UniswapV3Factory"] = json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            print(f"Warning: Failed to load UniswapV3Factory.json: {e}")
    
    if v3_pool_file.exists():
        try:
            with open(v3_pool_file, "r") as f:
                abis["UniswapV3Pool"] = json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            print(f"Warning: Failed to load UniswapV3Pool.json: {e}")
    
    if pool_manager_file.exists():
        try:
            with open(pool_manager_file, "r") as f:
                abis["PoolManager"] = json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            print(f"Warning: Failed to load PoolManager.json: {e}")
    
    if v3_position_manager_file.exists():
        try:
            with open(v3_position_manager_file, "r") as f:
                abis["V3PositionManager"] = json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            print(f"Warning: Failed to load V3NonfungiblePositionManager.json: {e}")
    
    return abis

def extract_tokens_from_networks(networks: Dict[str, Any]) -> Dict[str, Any]:
    """Extract tokens from networks configuration for backward compatibility."""
    tokens = {}
    for network_name, network_config in networks.items():
        if "tokens" in network_config:
            for token_symbol, token_config in network_config["tokens"].items():
                token_key = f"{network_name}_{token_symbol}"
                tokens[token_key] = {
                    **token_config,
                    "network": network_name
                }
    return tokens

# Load configurations
NETWORKS = load_networks()
ABIS = load_abis()
TOKENS = extract_tokens_from_networks(NETWORKS)


def validate_config():
    """Validate configuration settings."""
    if not PRIVATE_KEY:
        raise ValueError("PRIVATE_KEY not found in environment variables")
    
    if DEFAULT_NETWORK not in NETWORKS:
        raise ValueError(f"DEFAULT_NETWORK '{DEFAULT_NETWORK}' not found in networks.json")
    
    return True

# Gas settings - using basic settings, detailed gas config is in constants.py
GAS_LIMIT = 500000

# Removed duplicate constants that are now in src/config/constants.py:
# - GAS_PRICE_GWEI (now in constants.py with proper Unichain value of 0.1)
# - PRICE_API_TIMEOUT (now in constants.py as TIMEOUT_SETTINGS)
# - PRICE_CACHE_DURATION (now in constants.py as TIMEOUT_SETTINGS)
# - TABLE_MAX_WIDTH (now in constants.py as DISPLAY_CONSTANTS)
# - DECIMAL_PLACES (now in constants.py as DISPLAY_CONSTANTS)
