import socket
import logging
from typing import List, Dict, Any
from yggdrasil_mcp.packs.loki.constants import SEVERITY_LEVELS

logger = logging.getLogger(__name__)

class NetworkScanner:
    """
    Local and remote network reconnaissance.
    Uses standard sockets for maximum portability (no root needed).
    """
    
    def scan_ports(self, host: str, ports: List[int] = None) -> List[int]:
        """Simple TCP connect scan."""
        if not ports:
            ports = [21, 22, 23, 25, 53, 80, 110, 135, 139, 443, 445, 1433, 3306, 3389, 5432, 8080]
            
        open_ports = []
        logger.info(f"Scanning {host} for {len(ports)} ports...")
        
        for port in ports:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(0.5)
                result = s.connect_ex((host, port))
                if result == 0:
                    open_ports.append(port)
                    
        return open_ports

    def get_local_ip(self) -> str:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return "127.0.0.1"

# Global instance
network_scanner = NetworkScanner()
