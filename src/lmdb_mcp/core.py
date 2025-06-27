"""Core LMDB wrapper functionality."""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

import lmdb


class LMDBMCP:
    """Simple LMDB wrapper for direct database operations.
    
    This class provides a thin wrapper around LMDB for basic key-value operations.
    It can be used directly for programmatic access without the MCP protocol overhead.
    """

    def __init__(self, path: Path | str, map_size: int = 1_073_741_824) -> None:
        """Initialize LMDB database.

        Args:
            path: Path to LMDB database directory
            map_size: Maximum size database may grow to (default: 1GB)

        """
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        
        self.env = lmdb.open(
            str(self.path), 
            map_size=map_size, 
            max_dbs=10,
            create=True
        )
        self.db = self.env.open_db(b"data", create=True)

    def read(self, key: str) -> Optional[bytes]:
        """Read value for key.
        
        Args:
            key: The key to read
            
        Returns:
            The value as bytes, or None if not found
        """
        with self.env.begin(db=self.db) as txn:
            value = txn.get(key.encode())
            return value

    def write(self, key: str, value: bytes) -> None:
        """Write value for key.
        
        Args:
            key: The key to write to
            value: The value as bytes
        """
        with self.env.begin(write=True, db=self.db) as txn:
            txn.put(key.encode(), value)

    def list_keys(self, prefix: str = "") -> List[str]:
        """List keys starting with prefix.
        
        Args:
            prefix: Optional prefix to filter keys
            
        Returns:
            List of matching keys
        """
        keys = []
        with self.env.begin(db=self.db) as txn:
            cursor = txn.cursor()
            if prefix:
                start = prefix.encode()
                if cursor.set_range(start):
                    for k in cursor.iternext(keys=True, values=False):
                        if not k.startswith(start):
                            break
                        keys.append(k.decode())
            else:
                keys = [k.decode() for k, _ in cursor]
        return keys

    def delete(self, key: str) -> bool:
        """Delete a key.
        
        Args:
            key: The key to delete
            
        Returns:
            True if key was deleted, False if not found
        """
        with self.env.begin(write=True, db=self.db) as txn:
            return txn.delete(key.encode())

    def cursor_scan(self, start: str = "", end: str = "", limit: int = 100) -> List[tuple[str, bytes]]:
        """Scan a range of keys using cursor.
        
        Args:
            start: Start key for range (inclusive)
            end: End key for range (inclusive)
            limit: Maximum number of entries to return
            
        Returns:
            List of (key, value) tuples
        """
        results = []
        with self.env.begin(db=self.db) as txn:
            cursor = txn.cursor()
            
            # Position cursor at start
            if start:
                if not cursor.set_range(start.encode()):
                    return results
            else:
                if not cursor.first():
                    return results
                    
            # Scan until end or limit
            for key, value in cursor:
                key_str = key.decode()
                
                # Check end boundary
                if end and key_str > end:
                    break
                    
                results.append((key_str, value))
                
                if len(results) >= limit:
                    break
                    
        return results

    def close(self) -> None:
        """Close the database environment."""
        if hasattr(self, 'env') and self.env:
            self.env.close()
            self.env = None

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()

    def stat(self) -> dict:
        """Get database statistics.
        
        Returns:
            Dictionary with database statistics
        """
        with self.env.begin() as txn:
            stat = txn.stat(db=self.db)
            return {
                'entries': stat['entries'],
                'depth': stat['depth'],
                'branch_pages': stat['branch_pages'],
                'leaf_pages': stat['leaf_pages'],
                'overflow_pages': stat['overflow_pages'],
                'page_size': stat['psize']
            }