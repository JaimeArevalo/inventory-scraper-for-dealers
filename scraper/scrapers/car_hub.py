from playwright.async_api import TimeoutError

from core.base_scrapper import BaseScraper
from utils.constants import KNOWN_BRANDS
from utils.functions import wait_like_a_human

class CarHubScraper(BaseScraper):
    def __init__(self):
        super().__init__(
            base_url="https://www.carhubonline.com/inventory/?page_no=1&pager=48",
            dealer_name="carhub",
            collection_name="inventory"
        )

    async def get_page_urls(self, page):
        try:
            await page.wait_for_selector(".item-vehicle .dws-listing-title a", timeout=10000)
        except TimeoutError:
            print("⚠️  No vehicle elements found on the page")
            return []

        elements = await page.query_selector_all(".item-vehicle .dws-listing-title a")
        urls = [await el.get_attribute("href") for el in elements]
        unique_urls = set(f"https://www.carhubonline.com{url}" for url in urls if url)
        return list(unique_urls)

    async def go_to_next_page(self, page):
        current_url = page.url
        selectors_to_try = [
            '.dws-listing-pagination a[aria-label="Next page"]',
            'nav[aria-label="Page navigation"] a[aria-label="Next page"]',
            'ul.pagination li a[aria-label="Next page"]',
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
            except Exception as e:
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
            title = (await title_h1.inner_text()).strip()
            parts = title.split()
            if len(parts) >= 3:
                data["year"] = parts[0]

                brand = None
                model_start_index = None
                for i in range(1, len(parts)):
                    possible_brand = " ".join(parts[1:i+1])
                    if possible_brand in KNOWN_BRANDS:
                        brand = possible_brand
                        model_start_index = i + 1
                        break
                if not brand:
                    # Fallback: assume single word brand
                    brand = parts[1]
                    model_start_index = 2

                model = " ".join(parts[model_start_index:])

                data["make"] = brand
                data["model"] = model

        # Extract specifications
        specifications = await page.query_selector_all(".dws-vehicle-fields div.dws-vehicle-fields-item")
        for spec in specifications:
            label_span = await spec.query_selector(".dws-vehicle-fields-label")
            value_span = await spec.query_selector(".dws-vehicle-fields-value")
            if not label_span or not value_span:
                continue
            label = (await label_span.inner_text()).strip().lower()
            value = (await value_span.inner_text()).strip()

            if not value:
                continue

            if label in {"stock no.", "stock", "stock number"}:
                data["stock_number"] = value
            elif label in {"vin"}:
                data["vin"] = value
            elif label in {"exterior color"}:
                data["exterior_color"] = value
            elif label in {"interior color"}:
                data["interior_color"] = value

        return data
