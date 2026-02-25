import pytest
from unittest.mock import MagicMock, patch
from yggdrasil_mcp.storage.vector import VectorStore
from yggdrasil_mcp.core.context import YggContext, Domain, set_context
import shutil

@pytest.fixture
def mock_embedding_service():
    with patch("yggdrasil_mcp.storage.vector.embedding_service") as mock:
        # Mock embed_query to return an awaitable list of 384 dimensions
        async def mock_embed(text):
            return [0.1] * 384
        mock.embed_query = mock_embed
        yield mock

@pytest.fixture
def vector_store(tmp_path):
    # Use ephemeral storage for testing
    store = VectorStore(persist_directory=str(tmp_path / "test_chroma"))
    return store

@pytest.mark.asyncio
async def test_domain_isolation_in_vector_store(vector_store, mock_embedding_service):
    """Verify that search only returns results from the active domain."""
    
    # 1. Add to MUNINN
    ctx_muninn = YggContext(active_domain=Domain.MUNINN)
    set_context(ctx_muninn)
    await vector_store.add_text("Python coding patterns", "p1")
    
    # 2. Add to KVASIR
    ctx_kvasir = YggContext(active_domain=Domain.KVASIR)
    set_context(ctx_kvasir)
    await vector_store.add_text("Epic elven mythology", "k1")
    
    # 3. Search in MUNINN - should NOT find KVASIR
    set_context(ctx_muninn)
    results = await vector_store.search("mythology")
    assert len(results) == 1
    assert results[0]["id"] == "p1"
    assert results[0]["text"] == "Python coding patterns"
    
    # 4. Search in KVASIR - should NOT find MUNINN
    set_context(ctx_kvasir)
    results = await vector_store.search("python")
    assert len(results) == 1
    assert results[0]["id"] == "k1"
    assert results[0]["text"] == "Epic elven mythology"

@pytest.mark.asyncio
async def test_health_check_offline(tmp_path):
    from yggdrasil_mcp.providers.health import health_provider
    # Mock httpx failure
    with patch("httpx.AsyncClient.get", side_effect=Exception("Connection Refused")):
        health = await health_provider.get_all_health()
        assert health["ollama"]["status"] == "offline"
        assert health["lm_studio"]["status"] == "offline"