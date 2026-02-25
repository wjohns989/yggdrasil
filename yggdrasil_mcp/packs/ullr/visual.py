import os
import httpx
import logging
import json
import re
from typing import List, Dict, Any, Optional
from bs4 import BeautifulSoup
from yggdrasil_mcp.packs.ullr.ghost import ghost_network

logger = logging.getLogger(__name__)

class VisualIntelligence:
    """
    Sovereign Reverse Image Search (Yandex-based) and Local Face Recognition.
    More powerful than Bing for identifying individuals and specific items.
    """
    
    async def yandex_reverse_search(self, image_url: str) -> List[Dict[str, str]]:
        """
        Performs a reverse image search on Yandex via GhostNetwork.
        Extracts 'similar images' and 'sites where the image is found'.
        """
        # 1. Get initial search link from Yandex upload/search endpoint
        upload_url = "https://yandex.com/images/search"
        params = {
            "rpt": "imageview",
            "url": image_url
        }
        
        async with ghost_network.get_ghost_client() as client:
            try:
                # Yandex usually redirects to a results page with a unique query ID
                resp = await client.get(upload_url, params=params)
                resp.raise_for_status()
                
                soup = BeautifulSoup(resp.text, "html.parser")
                results = []
                
                # Extract links to sites containing the image
                # Yandex uses various classes for results; these are common ones
                for item in soup.select(".CbirSites-Item, .other-sites__item"):
                    link = item.select_one("a.link")
                    title = item.select_one(".CbirSites-ItemTitle, .other-sites__item-title")
                    if link and title:
                        results.append({
                            "title": title.get_text(strip=True),
                            "url": link.get("href")
                        })
                
                # If no direct sites found, look for general visual matches
                if not results:
                    for item in soup.select(".serp-item__link"):
                        results.append({
                            "title": "Visual Match",
                            "url": "https://yandex.com" + item.get("href")
                        })
                        
                return results[:10]
            except Exception as e:
                logger.error(f"Yandex Reverse Search failed: {e}")
                return []

    def local_face_match(self, target_image_path: str, gallery_dir: str) -> List[Dict[str, Any]]:
        """
        Identify people in an image by comparing against a local gallery.
        Returns matches with confidence levels.
        """
        try:
            import face_recognition
        except ImportError:
            return [{"error": "face_recognition library not installed."}]

        if not os.path.exists(gallery_dir):
            return [{"error": f"Gallery directory {gallery_dir} not found."}]

        try:
            target_image = face_recognition.load_image_file(target_image_path)
            target_encodings = face_recognition.face_encodings(target_image)
            
            if not target_encodings:
                return [{"status": "no_faces_detected"}]
            
            matches = []
            for filename in os.listdir(gallery_dir):
                if filename.lower().endswith(('.png', '.jpg', '.jpeg')):
                    known_path = os.path.join(gallery_dir, filename)
                    known_image = face_recognition.load_image_file(known_path)
                    known_encodings = face_recognition.face_encodings(known_image)
                    
                    if known_encodings:
                        # Compare against the first face in the target
                        # Higher tolerance = more results, lower = stricter
                        distance = face_recognition.face_distance([known_encodings[0]], target_encodings[0])[0]
                        is_match = distance < 0.6
                        
                        if is_match:
                            matches.append({
                                "filename": filename,
                                "confidence": round((1 - distance) * 100, 2),
                                "matched": True
                            })
            
            return sorted(matches, key=lambda x: x['confidence'], reverse=True)
        except Exception as e:
            logger.error(f"Face matching error: {e}")
            return [{"error": str(e)}]

# Global instance
visual_intel = VisualIntelligence()
