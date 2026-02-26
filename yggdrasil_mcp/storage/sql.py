from pathlib import Path
from sqlite_utils import Database
from yggdrasil_mcp.core.config import config
from typing import Dict, Any, List, Optional
import logging

logger = logging.getLogger(__name__)

class SQLStorage:
    """
    Handles relational storage and Full-Text Search (FTS5).
    Provides keyword-based indexing for memories.
    """
    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or config.data_dir / "yggdrasil_relational.db"
        self._db_instance = None

    @property
    def db(self) -> Database:
        if self._db_instance is None:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            # Enable multithreading for SQLite
            import sqlite3
            conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
            self._db_instance = Database(conn)
            self._ensure_schema()
        return self._db_instance

    def _ensure_schema(self):
        """Create tables and enable FTS5."""
        # Memories table
        if "memories" not in self.db.table_names():
            self.db["memories"].create({
                "id": str,
                "domain": str,
                "content": str,
                "metadata_json": str,
                "timestamp": float
            }, pk="id")
            
            # Enable Full-Text Search on content
            self.db["memories"].enable_fts(["content"], create_triggers=True)
            logger.info("SQLStorage: FTS5 enabled for memories table.")

    def add_memory(self, memory_id: str, domain: str, content: str, metadata: Dict[str, Any]):
        self.db["memories"].insert({
            "id": memory_id,
            "domain": domain,
            "content": content,
            "metadata_json": json.dumps(metadata) if metadata else "{}",
            "timestamp": datetime.now(timezone.utc).timestamp()
        }, replace=True)

    def search_keyword(self, query: str, domain: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Perform FTS5 keyword search using parameterized query."""
        # Use .search() with proper filtering to avoid SQLi
        # sqlite-utils .search() handles the FTS matching securely
        results = list(self.db["memories"].search(
            query, 
            where="domain = :domain", 
            where_args={"domain": domain}, 
            limit=limit
        ))
        return results

import json
from datetime import datetime, timezone
# Global instance
sql_storage = SQLStorage()