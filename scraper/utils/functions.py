import asyncio
import random
import re
from playwright.async_api import Page, TimeoutError as PWTimeout
from utils.constants import ENSURE_SELECTORS, STRONG_SELECTORS, STRONG_TEXT_REGEX

async def wait_like_a_human(min_seconds=1, max_seconds=2):
    """
    Waits for a random amount of time between min_seconds and max_seconds.
    """
    await asyncio.sleep(random.uniform(min_seconds, max_seconds))

async def validate_page_not_blocked(page: Page, min_length: int = 1200) -> bool:
    """
    Validate if the page is not empty or blocked by anti-bot systems.

    Args:
        page (Page): Playwright page instance.
        min_length (int): Minimum HTML length to consider it a valid page.

    Returns:
        bool: True if the page looks valid, False if likely blocked or empty.
    """
    content = await page.content()
    visible_text = (await page.evaluate("document.body?.innerText || ''")).lower()
    isFalse = False

    # Check for minimal HTML size (avoid blank pages)
    if len(content) < min_length:
        print("⚠️ Page content too short, possible blank page.")
        print("----- PAGE DEBUG START -----")
        print(content[:1200])
        print("----- PAGE DEBUG END -----")
        isFalse = True
        #return False

    strong_hits = []

    # Strong selectors
    for sel in STRONG_SELECTORS:
        try:
            if await page.locator(sel).count() > 0:
                strong_hits.append(f"selector:{sel}")
        except Exception:
            pass

    # Strong text
    for pat in STRONG_TEXT_REGEX:
        if re.search(pat, visible_text, re.I):
            strong_hits.append(f"text:{pat}")

    if strong_hits:
        print(f"⚠️ Detected strong anti-bot signals: {strong_hits}")
        return False

    return not isFalse


async def goto_safely(
    page: Page,
    url: str,
    *,
    wait_for: str = "domcontentloaded",
    networkidle_ms: int = 6000,
    max_retries: int = 2,
    min_len: int = 1200,
    block_assets: bool = False,
) -> bool:
    """
    Browse with retries/backoff and anti-bot validation. Returns True if the page is valid.
    """
    # Simlate human-like behavior
    await wait_like_a_human(0.8, 1.6)

    # In some sites, aborting images/media/fonts helps avoid triggering defenses and saves bandwidth
    unroute = None
    if block_assets:
        async def _route(route):
            if route.request.resource_type in {"image", "media", "font"}:
                return await route.abort()
            return await route.continue_()
        await page.context.route("**/*", _route)
        unroute = _route

    ENSURE_CSS = ", ".join(ENSURE_SELECTORS) if ENSURE_SELECTORS else None

    for attempt in range(1, max_retries + 1):
        try:
            await page.goto(url, wait_until=wait_for, timeout=45000)
            try:
                await page.wait_for_load_state("networkidle", timeout=networkidle_ms)
            except PWTimeout:
                pass

            if ENSURE_CSS:
                try:
                    await page.wait_for_selector(ENSURE_CSS, state="visible", timeout=10000)
                    print(f"✅ Found ensure selector")
                    if unroute:
                        await page.context.unroute("**/*", unroute)
                    return True
                except PWTimeout:
                    pass
                
            # micro scroll + idle
            await page.evaluate("window.scrollTo(0, document.body.scrollHeight * 0.25)")
            await wait_like_a_human(0.6, 1.1)

            is_page_valid = await validate_page_not_blocked(page, min_length=min_len)
            if is_page_valid:
                if unroute:
                    await page.context.unroute("**/*", unroute)
                return True

            # blocked → backoff and retry
            backoff = (1.5 ** attempt) + random.random()
            print(f"🔁 Blocked or invalid. Retry {attempt}/{max_retries} in {backoff:.1f}s")
            await asyncio.sleep(backoff)

        except Exception as e:
            backoff = (1.6 ** attempt) + random.random()
            print(f"⚠️ goto error [{attempt}/{max_retries}]: {e}. Retrying in {backoff:.1f}s")
            await asyncio.sleep(backoff)

    if unroute:
        await page.context.unroute("**/*", unroute)
    return False