import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from yggdrasil_mcp.core.context import YggContext, Domain, set_context
from yggdrasil_mcp.packs.muninn.tools import register_muninn_tools
from yggdrasil_mcp.packs.muninn.processing import semantic_chunker
from mcp.server.fastmcp import FastMCP

@pytest.fixture
def mock_mcp():
    return FastMCP("Test")

def test_semantic_chunker_markdown():
    text = "# Header\nContent here.\n## Subheader\nMore content."
    chunker = semantic_chunker.__class__(chunk_size=20, overlap=5)
    chunks = chunker.split_text(text)
    
    assert len(chunks) > 1
    assert any("Header" in c for c in chunks)
    assert any("Subheader" in c for c in chunks)

@pytest.mark.asyncio
async def test_muninn_hybrid_search_logic(mock_mcp, tmp_path):
    from yggdrasil_mcp.storage.sql import sql_storage
    # Mock SQL and Vector
    db_path = tmp_path / "sql.db"
    sql_storage.db_path = db_path
    sql_storage._db_instance = None
    
    with patch("yggdrasil_mcp.storage.vector.vector_store.search", new_callable=AsyncMock) as mock_v_search:
        # 1. Setup mock data
        mock_v_search.return_value = [{"id": "doc1", "text": "Semantic match", "metadata": {}, "distance": 0.1}]
        
        # Manually add to SQL
        sql_storage.add_memory("doc2", "muninn", "Keyword match", {})
        
        tools = register_muninn_tools(mock_mcp)
        search_tool = tools["search_memory"]
        
        set_context(YggContext(active_domain=Domain.MUNINN))
        
        # 2. Execute Hybrid Search
        result = await search_tool(query="match")
        
        # Result should contain both (RRF ranked)
        assert "doc1" in result
        assert "doc2" in result
        assert "Hybrid Search Results" in result