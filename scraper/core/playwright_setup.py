from playwright.async_api import Browser, BrowserContext

from typing import Any, Dict, Optional

INIT_SCRIPT = """
Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
window.chrome = { runtime: {} };
Object.defineProperty(navigator, 'languages', { get: () => ['en-US','en'] });
Object.defineProperty(navigator, 'platform', { get: () => 'Win32' });
const getParameter = WebGLRenderingContext.prototype.getParameter;
WebGLRenderingContext.prototype.getParameter = function(parameter){
    if (parameter === 37445) { return 'Intel Inc.'; }
    if (parameter === 37446) { return 'ANGLE (Intel, Intel(R) UHD Graphics, D3D11)'; }
    return getParameter.call(this, parameter);
};
"""

async def setup_browser_context(
    browser: Browser,
    user_agent: str,
    *,
    viewport: Optional[Dict[str, int]] = None,
    locale: str = "en-US",
    timezone_id: str = "America/Los_Angeles",
    device_scale_factor: float = 1.0,
    proxy: Optional[Dict[str, Any]] = None,
    extra_http_headers: Optional[Dict[str, str]] = None,
) -> BrowserContext:
    """
    Set up a new browser context with custom user agent and viewport.
    """
    # Provide sane defaults for viewport and headers    
    viewport = viewport or {"width": 1366, "height": 768}
    headers = extra_http_headers or {
        # Common headers between browsers
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Upgrade-Insecure-Requests": "1",
        "DNT": "1",
        # sec-ch consistent with UA Windows
        "sec-ch-ua": '"Chromium";v="126", "Not.A/Brand";v="24", "Google Chrome";v="126"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
    }

    context = await browser.new_context(
        user_agent=user_agent,
        viewport=viewport,
        java_script_enabled=True,
        locale=locale,
        timezone_id=timezone_id,
        device_scale_factor=device_scale_factor,
        proxy=proxy,
        extra_http_headers=headers,
    )
    await context.add_init_script(INIT_SCRIPT)
    return context