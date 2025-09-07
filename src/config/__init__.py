"""
Configuration package for Unichain V4 MVP

This package contains configuration constants and settings used throughout the application.
"""

# Import main configuration items from config.py to make them available at package level
from .config import (
    PROJECT_ROOT, DATA_DIR, LOGS_DIR,
    PRIVATE_KEY, DEFAULT_NETWORK, COINGECKO_API_KEY, ETHERSCAN_API_KEY,
    LOG_LEVEL, LOG_TO_FILE,
    NETWORKS, ABIS, TOKENS,
    validate_config, GAS_LIMIT
) 