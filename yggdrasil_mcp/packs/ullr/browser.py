import asyncio
import logging
from typing import Optional, Dict, Any
from playwright.async_api import async_playwright, Browser, BrowserContext, Page
from yggdrasil_mcp.packs.ullr.opsec import opsec

logger = logging.getLogger(__name__)

class GhostBrowser:
    """
    Managed Headless Browser cluster for anonymous, JS-heavy OSINT.
    Supports Tor routing and stealth evasion.
    """
    def __init__(self, use_tor: bool = True):
        self.use_tor = use_tor
        self.proxy_url = "socks5://127.0.0.1:9050" if use_tor else None
        self._playwright = None
        self._browser = None

    async def __aenter__(self):
        self._playwright = await async_playwright().start()
        
        launch_kwargs = {
            "headless": True,
            "args": [
                "--disable-blink-features=AutomationControlled", # Hide automation flag
                "--no-sandbox",
                "--disable-dev-shm-usage"
            ]
        }
        
        if self.proxy_url:
            launch_kwargs["proxy"] = {"server": self.proxy_url}
            
        self._browser = await self._playwright.chromium.launch(**launch_kwargs)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()

    async def new_stealth_page(self) -> Page:
        """Create a new page with randomized headers and viewport."""
        headers = opsec.get_headers()
        context = await self._browser.new_context(
            user_agent=headers["User-Agent"],
            viewport={"width": 1920, "height": 1080},
            extra_http_headers=headers
        )
        page = await context.new_page()
        
        # Inject script to further hide automation
        await page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)
        return page

    async def scrape_full_content(self, url: str, wait_for_selector: Optional[str] = None) -> str:
        """
        Navigate to URL, wait for dynamic content, and return clean HTML.
        """
        async with self:
            page = await self.new_stealth_page()
            try:
                logger.info(f"GhostBrowser: Navigating to {url}")
                await page.goto(url, wait_until="networkidle", timeout=60000)
                
                if wait_for_selector:
                    await page.wait_for_selector(wait_for_selector, timeout=10000)
                
                # Simulate human scroll to trigger lazy loading
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight / 2)")
                await asyncio.sleep(1)
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await asyncio.sleep(1)
                
                content = await page.content()
                return content
            except Exception as e:
                logger.error(f"GhostBrowser error for {url}: {e}")
                return ""

# Global helper
async def get_page_content(url: str, wait_for: Optional[str] = None) -> str:
    gb = GhostBrowser()
    return await gb.scrape_full_content(url, wait_for_selector=wait_for)
