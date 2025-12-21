# IBM Cloud Pricing Scraper

Automated web scraper using Playwright to extract IBM Cloud pricing and specifications with Excel export functionality for weekly price tracking.

## Overview

This project scrapes pricing data from IBM Cloud for:

1. **VPC Virtual Server Instances** - 194+ profiles with OS pricing and storage options
2. **Kubernetes/OpenShift Worker Nodes** - 62 unique flavors across 5 use case categories
3. **Interactive Pricing Calculator** - Excel workbook for sizing VPC, IKS, and ROKS deployments

## Quick Start

### Installation

```bash
# Install dependencies
mise run uv:reqs

# Install Playwright browsers
playwright install chromium
```

### Basic Usage

```bash
# VPC Virtual Server pricing (all regions/families)
python scraper.py

# Kubernetes worker nodes (all use cases, deduplicated)
python scrape_all_k8s_use_cases.py

# Generate pricing calculator workbook
python create_pricing_calculator.py
```

### Headless Mode Control

```bash
# Run headless (browser hidden) - for recording/automation
HEADLESS=true python scraper.py
HEADLESS=true python scrape_all_k8s_use_cases.py

# Run with browser visible - for debugging
HEADLESS=false python scraper.py
python k8s_scraper.py gpu --no-headless

# CLI flag takes priority over environment variable
python k8s_scraper.py --headless
```

**Priority**: CLI flag > Environment variable > Config file

**Accepted values**: `true/1/yes` or `false/0/no` (case-insensitive)

## Features

### VPC Virtual Server Scraper

- **194+ server profiles** across multiple families (Balanced, Compute, Memory, GPU, Storage, Flex)
- **Multi-region support** (us-south, ca-mon, ca-tor, us-east)
- **Operating system pricing** with tiered vCPU-based costs (RHEL, SUSE, Windows, etc.)
- **Storage profiles** (Boot volume options)
- **Multi-sheet Excel export** (Profile Family, Operating Systems, Storage)
- **Pagination handling** for large datasets
- **Screenshot capture** for audit/verification

**Detailed documentation**: See VPC scraper section in [CLAUDE.md](CLAUDE.md)

### Kubernetes/OpenShift Scraper

- **62 unique worker node flavors** from 5 use case categories
- **Use cases**: Balanced, Additional storage, GPU, RAM intensive, Data intensive
- **Deduplication** with use case tracking (e.g., "Balanced, RAM intensive")
- **Auto-detection** of 8 worker node families (bx2, bx3d, cx3d, mx3d, ox2, gx3, etc.)
- **Adaptive dropdown selection** that works regardless of page state

**Detailed documentation**: See [K8S_README.md](K8S_README.md) and [QUICK_START.md](.prompt-extraction/QUICK_START.md)

### Pricing Calculator

Interactive Excel workbook for sizing IBM Cloud deployments:

- **VPC Calculator**: Select profile + OS, specify quantity → auto-calculate costs
- **IKS Calculator**: Base worker pool + 5 additional pools, min 1 node/zone
- **ROKS Calculator**: Same as IKS but enforces min 2 nodes/zone (OpenShift requirement)
- **Auto-pricing**: INDEX-MATCH formulas pull pricing from data sheets
- **Monthly estimates**: Automatic calculation (730 hours)

**Detailed documentation**: See [CALCULATOR_GUIDE.md](CALCULATOR_GUIDE.md)

## Output Files

| File | Description | Sheets/Content |
|------|-------------|----------------|
| `ibm_cloud_pricing.xlsx` | VPC pricing data | Profile Family, Operating Systems, Storage |
| `ibm_cloud_k8s_all_use_cases.xlsx` | K8s worker nodes | 62 unique flavors with use case tracking |
| `ibm_cloud_pricing_calculator.xlsx` | Interactive calculator | VPC, IKS, ROKS calculators + 3 data sheets |

## Project Structure

```
playwright-ibm-scraper/
├── scraper.py                        # VPC Virtual Server scraper
├── k8s_scraper.py                    # Single K8s use case scraper
├── scrape_all_k8s_use_cases.py      # All K8s use cases with dedup
├── create_pricing_calculator.py     # Calculator generator
├── config.py                         # VPC scraper configuration
├── k8s_config.py                     # K8s scraper configuration
├── requirements.txt                  # Python dependencies
├── mise.toml                         # Mise task automation
├── README.md                         # This file
├── CLAUDE.md                         # Development notes
├── K8S_README.md                     # K8s scraper documentation
├── CALCULATOR_GUIDE.md               # Calculator usage guide
├── .prompt-extraction/               # Session summaries
│   ├── k8s-scraper-summary.md       # Technical implementation details
│   └── QUICK_START.md               # Quick reference guide
└── screenshots/                      # Audit screenshots
```

