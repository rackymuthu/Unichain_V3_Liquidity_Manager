"""
Position Tracker for Uniswap V3 Liquidity Positions

This module handles tracking and persistence of liquidity positions to JSON files.
Each position is saved as an individual file named with its transaction hash.
Tracks position creation, removal, and status changes.
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Any, Optional
from pathlib import Path

from src.config import DATA_DIR
from src.utils.logger import log_info, log_error, log_debug
from src.utils.exceptions import ValidationError

class PositionTracker:
    """Tracks and persists liquidity position data."""
    
    def __init__(self, network: str):
        self.network = network
        self.positions_dir = DATA_DIR / "positions" / network
        self.index_file = self.positions_dir / "index.json"
        
        # Ensure positions directory exists
        self.positions_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize index file if it doesn't exist
        if not self.index_file.exists():
            self._initialize_index_file()
    
    def _initialize_index_file(self):
        """Initialize an empty index file."""
        initial_data = {
            "network": self.network,
            "created_at": datetime.now().isoformat(),
            "last_updated": datetime.now().isoformat(),
            "total_positions": 0,
            "positions_index": {}
        }
        
        try:
            with open(self.index_file, 'w') as f:
                json.dump(initial_data, f, indent=2)
            log_info(f"Initialized positions index for {self.network}")
        except Exception as e:
            log_error(f"Failed to initialize positions index: {str(e)}")
            raise ValidationError(f"Could not create positions index: {str(e)}")
    
    def _load_index(self) -> Dict[str, Any]:
        """Load positions index from JSON file."""
        try:
            if not self.index_file.exists():
                self._initialize_index_file()
            
            with open(self.index_file, 'r') as f:
                data = json.load(f)
            
            # Ensure the data has the expected structure
            if 'positions_index' not in data:
                data['positions_index'] = {}
            if 'total_positions' not in data:
                data['total_positions'] = 0
            
            return data
        except Exception as e:
            log_error(f"Failed to load positions index: {str(e)}")
            # Return default structure if file is corrupted
            return {
                "network": self.network,
                "created_at": datetime.now().isoformat(),
                "last_updated": datetime.now().isoformat(),
                "total_positions": 0,
                "positions_index": {}
            }
    
    def _save_index(self, data: Dict[str, Any]):
        """Save positions index to JSON file."""
        try:
            data['last_updated'] = datetime.now().isoformat()
            data['total_positions'] = len(data['positions_index'])
            
            with open(self.index_file, 'w') as f:
                json.dump(data, f, indent=2)
            
            log_debug(f"Saved positions index for {self.network}")
        except Exception as e:
            log_error(f"Failed to save positions index: {str(e)}")
            raise ValidationError(f"Could not save positions index: {str(e)}")
    
    def _get_position_filename(self, tx_hash: str) -> str:
        """Generate position filename from transaction hash."""
        # Remove 0x prefix if present and use the full hash as filename
        clean_hash = tx_hash.replace('0x', '')
        return f"{clean_hash}.json"
    
    def _save_position_file(self, position_data: Dict[str, Any], tx_hash: str):
        """Save individual position data to its own file."""
        try:
            filename = self._get_position_filename(tx_hash)
            position_file = self.positions_dir / filename
            
            with open(position_file, 'w') as f:
                json.dump(position_data, f, indent=2)
            
            log_debug(f"Saved position file: {filename}")
            return filename
        except Exception as e:
            log_error(f"Failed to save position file: {str(e)}")
            raise ValidationError(f"Could not save position file: {str(e)}")
    
    def _load_position_file(self, filename: str) -> Optional[Dict[str, Any]]:
        """Load position data from individual file."""
        try:
            position_file = self.positions_dir / filename
            if not position_file.exists():
                return None
            
            with open(position_file, 'r') as f:
                return json.load(f)
        except Exception as e:
            log_error(f"Failed to load position file {filename}: {str(e)}")
            return None
    
    def add_position(self, token_id: int, position_data: Dict[str, Any]):
        """
        Add a new liquidity position to tracking.
        
        Args:
            token_id: NFT token ID of the position
            position_data: Position data from add_liquidity result
        """
        try:
            tx_hash = position_data.get('tx_hash', '')
            if not tx_hash:
                raise ValidationError("Transaction hash is required for position tracking")
            
            # Normalize transaction hash (add 0x prefix if missing)
            if not tx_hash.startswith('0x'):
                tx_hash = f"0x{tx_hash}"
                position_data['tx_hash'] = tx_hash  # Update the data with normalized hash
            
            log_info(f"Adding position {token_id} with tx_hash: {tx_hash}")
            
            # Create comprehensive position record
            position_record = {
                # Basic position info
                "token_id": token_id,
                "network": self.network,
                "status": "active",
                
                # Token pair information
                "token0": position_data.get('token0'),
                "token1": position_data.get('token1'),
                "token0_address": position_data.get('token0_address'),
                "token1_address": position_data.get('token1_address'),
                
                # Pool information
                "fee": position_data.get('fee'),
                "pool_address": position_data.get('pool_address'),
                
                # Position details
                "tick_lower": position_data.get('tick_lower'),
                "tick_upper": position_data.get('tick_upper'),
                "liquidity": position_data.get('liquidity'),
                "current_price": position_data.get('current_price'),
                "price_range": position_data.get('price_range'),
                
                # Price bounds
                "price_lower": position_data.get('price_lower'),
                "price_upper": position_data.get('price_upper'),
                
                # Amounts deposited
                "amount0_deposited": position_data.get('amount0'),
                "amount1_deposited": position_data.get('amount1'),
                "amount0_original": position_data.get('amount0_original'),
                "amount1_original": position_data.get('amount1_original'),
                
                # Transaction details
                "tx_hash": tx_hash,
                "block_number": position_data.get('block_number'),
                "gas_used": position_data.get('gas_used'),
                "gas_price": position_data.get('gas_price'),
                
                # Slippage settings
                "slippage": position_data.get('slippage'),
                
                # Timestamps
                "created_at": datetime.now().isoformat(),
                "last_updated": datetime.now().isoformat(),
                
                # Liquidity tracking
                "liquidity_changes": [
                    {
                        "action": "add",
                        "amount": position_data.get('liquidity'),
                        "percentage": 100.0,
                        "tx_hash": tx_hash,
                        "timestamp": datetime.now().isoformat()
                    }
                ],
                
                # Fee tracking (for future implementation)
                "fees_collected": {
                    "token0_fees": 0,
                    "token1_fees": 0,
                    "last_collection": None,
                    "collection_history": []
                },
                
                # Performance tracking
                "current_liquidity": position_data.get('liquidity'),
                "liquidity_percentage_remaining": 100.0
            }
            
            # Save individual position file
            try:
                filename = self._save_position_file(position_record, tx_hash)
                log_info(f"✅ Position file saved: {filename}")
            except Exception as e:
                log_error(f"❌ Failed to save position file: {str(e)}")
                raise ValidationError(f"Could not save position file: {str(e)}")
            
            # Update index
            try:
                index_data = self._load_index()
                log_debug(f"Loaded index with {len(index_data['positions_index'])} existing positions")
                
                index_data['positions_index'][str(token_id)] = {
                    "token_id": token_id,
                    "tx_hash": tx_hash,
                    "filename": filename,
                    "token0": position_data.get('token0'),
                    "token1": position_data.get('token1'),
                    "status": "active",
                    "created_at": position_record["created_at"],
                    "last_updated": position_record["last_updated"]
                }
                
                self._save_index(index_data)
                log_info(f"✅ Index updated with position {token_id}")
                
            except Exception as e:
                log_error(f"❌ Failed to update index file: {str(e)}")
                # Try to clean up the position file if index update failed
                try:
                    position_file = self.positions_dir / filename
                    if position_file.exists():
                        position_file.unlink()
                        log_info(f"Cleaned up orphaned position file: {filename}")
                except Exception as cleanup_error:
                    log_error(f"Failed to cleanup position file: {cleanup_error}")
                
                raise ValidationError(f"Could not update index file: {str(e)}")
            
            log_info(f"Added position {token_id} to tracking: {position_data.get('token0')}/{position_data.get('token1')} (file: {filename})")
            
        except Exception as e:
            log_error(f"Failed to add position {token_id}: {str(e)}")
            raise ValidationError(f"Could not track position: {str(e)}")
    
    def update_position_liquidity(self, token_id: int, action: str, liquidity_amount: int, 
                                 percentage: float, tx_hash: str, remaining_liquidity: int = None):
        """
        Update position liquidity when removed or partially removed.
        
        Args:
            token_id: NFT token ID
            action: 'remove' or 'collect_fees'
            liquidity_amount: Amount of liquidity removed
            percentage: Percentage of liquidity removed
            tx_hash: Transaction hash
            remaining_liquidity: Remaining liquidity after removal (optional)
        """
        try:
            index_data = self._load_index()
            token_id_str = str(token_id)
            
            if token_id_str not in index_data['positions_index']:
                raise ValidationError(f"Position {token_id} not found in tracking")
            
            # Get position filename and load position data
            index_entry = index_data['positions_index'][token_id_str]
            position = self._load_position_file(index_entry['filename'])
            
            if not position:
                raise ValidationError(f"Position file not found for token ID {token_id}")
            
            # Add liquidity change record
            liquidity_change = {
                "action": action,
                "amount": liquidity_amount,
                "percentage": percentage,
                "tx_hash": tx_hash,
                "timestamp": datetime.now().isoformat()
            }
            
            position['liquidity_changes'].append(liquidity_change)
            
            # Update current liquidity and percentage
            if remaining_liquidity is not None:
                position['current_liquidity'] = remaining_liquidity
                original_liquidity = position['liquidity']
                position['liquidity_percentage_remaining'] = (remaining_liquidity / original_liquidity) * 100
            else:
                # Calculate from percentage
                position['liquidity_percentage_remaining'] -= percentage
                if position['liquidity_percentage_remaining'] <= 0:
                    position['liquidity_percentage_remaining'] = 0
                    position['current_liquidity'] = 0
            
            # Update status based on remaining liquidity
            if position['liquidity_percentage_remaining'] <= 0:
                position['status'] = "closed"
            elif position['liquidity_percentage_remaining'] < 100:
                position['status'] = "partially_removed"
            
            # Update timestamp
            position['last_updated'] = datetime.now().isoformat()
            
            # Save updated position file
            self._save_position_file(position, position['tx_hash'])
            
            # Update index status
            index_entry['status'] = position['status']
            index_entry['last_updated'] = position['last_updated']
            self._save_index(index_data)
            
            log_info(f"Updated position {token_id} liquidity: {action} {percentage}% (remaining: {position['liquidity_percentage_remaining']:.1f}%)")
            
        except Exception as e:
            log_error(f"Failed to update position {token_id}: {str(e)}")
            raise ValidationError(f"Could not update position: {str(e)}")
    
    def add_fee_collection(self, token_id: int, token0_fees: float, token1_fees: float, tx_hash: str):
        """
        Record fee collection for a position.
        
        Args:
            token_id: NFT token ID
            token0_fees: Amount of token0 fees collected
            token1_fees: Amount of token1 fees collected
            tx_hash: Transaction hash
        """
        try:
            index_data = self._load_index()
            token_id_str = str(token_id)
            
            if token_id_str not in index_data['positions_index']:
                raise ValidationError(f"Position {token_id} not found in tracking")
            
            # Get position filename and load position data
            index_entry = index_data['positions_index'][token_id_str]
            position = self._load_position_file(index_entry['filename'])
            
            if not position:
                raise ValidationError(f"Position file not found for token ID {token_id}")
            
            # Update total fees collected
            position['fees_collected']['token0_fees'] += token0_fees
            position['fees_collected']['token1_fees'] += token1_fees
            position['fees_collected']['last_collection'] = datetime.now().isoformat()
            
            # Add to collection history
            fee_collection = {
                "token0_fees": token0_fees,
                "token1_fees": token1_fees,
                "tx_hash": tx_hash,
                "timestamp": datetime.now().isoformat()
            }
            
            position['fees_collected']['collection_history'].append(fee_collection)
            
            # Update timestamp
            position['last_updated'] = datetime.now().isoformat()
            
            # Save updated position file
            self._save_position_file(position, position['tx_hash'])
            
            # Update index timestamp
            index_entry['last_updated'] = position['last_updated']
            self._save_index(index_data)
            
            log_info(f"Recorded fee collection for position {token_id}: {token0_fees} {position['token0']}, {token1_fees} {position['token1']}")
            
        except Exception as e:
            log_error(f"Failed to record fee collection for position {token_id}: {str(e)}")
            raise ValidationError(f"Could not record fee collection: {str(e)}")
    
    def get_position(self, token_id: int) -> Optional[Dict[str, Any]]:
        """Get position data by token ID."""
        try:
            index_data = self._load_index()
            token_id_str = str(token_id)
            
            if token_id_str not in index_data['positions_index']:
                return None
            
            index_entry = index_data['positions_index'][token_id_str]
            return self._load_position_file(index_entry['filename'])
            
        except Exception as e:
            log_error(f"Failed to get position {token_id}: {str(e)}")
            return None
    
    def get_all_positions(self) -> List[Dict[str, Any]]:
        """Get all positions for this network."""
        try:
            index_data = self._load_index()
            positions = []
            
            for token_id, index_entry in index_data['positions_index'].items():
                position = self._load_position_file(index_entry['filename'])
                if position:
                    positions.append(position)
            
            return positions
        except Exception as e:
            log_error(f"Failed to get all positions: {str(e)}")
            return []
    
    def get_active_positions(self) -> List[Dict[str, Any]]:
        """Get only active positions (not fully closed)."""
        all_positions = self.get_all_positions()
        return [pos for pos in all_positions if pos.get('status') != 'closed']
    
    def get_positions_summary(self) -> Dict[str, Any]:
        """Get summary statistics of all positions."""
        try:
            positions = self.get_all_positions()
            
            total_positions = len(positions)
            active_positions = len([p for p in positions if p.get('status') == 'active'])
            partially_removed = len([p for p in positions if p.get('status') == 'partially_removed'])
            closed_positions = len([p for p in positions if p.get('status') == 'closed'])
            
            total_liquidity = sum(p.get('liquidity', 0) for p in positions)
            current_liquidity = sum(p.get('current_liquidity', 0) for p in positions)
            
            return {
                "network": self.network,
                "total_positions": total_positions,
                "active_positions": active_positions,
                "partially_removed_positions": partially_removed,
                "closed_positions": closed_positions,
                "total_original_liquidity": total_liquidity,
                "current_total_liquidity": current_liquidity,
                "positions": positions
            }
            
        except Exception as e:
            log_error(f"Failed to get positions summary: {str(e)}")
            return {
                "network": self.network,
                "error": str(e),
                "total_positions": 0,
                "positions": []
            }

    def repair_orphaned_positions(self) -> Dict[str, Any]:
        """
        Repair orphaned position files that exist but aren't in the index.
        
        Returns:
            Dictionary with repair results and statistics
        """
        try:
            log_info(f"Starting repair of orphaned positions for {self.network}")
            
            # Load current index
            index_data = self._load_index()
            indexed_filenames = {entry['filename'] for entry in index_data['positions_index'].values()}
            
            # Scan directory for all position files
            position_files = []
            for file_path in self.positions_dir.glob("*.json"):
                if file_path.name != "index.json":
                    position_files.append(file_path.name)
            
            # Find orphaned files
            orphaned_files = [f for f in position_files if f not in indexed_filenames]
            
            log_info(f"Found {len(position_files)} position files, {len(orphaned_files)} orphaned")
            
            repaired_count = 0
            errors = []
            
            for filename in orphaned_files:
                try:
                    # Load the orphaned position
                    position = self._load_position_file(filename)
                    if not position:
                        log_error(f"Could not load orphaned file: {filename}")
                        errors.append(f"Failed to load {filename}")
                        continue
                    
                    token_id = position.get('token_id')
                    if not token_id:
                        log_error(f"No token_id found in orphaned file: {filename}")
                        errors.append(f"No token_id in {filename}")
                        continue
                    
                    # Add to index
                    index_data['positions_index'][str(token_id)] = {
                        "token_id": token_id,
                        "tx_hash": position.get('tx_hash', ''),
                        "filename": filename,
                        "token0": position.get('token0', ''),
                        "token1": position.get('token1', ''),
                        "status": position.get('status', 'active'),
                        "created_at": position.get('created_at', ''),
                        "last_updated": position.get('last_updated', '')
                    }
                    
                    repaired_count += 1
                    log_info(f"✅ Repaired orphaned position {token_id} from file {filename}")
                    
                except Exception as e:
                    error_msg = f"Failed to repair {filename}: {str(e)}"
                    log_error(error_msg)
                    errors.append(error_msg)
            
            # Save updated index if any repairs were made
            if repaired_count > 0:
                self._save_index(index_data)
                log_info(f"✅ Saved updated index with {repaired_count} repaired positions")
            
            return {
                "success": True,
                "total_files": len(position_files),
                "orphaned_files": len(orphaned_files),
                "repaired_count": repaired_count,
                "errors": errors,
                "message": f"Repaired {repaired_count} orphaned positions"
            }
            
        except Exception as e:
            log_error(f"Failed to repair orphaned positions: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "repaired_count": 0
            }


# Global position tracker instances cache
_position_trackers: Dict[str, PositionTracker] = {}

def get_position_tracker(network: str) -> PositionTracker:
    """Get or create a position tracker for the specified network."""
    if network not in _position_trackers:
        _position_trackers[network] = PositionTracker(network)
    return _position_trackers[network] 