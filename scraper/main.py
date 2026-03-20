import time
import asyncio

from scrapers.car_hub import CarHubScraper
from scrapers.amko_auto_scraper import AmkoAutoScraper
from scrapers.carget_motors_scraper import CargetMotorsScraper
from scrapers.global_auto_outlet_scraper import GlobalAutoOutletScraper
from scrapers.merlex_scraper import MerlexScraper
from scrapers.auto_buying_service_scraper import AutoBuyingServiceScraper

async def main():
    start_total = time.time()

    scrapers = [ 
        ("AutoBuyingServiceScraper", AutoBuyingServiceScraper),
        ("MerlexScraper", MerlexScraper),
        ("CargetMotorsScraper", CargetMotorsScraper),
        ("GlobalAutoOutletScraper", GlobalAutoOutletScraper),
        ("AmkoAutoScraper", AmkoAutoScraper),
        ("CarHubScraper", CarHubScraper)
    ]

    for name, scraper_class in scrapers:
        print(f"🔄 Starting {name}...")
        scraper = scraper_class()
        start_time = time.time()
        await scraper.run()
        end_time = time.time()
        print(f"✅ {name} completed in {end_time - start_time:.2f} seconds\n")

    end_total = time.time()
    print(f"🏁 Total execution time: {end_total - start_total:.2f} seconds") 


if __name__ == "__main__":
    asyncio.run(main())
