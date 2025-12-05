#!/usr/bin/env python3
"""
Multi-family scraper for IBM Cloud Virtual Server pricing.

This script scrapes pricing data for all server families in a specific region
and saves each family's data to a separate Excel file or sheet.
"""

import asyncio
import logging
from scraper import IBMCloudPricingScraper, save_to_excel

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def main():
    """Run the multi-family scraper."""

    # Configuration
    geography = "na"
    region = "us-south"  # Change this to scrape a different region

    # Define families to scrape
    families = {
        "all": "All profiles",
        "balanced": "Balanced",
        "compute": "Compute",
        "gpu": "GPU & Accelerated",
        "memory": "Memory",
        "storage-optimized": "Storage optimized",
        "high-memory": "Ultra high memory",
        "very-high-memory": "Very high memory",
        "flex": "Flex",
    }

    logger.info("=" * 80)
    logger.info("IBM Cloud Virtual Server Pricing - Multi-Family Scraper")
    logger.info("=" * 80)
    logger.info(f"Region: {region}")
    logger.info(f"Families to scrape: {len(families)}")
    logger.info("")

    results = {}

    for family_code, family_name in families.items():
        logger.info(f"Scraping family: {family_name} ({family_code})")

        scraper = IBMCloudPricingScraper(
            geography=geography,
            region=region,
            family=family_code,
            headless=True,  # Run in headless mode for efficiency
            screenshot_dir=f"screenshots/{region}/{family_code}"
        )

        try:
            data = await scraper.scrape()
            results[family_code] = data

            # Save to family-specific Excel file
            output_file = f"ibm_cloud_pricing_{region}_{family_code}.xlsx"
            save_to_excel(data, output_file)

            logger.info(f"✓ Scraped {len(data)} profiles for {family_name}")

        except Exception as e:
            logger.error(f"✗ Failed to scrape {family_name}: {e}")
            results[family_code] = []

        logger.info("")

    # Summary
    logger.info("=" * 80)
    logger.info("SCRAPING SUMMARY")
    logger.info("=" * 80)

    for family_code, data in results.items():
        family_name = families.get(family_code, family_code)
        status = f"✓ {len(data)} profiles" if data else "✗ Failed"
        logger.info(f"{family_name:25} : {status}")

    total_profiles = sum(len(data) for data in results.values())
    logger.info("")
    logger.info(f"Total profiles scraped: {total_profiles}")
    logger.info("")

    # Check for failures
    failed_families = [families.get(fam, fam) for fam, data in results.items() if not data]
    if failed_families:
        logger.warning(f"Failed families: {', '.join(failed_families)}")
        return 1

    logger.info("All families scraped successfully!")
    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    exit(exit_code)
