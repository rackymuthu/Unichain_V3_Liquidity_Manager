"""
Logging configuration for the Unichain CLI application.
Provides clear, structured logging for both users and developers.
"""

import sys
from pathlib import Path
from loguru import logger
from rich.console import Console
from rich.text import Text
from typing import Optional, Dict, Any

from src.config import LOG_LEVEL, LOG_TO_FILE, LOGS_DIR
from src.config.display_constants import UI_SYMBOLS

# Initialize Rich console for beautiful output
console = Console()

class LoggerSetup:
    """Setup and configure logging for the application."""
    
    def __init__(self):
        self.setup_logger()
    
    def setup_logger(self):
        """Configure loguru logger with custom formatting."""
        # Remove default logger
        logger.remove()
        
        # No console logging - we'll use print_step for user feedback
        # All logging goes to files only
        
        # File logging if enabled
        if LOG_TO_FILE:
            # General log file without colors (clean text only)
            logger.add(
                LOGS_DIR / "unichain_cli.log",
                level="DEBUG",
                format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
                rotation="10 MB",
                retention="7 days",
                compression="zip",
                colorize=False  # Disable colors in log file for clean text
            )
            
            # Error log file without colors
            logger.add(
                LOGS_DIR / "errors.log",
                level="ERROR",
                format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
                rotation="5 MB",
                retention="30 days",
                compression="zip",
                colorize=False
            )
            
            # Transaction log file without colors
            logger.add(
                LOGS_DIR / "transactions.log",
                level="INFO",
                format="{time:YYYY-MM-DD HH:mm:ss} | {message}",
                filter=lambda record: "TRANSACTION" in record["extra"],
                rotation="10 MB",
                retention="30 days",
                colorize=False
            )

# Initialize logger setup
logger_setup = LoggerSetup()

# Core logging functions (file only - no terminal output)
def log_info(message: str, **kwargs):
    """Log informational message."""
    logger.info(message, **kwargs)

def log_success(message: str, **kwargs):
    """Log success message."""
    logger.success(message, **kwargs)

def log_warning(message: str, **kwargs):
    """Log warning message."""
    logger.warning(message, **kwargs)

def log_error(message: str, **kwargs):
    """Log error message."""
    logger.error(message, **kwargs)

def log_debug(message: str, **kwargs):
    """Log debug message."""
    logger.debug(message, **kwargs)

# Generic operation logging functions
def log_operation_start(operation: str, details: Dict[str, Any] = None, **kwargs):
    """Log the start of any operation with optional details."""
    details_str = ""
    if details:
        details_str = " (" + ", ".join([f"{k}={v}" for k, v in details.items()]) + ")"
    logger.info(f"OPERATION_START: {operation}{details_str}", **kwargs)

def log_operation_success(operation: str, details: Dict[str, Any] = None, **kwargs):
    """Log successful completion of any operation."""
    details_str = ""
    if details:
        details_str = " (" + ", ".join([f"{k}={v}" for k, v in details.items()]) + ")"
    logger.success(f"OPERATION_SUCCESS: {operation}{details_str}", **kwargs)

def log_operation_error(operation: str, error: str, details: Dict[str, Any] = None, **kwargs):
    """Log operation failure with error details."""
    details_str = ""
    if details:
        details_str = " (" + ", ".join([f"{k}={v}" for k, v in details.items()]) + ")"
    logger.error(f"OPERATION_ERROR: {operation} - Error: {error}{details_str}", **kwargs)

def log_transaction(tx_hash: str, action: str, network: str, details: Dict[str, Any] = None, **kwargs):
    """Log transaction details."""
    details_str = ""
    if details:
        details_str = " (" + ", ".join([f"{k}={v}" for k, v in details.items()]) + ")"
    logger.bind(TRANSACTION=True).info(
        f"TRANSACTION: {action} on {network} - Hash: {tx_hash}{details_str}",
        **kwargs
    )

def log_user_action(action: str, details: Dict[str, Any] = None, **kwargs):
    """Log user actions for audit trail."""
    details_str = ""
    if details:
        details_str = " (" + ", ".join([f"{k}={v}" for k, v in details.items()]) + ")"
    logger.info(f"USER_ACTION: {action}{details_str}", **kwargs)

def log_api_call(service: str, endpoint: str, status: str, details: Dict[str, Any] = None, **kwargs):
    """Log external API calls."""
    details_str = ""
    if details:
        details_str = " (" + ", ".join([f"{k}={v}" for k, v in details.items()]) + ")"
    logger.info(f"API_CALL: {service}{endpoint} - Status: {status}{details_str}", **kwargs)

def log_network_operation(network: str, operation: str, status: str, details: Dict[str, Any] = None, **kwargs):
    """Log network-related operations."""
    details_str = ""
    if details:
        details_str = " (" + ", ".join([f"{k}={v}" for k, v in details.items()]) + ")"
    logger.info(f"NETWORK: {network} {operation} - Status: {status}{details_str}", **kwargs)

def log_validation(validation_type: str, status: str, details: Dict[str, Any] = None, **kwargs):
    """Log validation operations for Uniswap V4 operations."""
    details_str = ""
    if details:
        details_str = " (" + ", ".join([f"{k}={v}" for k, v in details.items()]) + ")"
    logger.info(f"VALIDATION: {validation_type} - Status: {status}{details_str}", **kwargs)

