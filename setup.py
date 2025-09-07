"""
Unichain CLI Package Setup Configuration

This setup.py file configures the Unichain CLI package for installation.
The CLI provides tools for interacting with Uniswap V4 and ERC20 tokens on Ethereum.

Features:
- Balance checking for ETH and ERC20 tokens
- Multi-network support (mainnet, sepolia)
- Rich terminal interface with tables and colors
- Comprehensive logging and error handling
- Extensible architecture for future liquidity management features

Installation:
    pip install -e .  # For development installation
    
Entry Points:
    cli - Main command-line interface

Author: Unichain Team
Version: 1.0.0
"""

from setuptools import setup, find_packages

setup(
    name="unichain-cli",
    version="1.0.0",
    description="CLI tool for interacting with Uniswap V4 and ERC20 tokens",
    
    # Automatically find all packages in the project
    packages=find_packages(),
    
    # Core dependencies required for the CLI to function
    install_requires=[
        "web3>=6.0.0",          # Ethereum blockchain interaction
        "click>=8.0.0",         # Command-line interface framework
        "rich>=13.0.0",         # Beautiful terminal output and tables
        "python-dotenv>=1.0.0", # Environment variable management
        "loguru>=0.7.0",        # Advanced logging with rotation
        "requests>=2.28.0",     # HTTP requests for price APIs
        "eth-account>=0.9.0",   # Ethereum account and transaction signing
        "pydantic>=2.0.0",      # Data validation and settings management
    ],
    
    # Define the CLI entry point - makes 'cli' command available globally
    entry_points={
        'console_scripts': [
            'cli=src.cli:main',  # Maps 'cli' command to main() function in src.cli
        ],
    },
    
    # Minimum Python version requirement
    python_requires=">=3.8",
) 