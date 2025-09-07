"""
Display and UI Constants for Unichain CLI

This module contains all hardcoded display values, emojis, messages, 
and UI-related constants found throughout the codebase.
"""

import os

# ===== VERSION AND BRANDING =====
VERSION_CONFIG = {
    "CLI_VERSION": os.getenv("CLI_VERSION", "1.0.0"),
    "PROGRAM_NAME": os.getenv("PROGRAM_NAME", "Unichain CLI"),
    "BRAND_NAME": os.getenv("BRAND_NAME", "Unichain"),
    "AUTHOR": os.getenv("AUTHOR", "Unichain Team"),
}

# ===== EMOJI AND VISUAL SYMBOLS =====
UI_SYMBOLS = {
    # Transaction and Action Icons
    "DIAMOND": "💎",      # Premium/valuable operations
    "ROCKET": "🚀",       # Launch/execute operations
    "TROPHY": "🏆",       # Achievement/success
    "SHIELD": "🛡️",       # Protection/security operations
    "EXCHANGE": "🔄",     # Exchange/swap operations
    "CHART": "📊",        # Analytics/data display
    "MONEY": "💰",        # Money/financial operations
    "FIRE": "🔥",         # High activity/hot items
    "LIGHTNING": "⚡",    # Fast/instant operations
    "STAR": "⭐",         # Favorites/highlights
    "HEART": "❤️",        # Likes/preferences
    "THUMBS_UP": "👍",    # Approval/good
    "THUMBS_DOWN": "👎",  # Disapproval/bad
    "EYES": "👀",         # Watching/monitoring
    "EYE": "👁️",          # Review/inspection
    "BRAIN": "🧠",        # Intelligence/AI
    "ROBOT": "🤖",        # Automation/bots
    "CRYSTAL": "🔮",      # Predictions/future
    "MAGIC": "✨",        # Special/enhanced features
    "CROWN": "👑",        # Premium/VIP features
    "KEY": "🔑",          # Access/permissions
    "LOCK": "🔒",         # Security/locked
    "UNLOCK": "🔓",       # Unlocked/open
    "BELL": "🔔",         # Notifications/alerts
    "MEGAPHONE": "📢",    # Announcements
    "ENVELOPE": "📧",     # Messages/communication
    "PHONE": "📱",        # Mobile/device
    "COMPUTER": "💻",     # Desktop/computing
    "CLOUD": "☁️",        # Cloud/remote
    "DOWNLOAD": "⬇️",     # Download operations
    "UPLOAD": "⬆️",       # Upload operations
    
    # Process and Workflow Icons
    "LINK": "🔗",        # Connection/linking operations
    "CALCULATOR": "🧮",   # Calculations and conversions
    "BALANCE": "⚖️",      # Weighing/balancing operations  
    "SHUFFLE": "🔀",      # Sorting/reordering operations
    "SEARCH": "🔍",       # Discovery/search operations
    "SHIELD": "🛡️",       # Security/protection operations
    "FILTER": "🔽",       # Filtering/selection operations
    "RULER": "📐",        # Mathematical calculations
    "CLIPBOARD": "📋",    # Transaction records
    "THEATER": "🎭",      # Simulation/testing
    "GEAR": "⚙️",         # Configuration/setup
    "BOOK": "📖",         # Loading/reading operations
    "DISK": "💾",         # Storage/saving operations
    "OUTBOX": "📤",       # Sending/transactions
    "GLOBE": "🌐",        # Network operations
    "TRENDING": "💹",     # Price/market data
    "POOL": "🏊",         # Pool operations
    "TOKENS": "🪙",       # Token pairs
    "NETWORK": "🌐",      # Network information
    "INFO": "ℹ️",         # Information display
    "SUCCESS": "✅",      # Success status
    "WARNING": "⚠️",      # Warning status
    "ERROR": "❌",        # Error status
    "LOOP": "🔄",         # Processing/working
    "FUEL": "⛽",         # Gas/fuel operations
    "CLOCK": "🕐",        # Time/scheduling operations
    
    # Status Indicators
    "SUCCESS": "✅",
    "WARNING": "⚠️",
    "ERROR": "❌",
    "INFO": "ℹ️",
    "CHECK": "✅",  # Check mark for completed operations
}

