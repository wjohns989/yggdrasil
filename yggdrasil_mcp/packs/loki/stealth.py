import time
import random
import logging
from typing import List, Dict, Any
from scapy.all import IP, TCP, sr1, RandShort
import asyncio

logger = logging.getLogger(__name__)

class StealthScanner:
    """
    Non-attributable and discrete vulnerability reconnaissance.
    Uses packet crafting and adaptive timing to evade detection.
    """
    
    async def syn_scan(self, target: str, ports: List[int], jitter: float = 1.0) -> List[int]:
        """
        Perform a TCP SYN scan with adaptive timing.
        """
        open_ports = []
        
        # Randomize port order to evade signature detection
        shuffled_ports = list(ports)
        random.shuffle(shuffled_ports)
        
        logger.info(f"Initiating stealth scan on {target} ({len(ports)} ports)...")
        
        for port in shuffled_ports:
            # Add jitter (random delay) between packets
            delay = random.uniform(0.1, jitter)
            await asyncio.sleep(delay)
            
            try:
                # Craft SYN packet
                syn_packet = IP(dst=target) / TCP(sport=RandShort(), dport=port, flags="S")
                
                # Send and wait for 1 response
                # Note: sr1 is synchronous, we use thread pool for async integration if needed,
                # but for stealth, we want sequential control.
                response = sr1(syn_packet, timeout=1, verbose=0)
                
                if response and response.haslayer(TCP):
                    if response.getlayer(TCP).flags == 0x12: # SYN-ACK
                        open_ports.append(port)
                        # Send RST to close the connection stealthily
                        rst_packet = IP(dst=target) / TCP(sport=syn_packet[TCP].sport, dport=port, flags="R")
                        # (Fire and forget the reset)
            except Exception as e:
                logger.warning(f"Stealth scan packet failure for {target}:{port}: {e}")
                
        return sorted(open_ports)

    async def fingerprint_osint_target(self, target_info: Dict[str, Any]) -> str:
        """
        Transition from OSINT finding to discrete recon.
        """
        target_type = target_info.get("type")
        identifier = target_info.get("value")
        
        report = [f"### Stealth Recon Report for {identifier}"]
        
        if target_type == "ip":
            # Discrete port scan
            ports = [22, 80, 443, 3389, 8080]
            found = await self.syn_scan(identifier, ports)
            report.append(f"- **Discovery**: {len(found)} open ports found via SYN scan.")
            if found:
                report.append(f"- **Ports**: {found}")
        
        elif target_type == "domain":
            # Domain-level stealth check (passive)
            report.append("- **Passive Analysis**: Resolving infrastructure signatures...")
            # (Integrate with Loki network recon logic)
            
        return "\n".join(report)

# Global instance
stealth_scanner = StealthScanner()