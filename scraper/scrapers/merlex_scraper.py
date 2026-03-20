from playwright.async_api import TimeoutError

from core.base_scrapper import BaseScraper
from utils.functions import wait_like_a_human

class MerlexScraper(BaseScraper):
    def __init__(self):
        super().__init__(
            base_url="https://www.merlexautogroup.com/all-inventory/index.htm?start=0",
            dealer_name="merlex_auto_group",
            collection_name="inventory"
        )

    async def get_page_urls(self, page):
        for attempt in range(1, 5):
            try:
                await page.wait_for_selector(".vehicle-card-details-container h2 a", timeout=15000)
                break
            except TimeoutError:
                print(f"⏳ Attempt {attempt} failed: selector not found, retrying...")
                await wait_like_a_human(2, 4)
        else:
            print("⚠️  No vehicle elements found on the page after 3 retries")
            return []

        elements = await page.query_selector_all(".vehicle-card-details-container h2 a")
        urls = [await el.get_attribute("href") for el in elements]
        unique_urls = set(f"https://www.merlexautogroup.com{url}" for url in urls if url)
        return list(unique_urls)

    async def go_to_next_page(self, page):
        current_url = page.url
        selectors_to_try = [
            'a[aria-label="Go to next page"]',
            'a[title="Go to next page"]',
            '.pagination a[aria-label="Go to next page"]',
            '.pagination-controls a[aria-label="Go to next page"]'
        ]

        for selector in selectors_to_try:
            try:
                next_button = await page.wait_for_selector(selector, timeout=3000)
                if next_button:
                    is_disabled = await next_button.get_attribute("disabled")
                    classes = await next_button.get_attribute("class") or ""
                    if not is_disabled and "disabled" not in classes.lower():
                        await wait_like_a_human(1, 2)
                        await next_button.click()
                        await page.wait_for_function(
                            f"window.location.href !== '{current_url}'", timeout=10000
                        )
                        await page.wait_for_load_state("domcontentloaded")
                        await wait_like_a_human(2, 4)
                        return True
            except TimeoutError:
                continue
            except Exception:
                continue

        return False

    async def scrape_car_details(self, page, url: str):
        await page.goto(url)
        print(f"🔍 Fetching new details: {url}")
        await wait_like_a_human()

        data = {
            "url": url,
            "year": None,
            "make": None,
            "model": None,
            "exterior_color": None,
            "interior_color": None,
            "vin": None,
            "stock_number": None,
        }

        title_h1 = await page.query_selector("h1.vehicle-title")
        if title_h1:
            spans = await title_h1.query_selector_all("span")
            if len(spans) >= 2:
                first_part = (await spans[0].inner_text()).strip()
                second_part = (await spans[1].inner_text()).strip()
                parts = first_part.split()
                if len(parts) >= 3:
                    data["year"] = parts[1]
                    data["make"] = " ".join(parts[2:])
                    data["model"] = second_part

        detail_elements = await page.query_selector_all("dl dt")
        for dt in detail_elements:
            key_text = (await dt.inner_text()).strip().lower()
            dd = await dt.evaluate_handle("el => el.nextElementSibling")
            if not dd:
                continue
            spans = await dd.query_selector_all("span")
            value = None
            if spans:
                for span in reversed(spans):
                    value = (await span.inner_text()).strip()
                    if value:
                        break

            if not value:
                continue

            if "exterior color" in key_text:
                data["exterior_color"] = value
            elif "interior color" in key_text:
                data["interior_color"] = value
            elif "vin" in key_text:
                data["vin"] = value
            elif "stock number" in key_text:
                data["stock_number"] = value

        return data