# ===== DISPLAY FORMATTING =====
DISPLAY_FORMATS = {
    # Balance Display
    "MIN_BALANCE_THRESHOLD": float(os.getenv("MIN_BALANCE_THRESHOLD", "0.000001")),
    "ZERO_BALANCE_DISPLAY": os.getenv("ZERO_BALANCE_DISPLAY", "0.000000"),
    "ZERO_USD_DISPLAY": os.getenv("ZERO_USD_DISPLAY", "$0.00"),
    "MIN_PRICE_THRESHOLD": float(os.getenv("MIN_PRICE_THRESHOLD", "0.01")),
    
    # Address Display
    "ADDRESS_LENGTH": 42,  # Ethereum address length including 0x
    "ADDRESS_PREFIX": "0x",
    "NATIVE_TOKEN_DISPLAY": os.getenv("NATIVE_TOKEN_DISPLAY", "Native Token"),
    
    # Table Configuration  
    "DIM_STYLE": "[dim]",
    "DIM_CLOSE": "[/dim]",
}

# ===== API CONFIGURATION =====
API_CONFIG = {
    # CoinGecko API
    "COINGECKO_BASE_URL": os.getenv("COINGECKO_BASE_URL", "https://api.coingecko.com/api/v3"),
    "COINGECKO_SYMBOLS": {
        'ETH': 'ethereum',
        'WETH': 'weth',
        'USDC': 'usd-coin',
    },
    
    # HTTP Configuration
    "HTTP_SUCCESS_CODE": 200,
    "DEFAULT_TIMEOUT": int(os.getenv("API_TIMEOUT", "30")),
}

# ===== BUSINESS LOGIC CONSTANTS =====
BUSINESS_METRICS = {
    # Pricing and Economics
    "UNICHAIN_GAS_SAVINGS_PERCENT": float(os.getenv("UNICHAIN_GAS_SAVINGS", "95.0")),
    "MAX_GAS_COST_USD": float(os.getenv("MAX_GAS_COST_USD", "0.01")),
    "CONFIRMATION_TIME_SECONDS": float(os.getenv("CONFIRMATION_TIME", "1.0")),
    
    # APY and Fee Calculations
    "DEFAULT_APY_PERCENT": float(os.getenv("DEFAULT_APY_PERCENT", "0.30")),
    "TRADING_VOLUME_MULTIPLIER": float(os.getenv("TRADING_VOLUME_MULTIPLIER", "1.0")),
    
    # Position Management
    "DEFAULT_PRICE_RANGE_DISPLAY": os.getenv("DEFAULT_PRICE_RANGE_DISPLAY", "±10%"),
    "POSITION_ACTIVE_RANGE": os.getenv("POSITION_ACTIVE_RANGE", "±10% range"),
}

# ===== NETWORK CONSTANTS =====
NETWORK_CONSTANTS = {
    # Gas Estimation
    "GAS_ESTIMATES": {
        "add_liquidity": int(os.getenv("ADD_LIQUIDITY_GAS", "200000")),
        "remove_liquidity": int(os.getenv("REMOVE_LIQUIDITY_GAS", "150000")),
        "transfer": int(os.getenv("TRANSFER_GAS", "100000")),
        "approve": int(os.getenv("APPROVE_GAS", "100000")),
        "default": int(os.getenv("DEFAULT_GAS_ESTIMATE", "180000")),
    },
    
    # Gas Limits
    "MIN_GAS_LIMIT": int(os.getenv("MIN_GAS_LIMIT", "21000")),
    "MAX_GAS_LIMIT": int(os.getenv("MAX_GAS_LIMIT", "8000000")),
    
    # Transaction Configuration
    "DEFAULT_TX_TIMEOUT": int(os.getenv("DEFAULT_TX_TIMEOUT", "120")),  # seconds
    "MIN_DEADLINE_MINUTES": int(os.getenv("MIN_DEADLINE_MINUTES", "10")),
    "MAX_DEADLINE_HOURS": int(os.getenv("MAX_DEADLINE_HOURS", "1")),
}

# ===== TICK AND MATH CONSTANTS =====
TICK_LIMITS = {
    "MIN_TICK": int(os.getenv("MIN_TICK", "-887272")),
    "MAX_TICK": int(os.getenv("MAX_TICK", "887272")),
    "PERCENTAGE_DIVISOR": float(os.getenv("PERCENTAGE_DIVISOR", "100.0")),
}

