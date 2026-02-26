import json
from typing import Optional, Dict, Any, List
from mcp.server.fastmcp import FastMCP
from yggdrasil_mcp.core.context import Domain
from yggdrasil_mcp.core.policy.models import Action, ResourceType
from yggdrasil_mcp.core.rpc import ygg_tool
from yggdrasil_mcp.storage.vector import vector_store
from yggdrasil_mcp.storage.sql import sql_storage
from yggdrasil_mcp.packs.muninn.retrieval import hybrid_retriever
from yggdrasil_mcp.packs.muninn.processing import semantic_chunker
from yggdrasil_mcp.providers.llm import llm_service
import logging
import os
import aiofiles

logger = logging.getLogger(__name__)

def register_muninn_tools(mcp: FastMCP):
    
    @ygg_tool(
        mcp=mcp, 
        name="muninn.add_memory", 
        domain=Domain.MUNINN, 
        action=Action.WRITE, 
        resource_type=ResourceType.MEMORY,
        description="Store a new memory snippet into Muninn with dual indexing (Vector + FTS5)."
    )
    async def add_memory(content: str, memory_id: str, metadata: Optional[str] = None) -> str:
        meta_dict = {}
        if metadata:
            try:
                meta_dict = json.loads(metadata)
            except json.JSONDecodeError:
                meta_dict = {"raw_metadata": metadata}
                
        # 1. Vector Index
        await vector_store.upsert_text(text=content, identifier=memory_id, metadata=meta_dict)
        
        # 2. SQL FTS5 Index
        from datetime import datetime, timezone
        sql_storage.add_memory(memory_id, Domain.MUNINN.value, content, meta_dict)
        
        return f"Successfully added memory '{memory_id}' to Muninn suite."

    @ygg_tool(
        mcp=mcp, 
        name="muninn.search_memory", 
        domain=Domain.MUNINN, 
        action=Action.READ, 
        resource_type=ResourceType.MEMORY,
        description="Search Muninn using Hybrid Retrieval (Vector + Keyword)."
    )
    async def search_memory(query: str, limit: int = 5) -> str:
        results = await hybrid_retriever.retrieve(query=query, limit=limit)
        if not results:
            return "No relevant memories found."
        
        formatted = ["### Hybrid Search Results (RRF Ranked):"]
        for r in results:
            formatted.append(f"- **ID**: {r['id']} (Score: {r.get('rrf_score', 0):.4f})\n  **Content**: {r['text']}")
        return "\n".join(formatted)

    @ygg_tool(
        mcp=mcp, 
        name="muninn.ingest_file", 
        domain=Domain.MUNINN, 
        action=Action.WRITE, 
        resource_type=ResourceType.FILE,
        description="Ingest a local file or directory into Muninn with automated semantic chunking."
    )
    async def ingest_file(path: str) -> str:
        if not os.path.exists(path):
            return f"Error: Path '{path}' not found."
            
        file_paths = []
        if os.path.isfile(path):
            file_paths.append(path)
        else:
            for root, _, files in os.walk(path):
                for f in files:
                    if f.endswith(('.py', '.md', '.txt', '.js', '.json')):
                        file_paths.append(os.path.join(root, f))
        
        count = 0
        for fp in file_paths:
            async with aiofiles.open(fp, mode='r', encoding='utf-8', errors='ignore') as f:
                content = await f.read()
                chunks = semantic_chunker.split_text(content)
                
                for i, chunk in enumerate(chunks):
                    chunk_id = f"{os.path.basename(fp)}_v{i}"
                    await add_memory(content=chunk, memory_id=chunk_id, metadata=json.dumps({"source": fp}))
                    count += 1
                    
        return f"Ingestion complete. Added {count} semantic chunks from {len(file_paths)} files."

    @ygg_tool(
        mcp=mcp, 
        name="muninn.hunt_memory", 
        domain=Domain.MUNINN, 
        action=Action.READ, 
        resource_type=ResourceType.MEMORY,
        description="Proactive agentic retrieval. Expands the query using the local LLM before searching the Muninn knowledge base."
    )
    async def hunt_memory(query: str, limit: int = 5) -> str:
        # 1. Expand query via LLM
        prompt = f"Expand the following search query with synonyms and related technical concepts to improve vector search recall. Query: '{query}'. Return ONLY the expanded keywords separated by spaces, no preamble."
        expanded_query = await llm_service.generate(prompt)
        
        # 2. Search using expanded query
        combined_query = f"{query} {expanded_query}"
        logger.info(f"Hunt Memory Expanded Query: {combined_query}")
        
        results = await vector_store.search(query=combined_query, limit=limit)
        if not results:
            return "No relevant memories found even after query expansion."
            
        formatted = [f"### Hunt Results (Expanded: {expanded_query}):"]
        for r in results:
            formatted.append(f"- **ID**: {r['id']} (Distance: {r['distance']:.4f})\\n  **Content**: {r['text']}")
        return "\\n".join(formatted)

    return {
        "add_memory": add_memory,
        "search_memory": search_memory,
        "hunt_memory": hunt_memory,
        "ingest_file": ingest_file
    }