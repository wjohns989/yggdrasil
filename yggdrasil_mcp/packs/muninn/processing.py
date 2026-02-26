import re
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

class SemanticChunker:
    """
    Logic-aware text splitting. 
    Preserves context by respecting Markdown headers and code blocks.
    """
    def __init__(self, chunk_size: int = 1000, overlap: int = 200):
        self.chunk_size = chunk_size
        self.overlap = overlap

    def split_text(self, text: str) -> List[str]:
        """
        Splits text into overlapping chunks, attempting to break at logical boundaries.
        """
        if len(text) <= self.chunk_size:
            return [text]

        # 1. Identify logical boundaries (Headers, Paragraphs)
        # We use a hierarchical approach
        separators = [
            "\n# ", "\n## ", "\n### ", # Markdown Headers
            "\n\n",                   # Paragraphs
            "\n",                     # Lines
            ". ",                     # Sentences
            " ",                      # Words
            ""                        # Characters (Fallback)
        ]
        
        chunks = self._recursive_split(text, separators)
        
        # 2. Merge small chunks with overlap
        merged_chunks = self._merge_chunks(chunks)
        
        return merged_chunks

    def _recursive_split(self, text: str, separators: List[str]) -> List[str]:
        if len(text) <= self.chunk_size or not separators:
            return [text]
            
        sep = separators[0]
        new_separators = separators[1:]
        
        # Split by current separator
        splits = text.split(sep)
        final_splits = []
        
        for i, s in enumerate(splits):
            # Re-attach the separator except for the first element
            fragment = s if i == 0 else sep + s
            if len(fragment) > self.chunk_size:
                # Recurse
                final_splits.extend(self._recursive_split(fragment, new_separators))
            else:
                final_splits.append(fragment)
                
        return final_splits

    def _merge_chunks(self, chunks: List[str]) -> List[str]:
        merged = []
        current_chunk = ""
        
        for c in chunks:
            if len(current_chunk) + len(c) <= self.chunk_size:
                current_chunk += c
            else:
                if current_chunk:
                    merged.append(current_chunk)
                # Keep overlap from the end of the previous chunk
                overlap_text = current_chunk[-self.overlap:] if len(current_chunk) > self.overlap else current_chunk
                current_chunk = overlap_text + c
                
        if current_chunk:
            merged.append(current_chunk)
            
        return merged

# Global instance
semantic_chunker = SemanticChunker()