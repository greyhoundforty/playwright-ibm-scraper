#!/usr/bin/env python3
"""
Multi-region scraper for IBM Cloud Virtual Server pricing.

This script scrapes pricing data for all North America regions and saves
each region's data to a separate Excel file.
"""

import asyncio
import logging
from scraper import scrape_all_regions

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def main():
    """Run the multi-region scraper."""

    # Define regions to scrape (all North America regions)
    regions = [
        "us-south",   # Dallas
        "ca-mon",     # Montreal
        "ca-tor",     # Toronto
        "us-east",    # Washington DC
    ]

    logger.info("=" * 80)
    logger.info("IBM Cloud Virtual Server Pricing - Multi-Region Scraper")
    logger.info("=" * 80)
    logger.info(f"Regions to scrape: {', '.join(regions)}")
    logger.info("")

    # Scrape all regions
    results = await scrape_all_regions(
        geography="na",
        regions=regions,
        family="all",
        headless=True  # Run in headless mode for efficiency
    )

    # Summary
    logger.info("")
    logger.info("=" * 80)
    logger.info("SCRAPING SUMMARY")
    logger.info("=" * 80)

    for region, data in results.items():
        status = f"✓ {len(data)} profiles" if data else "✗ Failed"
        logger.info(f"{region:15} : {status}")

    total_profiles = sum(len(data) for data in results.values())
    logger.info("")
    logger.info(f"Total profiles scraped: {total_profiles}")
    logger.info("")

    # Check for failures
    failed_regions = [region for region, data in results.items() if not data]
    if failed_regions:
        logger.warning(f"Failed regions: {', '.join(failed_regions)}")
        return 1

    logger.info("All regions scraped successfully!")
    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    exit(exit_code)
