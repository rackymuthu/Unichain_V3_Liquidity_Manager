"""
Custom exceptions for the Unichain CLI application.
Provides clear error messages and proper exception handling.
"""

import functools

class UnichainCLIException(Exception):
    """Base exception class for all Unichain CLI errors."""
    
    def __init__(self, message: str, details: str = None):
        self.message = message
        self.details = details
        super().__init__(self.message)
    
    def __str__(self):
        if self.details:
            return f"{self.message}\nDetails: {self.details}"
        return self.message

class ConfigurationError(UnichainCLIException):
    """Raised when there's a configuration error."""
    pass

class NetworkError(UnichainCLIException):
    """Raised when there's a network connection error."""
    pass

class WalletError(UnichainCLIException):
    """Raised when there's a wallet-related error."""
    pass

class ContractError(UnichainCLIException):
    """Raised when there's a smart contract interaction error."""
    pass

class TokenError(UnichainCLIException):
    """Raised when there's an ERC20 token-related error."""
    pass

class InsufficientBalanceError(UnichainCLIException):
    """Raised when there's insufficient balance for an operation."""
    pass

class TransactionError(UnichainCLIException):
    """Raised when there's a transaction-related error."""
    pass

class PriceError(UnichainCLIException):
    """Raised when there's a price fetching error."""
    pass

class LiquidityError(UnichainCLIException):
    """Raised when there's a liquidity operation error."""
    pass

class PoolError(UnichainCLIException):
    """Raised when there's a pool-related error."""
    pass

class ValidationError(UnichainCLIException):
    """Raised when there's a validation error."""
    pass

class UniswapError(UnichainCLIException):
    """Raised when there's a Uniswap-specific error."""
    pass

# Exception handler decorator
def handle_exceptions(func):
    """Decorator to handle exceptions and provide user-friendly error messages."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except UnichainCLIException as e:
            from .logger import log_error
            log_error(f"Operation failed: {e.message}")
            if e.details:
                log_error(f"Details: {e.details}")
            raise
        except Exception as e:
            from .logger import log_error
            log_error(f"Unexpected error: {str(e)}")
            raise UnichainCLIException(
                "An unexpected error occurred",
                details=str(e)
            )
    return wrapper

# Context manager for exception handling
class ExceptionContext:
    """Context manager for handling exceptions in specific operations."""
    
    def __init__(self, operation_name: str):
        self.operation_name = operation_name
    
    def __enter__(self):
        from .logger import print_step
        print_step(f"Starting {self.operation_name}")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        from .logger import print_result, log_error
        
        if exc_type is None:
            print_result(f"{self.operation_name} completed successfully")
            return True
        
        if issubclass(exc_type, UnichainCLIException):
            print_result(f"{self.operation_name} failed: {exc_val.message}", success=False)
            if exc_val.details:
                log_error(f"Details: {exc_val.details}")
        else:
            print_result(f"{self.operation_name} failed with unexpected error", success=False)
            log_error(f"Unexpected error in {self.operation_name}: {exc_val}")
        
        return False  # Don't suppress the exception 