# ===== DISPLAY MESSAGES =====
DISPLAY_MESSAGES = {
    # Welcome Messages
    "CLI_BANNER": f"{UI_SYMBOLS['ROCKET']} {VERSION_CONFIG['BRAND_NAME']} CLI v{VERSION_CONFIG['CLI_VERSION']}",
    "WELCOME_TEXT": f"Welcome to {VERSION_CONFIG['BRAND_NAME']} CLI",
    
    # Confirmation Messages
    "EXECUTE_ADD_LIQUIDITY": f"{UI_SYMBOLS['ROCKET']} Execute add liquidity transaction?",
    "EXECUTE_REMOVE_LIQUIDITY": f"{UI_SYMBOLS['ROCKET']} Execute remove liquidity transaction?",
    
    # Transaction Info
    "DEADLINE_DESCRIPTION": "Transaction timeout",
    
    # Risk Messaging
    "GAS_RISK_MESSAGE": f"Minimal on {VERSION_CONFIG['BRAND_NAME']} (<${BUSINESS_METRICS['MAX_GAS_COST_USD']:.2f})",
    "MEV_PROTECTION_MESSAGE": f"Built-in on {VERSION_CONFIG['BRAND_NAME']}",
    "PRICE_RANGE_RISK": f"Position active in {BUSINESS_METRICS['POSITION_ACTIVE_RANGE']}",
    
    # Savings Display
    "SAVINGS_MESSAGE": f"{UI_SYMBOLS['TROPHY']} {VERSION_CONFIG['BRAND_NAME']} Savings: ~{BUSINESS_METRICS['UNICHAIN_GAS_SAVINGS_PERCENT']:.0f}% vs Ethereum mainnet",
    "INSTANT_CONFIRMATION": f"{UI_SYMBOLS['LIGHTNING']} Instant Confirmation: <{BUSINESS_METRICS['CONFIRMATION_TIME_SECONDS']:.0f} second on {VERSION_CONFIG['BRAND_NAME']}",
    "SETTLEMENT_TIME": f"{UI_SYMBOLS['LIGHTNING']} Settlement: <{BUSINESS_METRICS['CONFIRMATION_TIME_SECONDS']:.0f} second on {VERSION_CONFIG['BRAND_NAME']}",
}

# ===== VALIDATION CONSTANTS =====
VALIDATION_CONFIG = {
    # Timing Validation
    "SECONDS_PER_MINUTE": 60,
    "SECONDS_PER_HOUR": 3600,
    
    # Suggested Fixes
    "SUGGESTED_FIXES": {
        "ADD_ETH": "Add more ETH to your wallet to cover gas fees",
        "REDUCE_AMOUNT": "Add more ETH to your wallet or reduce the amount",
        "SET_DEADLINE": f"Set deadline to at least {NETWORK_CONSTANTS['MIN_DEADLINE_MINUTES']} minutes from now",
    }
}

# ===== LOGGING CONSTANTS =====
LOGGING_CONFIG = {
    "LOG_FILE_NAME": os.getenv("LOG_FILE_NAME", "unichain_cli.log"),
    "COMMAND_EMOJIS": {
        "default": UI_SYMBOLS["MONEY"],
        "balance": UI_SYMBOLS["MONEY"],
        "liquidity": UI_SYMBOLS["CHART"],
        "add": UI_SYMBOLS["DIAMOND"],
        "remove": UI_SYMBOLS["EXCHANGE"],
    }
}

# ===== HELPER FUNCTIONS =====
def get_network_display(network: str, chain_id: int) -> str:
    """Get formatted network display string."""
    return f"{VERSION_CONFIG['BRAND_NAME']} {network.title()}"

def get_chain_id_display(chain_id: int) -> str:
    """Get formatted chain ID display string.""" 
    return f"Chain ID: {chain_id}"

def get_deadline_display_minutes(minutes: int) -> str:
    """Get formatted deadline display string."""
    return f"{minutes} minutes"

def get_gas_cost_display(gas_cost_eth: float, gas_cost_usd: float) -> str:
    """Get formatted gas cost display string."""
    return f"{UI_SYMBOLS['MONEY']} Total Gas Cost: {gas_cost_eth:.6f} ETH (${gas_cost_usd:.4f})"

def get_liquidity_estimate_display(estimated_units: int) -> str:
    """Get formatted liquidity estimate display."""
    return f"{UI_SYMBOLS['CHART']} Liquidity Units: ~{estimated_units:,} (estimated)"

def get_fee_earnings_display(apy_percent: float) -> str:
    """Get formatted fee earnings display."""
    return f"{UI_SYMBOLS['DIAMOND']} Fee Earnings: ~{apy_percent}% APY on trading volume"

def get_command_emoji(command: str) -> str:
    """Get emoji for command type."""
    return LOGGING_CONFIG["COMMAND_EMOJIS"].get(command, LOGGING_CONFIG["COMMAND_EMOJIS"]["default"]) 