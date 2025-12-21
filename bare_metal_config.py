"""
Configuration for IBM Cloud VPC Bare Metal Server pricing scraper.
"""
from typing import TypedDict, List, Dict

class ScraperConfigDict(TypedDict):
    url: str
    headless: bool
    timeout: int
    page_wait: int

class ExcelConfigDict(TypedDict):
    output_file: str
    sheet_name: str
    column_order: List[str]
    header_color: str
    freeze_panes: bool

class LoggingConfigDict(TypedDict):
    level: str
    format: str

# Scraper configuration
SCRAPER_CONFIG: ScraperConfigDict = {
    'url': 'https://cloud.ibm.com/infrastructure/provision/bm',
    'headless': False,  # MUST be False - IBM Cloud blocks headless browsers on this page
    'timeout': 90000,   # 90 seconds for page load
    'page_wait': 5,     # Seconds to wait for dynamic content to render
}

# Excel output configuration
EXCEL_CONFIG: ExcelConfigDict = {
    'output_file': 'ibm_cloud_bare_metal_pricing.xlsx',
    'sheet_name': 'Bare Metal Servers',
    'column_order': [
        'profile_name',
        'family',
        'vcpus',
        'cores',
        'ram',
        'local_disk',
        'bandwidth',
        'hourly_cost',
        'region',
        'geography',
        'generation',
        'last_updated'
    ],
    'header_color': '366092',  # IBM Blue
    'freeze_panes': True,
}

# Logging configuration
LOGGING_CONFIG: LoggingConfigDict = {
    'level': 'INFO',
    'format': '%(asctime)s - %(levelname)s - %(message)s'
}

# Geographies and their regions
GEOGRAPHIES: Dict[str, str] = {
    "ap": "Asia Pacific",
    "na": "North America",
    "eu": "Europe",
    "sa": "South America",
}

# Regions per geography (will be discovered dynamically)
# This is a reference - actual regions will be scraped from the page
KNOWN_REGIONS: Dict[str, List[str]] = {
    "na": ["us-south", "ca-tor", "ca-mon", "us-east"],
    "eu": ["eu-de", "eu-gb", "eu-es"],
    "ap": ["jp-tok", "jp-osa", "au-syd"],
    "sa": ["br-sao"],
}

# Generation options
GENERATIONS: Dict[str, str] = {
    "all": "All generations",
    "gen2": "Gen2",
    "gen3": "Gen3",
}

# Family options
FAMILIES: Dict[str, str] = {
    "all": "All profiles",
    "balanced": "Balanced",
    "compute": "Compute",
    "memory": "Memory",
    "high-memory": "Ultra high memory",
    "very-high-memory": "Very high memory",
}