## Advanced Usage

### VPC Multi-Region Scraping

```bash
# Single region with specific family
python scraper.py us-south balanced

# All North America regions
python scrape_all_regions.py

# All families for a region
python scrape_all_families.py
```

### Kubernetes Use Case Filtering

```bash
# Default (Balanced only)
python k8s_scraper.py

# Specific use case
python k8s_scraper.py additional-storage
python k8s_scraper.py gpu
python k8s_scraper.py ram-intensive

# All use cases with deduplication (recommended)
python scrape_all_k8s_use_cases.py
```

### Updating Pricing Calculator

```bash
# 1. Update VPC pricing
python scraper.py

# 2. Update K8s pricing
python scrape_all_k8s_use_cases.py

# 3. Regenerate calculator with latest data
python create_pricing_calculator.py
```

## Scheduling (Weekly Updates)

### macOS Launchd

Create `~/Library/LaunchAgents/com.ibm.pricing.scraper.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.ibm.pricing.scraper</string>
    <key>ProgramArguments</key>
    <array>
        <string>/path/to/.venv/bin/python</string>
        <string>/path/to/scrape_all_k8s_use_cases.py</string>
    </array>
    <key>WorkingDirectory</key>
    <string>/path/to/playwright-ibm-scraper</string>
    <key>EnvironmentVariables</key>
    <dict>
        <key>HEADLESS</key>
        <string>true</string>
    </dict>
    <key>StartCalendarInterval</key>
    <dict>
        <key>Weekday</key>
        <integer>1</integer> <!-- Monday -->
        <key>Hour</key>
        <integer>9</integer>
    </dict>
</dict>
</plist>
```

Load the job:
```bash
launchctl load ~/Library/LaunchAgents/com.ibm.pricing.scraper.plist
```

### Cron

```bash
# Run every Monday at 9:00 AM
0 9 * * 1 cd /path/to/playwright-ibm-scraper && HEADLESS=true /path/to/.venv/bin/python scraper.py
0 9 * * 1 cd /path/to/playwright-ibm-scraper && HEADLESS=true /path/to/.venv/bin/python scrape_all_k8s_use_cases.py
```

## Troubleshooting

### Browser Not Found

```bash
playwright install chromium
```

### Timeout Errors

1. Increase timeout in `config.py` or `k8s_config.py`
2. Check internet connection
3. Run with `HEADLESS=false` or `--no-headless` to observe

### Selectors Not Found

1. Check screenshots in `screenshots/` directory
2. IBM Cloud UI may have changed - update selectors in config files
3. Run with browser visible to inspect page structure

### Type Checking Errors

```bash
# Run type checker
uvx ty check

# All TypedDict definitions are in config files
# Optional parameters properly annotated
```

## Configuration

### VPC Scraper (`config.py`)

```python
SCRAPER_CONFIG = {
    'headless': False,
    'timeout': 90000,
    'page_wait': 5,
}
```

### K8s Scraper (`k8s_config.py`)

```python
SCRAPER_CONFIG = {
    'url': 'https://cloud.ibm.com/containers/cluster-management/catalog/pricing',
    'headless': False,
    'timeout': 90000,
    'page_wait': 5,
}
```

## Future State

The following features are planned for future releases:

### 1. VPC Bare Metal Server Pricing

- Scrape bare metal server profiles and pricing
- Support for different processor types (Intel, AMD)
- Include NVIDIA GPU configurations
- Handle tiered pricing for different term lengths

**Status**: Not started

### 2. VPC Block and File Storage Profiles

- Scrape VPC Block Storage tier pricing (IOPS/GB, capacity tiers)
- File Storage profiles and pricing (size-based, IOPS tiers)
- Snapshot pricing and data transfer costs
- Integration into pricing calculator

**Status**: Not started

### 3. ROKS Advanced Pricing

- OpenShift Container Platform (OCP) licensing costs
- RHEL AI worker node pricing
- Support for different OCP versions
- Add-on services pricing (monitoring, logging, etc.)
- Integration into ROKS calculator sheet

**Status**: Not started

See [GitHub Issues](https://github.com/YOUR_REPO/issues) for tracking and discussion.

## Contributing

This is an internal tool for tracking IBM Cloud pricing. For issues or enhancements, see the Future State section above or check existing GitHub issues.

## License

This tool is for personal/internal use for tracking IBM Cloud pricing.
