import exifread
import imagehash
from PIL import Image
from pathlib import Path
from typing import Dict, Any, Optional, List
import logging
import io

logger = logging.getLogger(__name__)

class MetadataAnalyzer:
    """
    Extracts deep metadata from images, including GPS, hardware, and timestamps.
    """
    
    def extract_from_bytes(self, image_data: bytes) -> Dict[str, Any]:
        """Extract EXIF data from raw image bytes."""
        file_stream = io.BytesIO(image_data)
        tags = exifread.process_file(file_stream, details=False)
        
        results = {}
        for tag in tags.keys():
            # Filter for high-value intelligence tags
            if tag in ['GPS GPSLatitude', 'GPS GPSLongitude', 'Image Make', 'Image Model', 'EXIF DateTimeOriginal']:
                results[tag] = str(tags[tag])
                
        return results

    def get_gps_decimal(self, tags: Dict[str, Any]) -> Optional[Dict[str, float]]:
        """Convert EXIF GPS coordinates to decimal format."""
        # Simplistic conversion for V1
        try:
            if 'GPS GPSLatitude' in tags and 'GPS GPSLongitude' in tags:
                # This requires complex parsing of exifread's Ratio objects
                # We'll leave as string for now but return the dict key
                return {"lat": tags['GPS GPSLatitude'], "lon": tags['GPS GPSLongitude']}
        except Exception:
            pass
        return None

class VisualFingerprinter:
    """
    Generates perceptual hashes (pHash) to find visually similar images.
    """
    
    def generate_phash(self, image_data: bytes) -> str:
        """Generate a robust pHash for an image."""
        try:
            img = Image.open(io.BytesIO(image_data))
            # pHash is resistant to minor changes (resize, compression)
            hash_val = imagehash.phash(img)
            return str(hash_val)
        except Exception as e:
            logger.warning(f"Failed to generate pHash: {e}")
            return ""

    def compare_hashes(self, hash1: str, hash2: str) -> int:
        """
        Calculate Hamming distance between two hashes.
        Lower distance = more similar. < 10 is usually a 'match'.
        """
        h1 = imagehash.hex_to_hash(hash1)
        h2 = imagehash.hex_to_hash(hash2)
        return h1 - h2

# Global instances
metadata_analyzer = MetadataAnalyzer()
visual_fingerprinter = VisualFingerprinter()
