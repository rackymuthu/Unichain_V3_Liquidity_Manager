"""
Price fetching utilities for the Unichain CLI application.

This module handles fetching token prices from CoinGecko API with caching,
error handling, and fallback mechanisms.
"""

import requests
import time
from typing import Dict, Optional, List
from loguru import logger

from src.config.constants import TIMEOUT_SETTINGS, PRICE_CONSTANTS
from src.config.display_constants import API_CONFIG
from src.utils.exceptions import PriceError

class PriceCache:
    """Simple in-memory cache for token prices."""
    
    def __init__(self):
        self._cache: Dict[str, Dict] = {}
    
    def get(self, symbol: str) -> Optional[float]:
        """Get cached price if still valid."""
        if symbol in self._cache:
            cached_data = self._cache[symbol]
            if time.time() - cached_data['timestamp'] < TIMEOUT_SETTINGS['PRICE_CACHE_DURATION']:
                return cached_data['price']
        return None
    
    def set(self, symbol: str, price: float):
        """Cache a price with timestamp."""
        self._cache[symbol] = {
            'price': price,
            'timestamp': time.time()
        }

# Global price cache instance
price_cache = PriceCache()

class PriceFetcher:
    """Fetches token prices from CoinGecko API with caching."""
    
    def __init__(self):
        """Initialize the price fetcher with configuration."""
        self.base_url = API_CONFIG["COINGECKO_BASE_URL"]
        self.timeout = API_CONFIG["DEFAULT_TIMEOUT"]
        self._price_cache = {}
        self._cache_timestamps = {}
        self.cache_duration = TIMEOUT_SETTINGS["PRICE_CACHE_DURATION"]
        
        # Symbol to CoinGecko ID mapping
        self.symbol_to_id = API_CONFIG["COINGECKO_SYMBOLS"]

    def get_token_price(self, symbol: str) -> float:
        """
        Get current USD price for a token symbol.
        """
        # Check cache first
        cached_price = price_cache.get(symbol)
        if cached_price is not None:
            logger.debug(f"Using cached price for {symbol}: ${cached_price}")
            return cached_price
        
        try:
            price = self._fetch_price_from_api(symbol)
            if price == PRICE_CONSTANTS["FALLBACK_PRICE"]:
                logger.warning(f"Price for {symbol} is 0.0 or fallback. Cannot cache.")
                return 0.0
            
            # Cache the price
            price_cache.set(symbol, price)
            logger.debug(f"Cached price for {symbol}: ${price}")
            return price
                
        except PriceError as e:
            logger.error(f"Price fetching error for {symbol}: {e}")
            return 0.0
        except Exception as e:
            logger.error(f"Unexpected error fetching price for {symbol}: {str(e)}")
            return 0.0
    
    def get_multiple_prices(self, symbols: list) -> Dict[str, float]:
        """
        Get USD prices for multiple token symbols in a single API call.
        """
        prices = {}
        uncached_symbols = []
        
        # Check cache for each symbol
        for symbol in symbols:
            cached_price = price_cache.get(symbol)
            if cached_price is not None:
                prices[symbol] = cached_price
                logger.debug(f"Using cached price for {symbol}: ${cached_price}")
            else:
                uncached_symbols.append(symbol)
        
        if not uncached_symbols:
            return prices
        
        try:
            prices.update(self._fetch_multiple_prices_from_api(uncached_symbols))
            return prices
                
        except PriceError as e:
            logger.error(f"Price fetching error for multiple symbols: {e}")
            for symbol in uncached_symbols:
                prices[symbol] = 0.0
            return prices
        except Exception as e:
            logger.error(f"Unexpected error fetching multiple prices: {str(e)}")
            for symbol in uncached_symbols:
                prices[symbol] = 0.0
            return prices
        
    def _fetch_price_from_api(self, symbol: str) -> float:
        """
        Fetch token price from CoinGecko API.        
        """
        coingecko_id = self.symbol_to_id.get(symbol.upper())
        if not coingecko_id:
            logger.warning(f"No CoinGecko ID found for symbol: {symbol}")
            return PRICE_CONSTANTS["FALLBACK_PRICE"]
        
        try:
            url = f"{self.base_url}/simple/price"
            params = {
                'ids': coingecko_id,
                'vs_currencies': 'usd'
            }
            
            logger.debug(f"Fetching price for {symbol} from CoinGecko...")
            response = requests.get(url, params=params, timeout=self.timeout)
            
            if response.status_code == API_CONFIG["HTTP_SUCCESS_CODE"]:
                data = response.json()
                
                if coingecko_id in data and 'usd' in data[coingecko_id]:
                    price = data[coingecko_id]['usd']
                    logger.debug(f"Fetched price for {symbol}: ${price}")
                    return float(price)
                else:
                    logger.warning(f"Price data not found in response for {symbol}")
                    return PRICE_CONSTANTS["FALLBACK_PRICE"]
            else:
                logger.warning(f"CoinGecko API returned status {response.status_code} for {symbol}")
                return PRICE_CONSTANTS["FALLBACK_PRICE"]
                
        except requests.exceptions.Timeout:
            logger.error(f"Timeout fetching price for {symbol}")
            return PRICE_CONSTANTS["FALLBACK_PRICE"]
        except requests.exceptions.RequestException as e:
            logger.error(f"Network error fetching price for {symbol}: {str(e)}")
            return PRICE_CONSTANTS["FALLBACK_PRICE"]
        except Exception as e:
            logger.error(f"Unexpected error fetching price for {symbol}: {str(e)}")
            return PRICE_CONSTANTS["FALLBACK_PRICE"]

    def _fetch_multiple_prices_from_api(self, symbols: List[str]) -> Dict[str, float]:
        """
        Fetch multiple token prices from CoinGecko API in a single request.
        """
        prices = {}
        
        # Map symbols to CoinGecko IDs
        coingecko_ids = []
        symbol_to_id_map = {}
        
        for symbol in symbols:
            coingecko_id = self.symbol_to_id.get(symbol.upper())
            if coingecko_id:
                coingecko_ids.append(coingecko_id)
                symbol_to_id_map[coingecko_id] = symbol.upper()
            else:
                logger.warning(f"No CoinGecko ID found for symbol: {symbol}")
                prices[symbol.upper()] = PRICE_CONSTANTS["FALLBACK_PRICE"]
        
        if not coingecko_ids:
            return prices
        
        try:
            url = f"{self.base_url}/simple/price"
            params = {
                'ids': ','.join(coingecko_ids),
                'vs_currencies': 'usd'
            }
            
            logger.debug(f"Fetching prices for {len(coingecko_ids)} tokens from CoinGecko...")
            response = requests.get(url, params=params, timeout=self.timeout)
            
            if response.status_code == API_CONFIG["HTTP_SUCCESS_CODE"]:
                data = response.json()
                
                for coingecko_id, symbol in symbol_to_id_map.items():
                    if coingecko_id in data and 'usd' in data[coingecko_id]:
                        price = data[coingecko_id]['usd']
                        prices[symbol] = float(price)
                        logger.debug(f"Fetched price for {symbol}: ${price}")
                    else:
                        logger.warning(f"Price data not found for {symbol}")
                        prices[symbol] = PRICE_CONSTANTS["FALLBACK_PRICE"]
            else:
                logger.warning(f"CoinGecko API returned status {response.status_code}")
                for symbol in symbol_to_id_map.values():
                    prices[symbol] = PRICE_CONSTANTS["FALLBACK_PRICE"]
                    
        except requests.exceptions.Timeout:
            logger.error("Timeout fetching multiple prices")
            for symbol in symbol_to_id_map.values():
                prices[symbol] = PRICE_CONSTANTS["FALLBACK_PRICE"]
        except requests.exceptions.RequestException as e:
            logger.error(f"Network error fetching multiple prices: {str(e)}")
            for symbol in symbol_to_id_map.values():
                prices[symbol] = PRICE_CONSTANTS["FALLBACK_PRICE"]
        except Exception as e:
            logger.error(f"Unexpected error fetching multiple prices: {str(e)}")
            for symbol in symbol_to_id_map.values():
                prices[symbol] = PRICE_CONSTANTS["FALLBACK_PRICE"]
        
        return prices

# Global price fetcher instance
price_fetcher = PriceFetcher()

def get_token_price(symbol: str) -> float:
    """Get current USD price for a token symbol."""
    return price_fetcher.get_token_price(symbol)

def get_multiple_token_prices(symbols: list) -> Dict[str, float]:
    """Get USD prices for multiple tokens."""
    return price_fetcher.get_multiple_prices(symbols) 