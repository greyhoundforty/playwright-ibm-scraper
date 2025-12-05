"""
Configuration settings for IBM Cloud pricing scraper.
"""

from pathlib import Path

# Scraper settings
SCRAPER_CONFIG = {
    # URL to scrape
    "url": "https://cloud.ibm.com/infrastructure/provision/vs",

    # Browser settings
    "headless": True,  # Set to False to see the browser in action
    "viewport": {"width": 1920, "height": 1080},

    # Timeouts (in milliseconds)
    "page_load_timeout": 60000,
    "click_timeout": 5000,
    "wait_between_actions": 2,  # seconds

    # Screenshot settings
    "screenshot_dir": "screenshots",
    "save_screenshots": True,
    "full_page_screenshot": True,

    # Pagination settings
    "items_per_page": 100,  # Maximum allowed by IBM Cloud
    "max_pages": None,  # None = scrape all pages, or set a limit

    # Filter settings
    "geography": "na",  # North America
    "region": "us-south",  # Dallas (default)
    "family": "all",  # All profiles (default)
}

# Geography and Region options
GEOGRAPHIES = {
    "na": "North America",
    # Add other geographies as needed
}

# North America regions
NA_REGIONS = {
    "us-south": "Dallas (us-south)",
    "ca-mon": "Montreal (ca-mon)",
    "ca-tor": "Toronto (ca-tor)",
    "us-east": "Washington DC (us-east)",
}

# Server family options
FAMILIES = {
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

# Excel output settings
EXCEL_CONFIG = {
    "output_file": "ibm_cloud_pricing.xlsx",
    "sheet_name": "Pricing",

    # Column order (columns not listed will appear at the end)
    "column_order": [
        "name",
        "family",
        "vcpu",
        "ram",
        "storage",
        "hourly_cost",
        "last_updated",
    ],

    # Formatting
    "freeze_header": True,
    "auto_adjust_width": True,
    "max_column_width": 50,

    # Header styling
    "header_bg_color": "366092",  # IBM Blue
    "header_font_color": "FFFFFF",
}

# Logging settings
LOGGING_CONFIG = {
    "level": "INFO",  # DEBUG, INFO, WARNING, ERROR
    "format": "%(asctime)s - %(levelname)s - %(message)s",
    "date_format": "%Y-%m-%d %H:%M:%S",
}

# Retry settings
RETRY_CONFIG = {
    "max_retries": 3,
    "retry_delay": 5,  # seconds
}

# Data extraction settings
EXTRACTION_CONFIG = {
    # CSS selectors or patterns to look for (will be tried in order)
    "pricing_tab_selectors": [
        'button:has-text("Pricing")',
        'a:has-text("Pricing")',
        '[role="tab"]:has-text("Pricing")',
        'text=Pricing',
    ],

    "family_dropdown_selectors": [
        'select[name*="family" i]',
        'select[id*="family" i]',
        'button:has-text("Family")',
        '[aria-label*="Family" i]',
    ],

    "items_per_page_selectors": [
        'select[name*="per" i]',
        'select[name*="page" i]',
        '[aria-label*="items per page" i]',
    ],

    "next_page_selectors": [
        'button[aria-label*="next" i]',
        'a[aria-label*="next" i]',
        '.pagination button:has-text("Next")',
        '[class*="next"]',
    ],
}

# Schedule settings (for weekly updates)
SCHEDULE_CONFIG = {
    "enabled": False,  # Enable for automated weekly runs
    "day_of_week": "monday",  # monday, tuesday, etc.
    "time": "09:00",  # 24-hour format
}