def log_command_start(command: str, details: Dict[str, Any] = None, **kwargs):
    """Log the start of a CLI command with a clear separator."""
    details_str = ""
    if details:
        details_str = " (" + ", ".join([f"{k}={v}" for k, v in details.items()]) + ")"
    
    # Add separator line for clarity
    logger.info("=" * 80, **kwargs)
    logger.info(f"{UI_SYMBOLS['ROCKET']} EXECUTING {command.upper()}{details_str}", **kwargs)
    logger.info("-" * 80, **kwargs)

def log_command_end(command: str, success: bool = True, details: Dict[str, Any] = None, **kwargs):
    """Log the end of a CLI command with a clear separator."""
    details_str = ""
    if details:
        details_str = " (" + ", ".join([f"{k}={v}" for k, v in details.items()]) + ")"
    
    # Add separator line for clarity
    logger.info("-" * 80, **kwargs)
    if success:
        logger.success(f"✅ COMPLETED {command.upper()}{details_str}", **kwargs)
    else:
        logger.error(f"❌ FAILED {command.upper()}{details_str}", **kwargs)
    logger.info("=" * 80, **kwargs)

# User interface functions with operation-specific icons
def get_operation_icon(step: str) -> str:
    """Get appropriate icon for different operations."""
    step_lower = step.lower()
    
    # Liquidity-specific operations
    if any(word in step_lower for word in ['pool key', 'creating pool']):
        return "🔗"  # Link/Connection for pool key creation
    elif any(word in step_lower for word in ['pool state', 'fetching pool']):
        return "💎"  # Premium asset for pool/liquidity state
    elif any(word in step_lower for word in ['tick range', 'calculating tick']):
        return "📐"  # Mathematical calculation for ticks
    elif any(word in step_lower for word in ['converting amounts', 'converting minimum']):
        return "🧮"  # Calculator for conversions
    elif any(word in step_lower for word in ['liquidity amount', 'calculating liquidity']):
        return "⚖️"  # Balance/weighing for liquidity calculations
    elif any(word in step_lower for word in ['sorting tokens']):
        return "🔀"  # Shuffle/sort for token ordering
    
    # Connection and network operations
    elif any(word in step_lower for word in ['connect', 'connection', 'blockchain']):
        return "🌐"  # Network/global connection
    elif any(word in step_lower for word in ['network']):
        return "🌐"  # Network operations
    
    # Address and token resolution
    elif any(word in step_lower for word in ['resolving', 'resolve']):
        return "🔍"  # Search/discovery for address resolution
    elif any(word in step_lower for word in ['token addresses', 'token address']):
        return "🔍"  # Search for token discovery
    
    # Balance and fetching operations
    elif any(word in step_lower for word in ['balance', 'fetching balances']):
        return "💰"  # Money for balances
    elif any(word in step_lower for word in ['fetch', 'getting', 'retrieving']):
        return "💰"  # Money for general fetching
    
    # Transaction operations
    elif any(word in step_lower for word in ['transaction summary', 'summary']):
        return "📊"  # Analytics for summaries
    elif any(word in step_lower for word in ['executing transaction', 'execute']):
        return "🚀"  # Rocket for execution
    elif any(word in step_lower for word in ['transaction', 'sending', 'transfer']):
        return "📤"  # Outbox for transactions
    elif any(word in step_lower for word in ['transaction submitted']):
        return "📋"  # Clipboard for submitted transactions
    
    # Validation and checking operations
    elif any(word in step_lower for word in ['validat', 'check', 'verify']):
        return "🛡️"  # Shield for security/validation
    
    # Price and market operations
    elif any(word in step_lower for word in ['price', 'market', 'value']):
        return "💹"  # Chart trending up for prices
    
    # Gas operations
    elif any(word in step_lower for word in ['gas', 'fuel']):
        return "⛽"  # Fuel pump for gas
    
    # Configuration and setup operations
    elif any(word in step_lower for word in ['config', 'setup', 'initializ']):
        return "⚙️"  # Gear for configuration
    
    # Contract operations
    elif any(word in step_lower for word in ['contract']):
        return "🔗"  # Link for contract interaction
    
    # Save and storage operations
    elif any(word in step_lower for word in ['save', 'store', 'write']):
        return "💾"  # Floppy disk for storage
    
    # Loading operations
    elif any(word in step_lower for word in ['load', 'read']):
        return "📖"  # Book for loading/reading
    
    # Warning and error states
    elif any(word in step_lower for word in ['warning', 'failed', 'error']):
        return "⚠️"  # Warning triangle
    
    # Simulation mode
    elif any(word in step_lower for word in ['simulation', 'simulate']):
        return "🎭"  # Theater masks for simulation
    
    # Default processing icon
    else:
        return "🔄"  # Counterclockwise arrows for processing

def print_step(step: str, description: str = ""):
    """Print a step in the process with operation-specific icon and formatting."""
    icon = get_operation_icon(step)
    console.print(f"{icon} {step}", style="blue", end="")
    if description:
        console.print(f" - {description}", style="yellow")
    else:
        console.print()

def print_result(message: str, success: bool = True):
    """Print a result message with appropriate formatting."""
    if success:
        console.print(f"✅ {message}", style="green")
    else:
        console.print(f"❌ {message}", style="red")

def print_table_header(title: str):
    """Print a formatted table header."""
    console.print(f"\n[bold blue]{title}[/bold blue]")
    console.print("-" * len(title)) 