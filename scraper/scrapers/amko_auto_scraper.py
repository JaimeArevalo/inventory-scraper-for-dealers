from typing import Optional
from playwright.async_api import TimeoutError

from core.base_scrapper import BaseScraper
from utils.constants import KNOWN_BRANDS
from utils.functions import wait_like_a_human

class AmkoAutoScraper(BaseScraper):
    def __init__(self):
        super().__init__(
            base_url="https://www.amkoauto.com/search/laurel-md/?cy=20601&p=1",
            dealer_name="amko_auto_temple_hills",
            collection_name="inventory"
        )

    async def get_page_urls(self, page):
        try:
            await page.wait_for_selector(".srp_vehicle_item_container .srp_vehicle_titlebar div h2 a", timeout=10000)
        except TimeoutError:
            print("⚠️  No vehicle elements found on the page")
            return []

        elements = await page.query_selector_all(".srp_vehicle_item_container .srp_vehicle_titlebar div h2 a")
        urls = [await el.get_attribute("href") for el in elements]
        unique_urls = set(f"https://www.amkoauto.com{url}" for url in urls if url)
        return list(unique_urls)

    async def go_to_next_page(self, page):
        current_url = page.url
        selectors_to_try = [
            '.search-pagination ul li.next a',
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

        title_h4 = await page.query_selector(".vehicle_details h4")
        if title_h4:
            title = (await title_h4.inner_text()).strip()
            parts = title.split()
            if len(parts) >= 3:
                data["year"] = parts[1]

                brand = None
                model_start_index = None
                for i in range(2, len(parts)):
                    possible_brand = " ".join(parts[2:i+1])
                    if possible_brand in KNOWN_BRANDS:
                        brand = possible_brand
                        model_start_index = i + 1
                        break
                if not brand:
                    # Fallback: assume single word brand
                    brand = parts[2]
                    model_start_index = 3

                model = " ".join(parts[model_start_index:])

                data["make"] = brand
                data["model"] = model

        table_rows = await page.query_selector_all("div.details-overview_table table tbody tr")
        trim_value: Optional[str] = None
        for row in table_rows:
            key_el = await row.query_selector("td.details-overview_title, td:first-child")
            val_el = await row.query_selector("td.details-overview_data, td:last-child")
            if not key_el or not val_el:
                continue
            key = (await key_el.inner_text()).strip().lower().rstrip(":")
            value = (await val_el.inner_text()).strip()

            if not value:
                continue

            if key == "trim":
                trim_value = value
            elif key in {"stock #", "stock", "stock number"}:
                data["stock_number"] = value
            elif key in {"vin"}:
                data["vin"] = value
            elif key in {"exterior color"}:
                data["exterior_color"] = value
            elif key in {"interior color"}:
                data["interior_color"] = value

            if trim_value:
                full_model = data["model"]
                # Remove trim text if it's at the end of the model string
                if full_model.endswith(trim_value):
                    model_only = full_model.replace(trim_value, "").strip()
                    data["model"] = model_only

        return data
