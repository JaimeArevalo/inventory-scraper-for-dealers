import asyncio
import random
from core.playwright_setup import setup_browser_context
from utils.functions import goto_safely
from clients.gpt import GPTClient
from clients.mongo import MongoDBClient
from config import config
from utils.constants import DESKTOP_UAS

from playwright.async_api import async_playwright

class BaseScraper:
    def __init__(self, base_url: str, dealer_name: str, collection_name: str):
        self.base_url = base_url
        self.gpt_client = GPTClient(api_key=config.openai_api_key)
        self.mongo = MongoDBClient(config.mongo_uri, dealer_name, collection_name)

    async def get_page_urls(self, page):
        """Extract unique vehicle URLs from the page."""
        raise NotImplementedError("You must implement get_page_urls in the subclass")

    async def go_to_next_page(self, page):
        """Navigate to the next page if exists (must be implemented in subclass)."""
        raise NotImplementedError("You must implement go_to_next_page in the subclass")

    async def scrape_car_details(self, page, url: str):
        """Extract vehicle details from the individual vehicle page."""
        raise NotImplementedError("You must implement scrape_car_details in the subclass")

    async def scrape_car_details_with_retry(self, page, url: str, retries: int = 3):
        """Attempt to get details with retries in case of errors."""
        for attempt in range(1, retries + 1):
            try:
                return await self.scrape_car_details(page, url)
            except Exception as e:
                print(f"[Attempt {attempt}/{retries}] Error scraping {url}: {e}")
                await asyncio.sleep(2 * attempt)

        print(f"❌ Definitively failed: {url}")
        return None

    async def scrape_all_urls(self, page):
        """Iterate through all pages to get all vehicle URLs."""
        is_valid = await goto_safely(page, self.base_url, networkidle_ms=7000, max_retries=4)
        if not is_valid:
            print(f"⚠️ Page appears blocked or empty: {self.base_url}")

        all_urls = set()
        page_count = 0
        max_pages = 2 if config.debug_mode else float("inf")

        while True:
            car_urls = await self.get_page_urls(page)
            all_urls.update(car_urls)
            page_count += 1
            print(f"📄 Page {page_count}: {page.url} | Cars found: {len(car_urls)}")

            if page_count >= max_pages:
                break
            if not await self.go_to_next_page(page):
                break

        return list(all_urls)

    async def run(self):
        """Run the full scraping process."""
        self.mongo.ensure_vector_index()

        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True, args=[
                    "--disable-blink-features=AutomationControlled",
                    "--disable-dev-shm-usage",
                    "--no-sandbox",
                    "--no-first-run",
                    "--no-default-browser-check",
                    "--disable-gpu",
                    "--disable-software-rasterizer",
                    "--window-size=1366,768"
                ])
                
                # Rotate user-agent per session
                user_agent = random.choice(DESKTOP_UAS)
                print(f"Using User-Agent: {user_agent}")

                # Centralized context preparation
                context = await setup_browser_context(browser, user_agent)

                page = await context.new_page()

                all_urls = await self.scrape_all_urls(page)
                
                if len(all_urls) == 0:
                    print("⚠️ Something went wrong, no urls found")
                    return
                
                self.mongo.delete_removed_vehicles(all_urls)
                new_urls = self.mongo.filter_new_urls(all_urls)

                car_data = []
                car_texts = []
                failed_urls = []

                for url in new_urls:
                    result = await self.scrape_car_details_with_retry(page, url)
                    if result:
                        car_data.append(result)
                        car_texts.append(self.gpt_client.build_embedding_text(result))
                    else:
                        failed_urls.append(url)

                embeddings = self.gpt_client.generate_embeddings_for_texts(car_texts, max_tokens=8000)
                for car, emb in zip(car_data, embeddings):
                    car["embedding"] = emb

                self.mongo.insert_vehicles_in_batch(car_data)
                await browser.close()

                if failed_urls:
                    print(f"\n🔻 {len(failed_urls)} URLs failed. Check logs.")
        finally:
            self.mongo.close()
