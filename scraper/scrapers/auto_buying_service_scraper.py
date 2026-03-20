from core.base_scrapper import BaseScraper
from playwright.async_api import TimeoutError
from utils.functions import wait_like_a_human

class AutoBuyingServiceScraper(BaseScraper):
    def __init__(self):
        super().__init__(
            base_url="https://www.autobuyingservice.com/used-cars?ModelYear=&MakeID=&mpgTo=&New=&PriceTo=&Page=1&Preview=inventory-wide-sidebar-left&Size=25&SortBy=1&VehicleLocationID=&MinYear=&MaxYear=&PriceFrom=&MilesFrom=",
            dealer_name="auto_buying_service",
            collection_name="inventory"
        )

    async def get_page_urls(self, page):
        for attempt in range(1, 5):
            try:
                await page.wait_for_selector("a.button-inven.button3", timeout=10000)
                break
            except TimeoutError:
                print(f"⏳ Attempt {attempt} failed: selector not found, retrying...")
                await wait_like_a_human(2, 4)
        else:
            print("⚠️  No vehicle elements found on the page after 3 retries")
            return []

        elements = await page.query_selector_all("a.button-inven.button3")

        urls = []
        for element in elements:
            text = (await element.text_content() or "").strip().lower()
            href = await element.get_attribute("href")
            if href and "view detail" in text:
                urls.append(f"https://www.autobuyingservice.com{href}")

        return list(set(urls))
        
    async def go_to_next_page(self, page):
        try:
            pagination = await page.wait_for_selector("div.pagination_container", timeout=5000)
            next_button = await pagination.query_selector("li:not(.disabled) > a:has(i.fa-angle-right)")

            if not next_button:
                return False 

            await wait_like_a_human(1, 2)
            await next_button.click()
            await page.wait_for_load_state("domcontentloaded")
            await wait_like_a_human(1, 2)
            return True
        except TimeoutError:
            return False
        except Exception:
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

        h1 = await page.query_selector("div.row > h1")
        if h1:
            text = (await h1.inner_text()).strip()
            parts = text.split()
            if len(parts) >= 3:
                data["year"] = parts[0]
                data["make"] = parts[1]
                data["model"] = parts[2]

        tables = await page.query_selector_all("div.col-sm-4.over-view-table table")
        for table in tables:
            rows = await table.query_selector_all("tbody tr")
            for row in rows:
                tds = await row.query_selector_all("td")
                if len(tds) < 2:
                    continue
                key = (await tds[0].inner_text()).strip().replace(":", "").lower()
                value = (await tds[1].inner_text()).strip()

                if key == "vin":
                    data["vin"] = value
                elif key == "stock #":
                    data["stock_number"] = value
                elif key == "exterior":
                    data["exterior_color"] = value
                elif key == "interior":
                    data["interior_color"] = value

        return data
