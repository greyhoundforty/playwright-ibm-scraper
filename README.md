# IBM Cloud Virtual Server Pricing Scraper

Automated web scraper using Playwright to extract IBM Cloud virtual server pricing and specifications, with Excel export functionality for weekly price tracking.

## Features

- **Automated Navigation**: Navigates to IBM Cloud provisioning page and interacts with pricing interface
- **Pagination Handling**: Automatically handles pagination to scrape all 194+ profiles (2+ pages at 100 items each)
- **Screenshot Capture**: Saves screenshots of each page for audit/reference
- **Excel Export**: Exports data to formatted Excel file with:
  - Profile name, family, vCPU, RAM, storage
  - Hourly cost
  - Last updated timestamp
  - Professional formatting (frozen headers, auto-sized columns)
- **Configurable**: Easy configuration via `config.py`
- **Robust**: Handles timeouts, retries, and errors gracefully

## Prerequisites

- Python 3.12 (already configured in `mise.toml`)
- `mise` or `uv` for dependency management

## Installation

### 1. Install Python Dependencies

Using the mise task:
```bash
mise run uv:reqs
```

Or manually with uv:
```bash
uv pip install -r requirements.txt
```

### 2. Install Playwright Browsers

After installing Python dependencies, install the Chromium browser:
```bash
playwright install chromium
```

Or install all browsers:
```bash
playwright install
```

## Usage

### Basic Usage

Run the scraper:
```bash
python scraper.py
```

This will:
1. Open the IBM Cloud provisioning page
2. Navigate to the Pricing tab
3. Select "All Profiles"
4. Set items per page to 100
5. Scrape all pages
6. Save screenshots to `screenshots/` directory
7. Export data to `ibm_cloud_pricing.xlsx`

### First Run (Development Mode)

For the first run, it's recommended to run with the browser visible to see what's happening:

```python
# Edit scraper.py, line 288:
scraper = IBMCloudPricingScraper(
    headless=False,  # Browser will be visible
    screenshot_dir="screenshots"
)
```

### Configuration

Edit `config.py` to customize:

```python
SCRAPER_CONFIG = {
    "headless": True,  # Set to False to see browser
    "items_per_page": 100,
    "region": None,  # Set to specific region if needed
    "architecture": None,  # Set to specific architecture if needed
}

EXCEL_CONFIG = {
    "output_file": "ibm_cloud_pricing.xlsx",
    # ... other settings
}
```

### Running on a Schedule (Weekly Updates)

#### Option 1: macOS Launchd

Create a launchd plist file at `~/Library/LaunchAgents/com.ibm.pricing.scraper.plist`:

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
        <string>/path/to/scraper.py</string>
    </array>
    <key>WorkingDirectory</key>
    <string>/path/to/playwright-ibm-scraper</string>
    <key>StartCalendarInterval</key>
    <dict>
        <key>Weekday</key>
        <integer>1</integer> <!-- Monday -->
        <key>Hour</key>
        <integer>9</integer>
        <key>Minute</key>
        <integer>0</integer>
    </dict>
    <key>StandardOutPath</key>
    <string>/path/to/logs/scraper.log</string>
    <key>StandardErrorPath</key>
    <string>/path/to/logs/scraper_error.log</string>
</dict>
</plist>
```

Load the job:
```bash
launchctl load ~/Library/LaunchAgents/com.ibm.pricing.scraper.plist
```

#### Option 2: Cron

Add to crontab (`crontab -e`):
```bash
# Run every Monday at 9:00 AM
0 9 * * 1 cd /path/to/playwright-ibm-scraper && /path/to/.venv/bin/python scraper.py
```

## Project Structure

```
playwright-ibm-scraper/
├── scraper.py           # Main scraper script
├── config.py            # Configuration settings
├── requirements.txt     # Python dependencies
├── mise.toml            # Mise configuration
├── README.md            # This file
├── CLAUDE.md            # Development notes
├── screenshots/         # Screenshots directory (created on first run)
└── ibm_cloud_pricing.xlsx  # Output Excel file (created after scrape)
```

## Output Format

The Excel file (`ibm_cloud_pricing.xlsx`) contains:

| Column | Description |
|--------|-------------|
| name | Profile name |
| family | Server family |
| vcpu | Virtual CPU count |
| ram | RAM amount |
| storage | Storage information |
| hourly_cost | Hourly pricing |
| last_updated | Timestamp of data extraction |

## Troubleshooting

### Browser Not Found

If you get a "browser not found" error:
```bash
playwright install chromium
```

### Timeout Errors

If the page takes too long to load:
1. Edit `config.py` and increase `page_load_timeout`
2. Check your internet connection
3. Try running with `headless=False` to see what's happening

### Selectors Not Found

If the scraper can't find elements on the page:
1. Run with `headless=False` to see the page
2. Check the screenshots in `screenshots/` directory
3. The IBM Cloud UI may have changed - you may need to update selectors in `config.py` or `scraper.py`

### No Data Extracted

If the scraper runs but extracts no data:
1. Check screenshots to see what the page looks like
2. The page structure may have changed - update the `_extract_page_data` method in `scraper.py`
3. Run with `headless=False` and watch what happens

## Customization

### Adjusting Data Extraction

The `_extract_page_data` method in `scraper.py` (around line 179) contains the JavaScript that extracts data from the page. You may need to adjust the CSS selectors based on the actual page structure:

```python
async def _extract_page_data(self, page: Page) -> List[Dict[str, Any]]:
    data = await page.evaluate("""
        () => {
            // Adjust these selectors based on actual page structure
            const rows = document.querySelectorAll('YOUR_SELECTOR_HERE');
            // ...
        }
    """)
```

### Adding More Fields

To extract additional fields:
1. Add extraction logic in `_extract_page_data`
2. Update `column_order` in `config.py`
3. The Excel export will automatically include new fields

## Tips

1. **First Run**: Always run with `headless=False` the first time to verify it works
2. **Screenshots**: Check the `screenshots/` directory if something goes wrong
3. **Logging**: The script logs all actions - check console output for issues
4. **Page Changes**: IBM may update their UI - be prepared to adjust selectors
5. **Rate Limiting**: Add delays between requests if needed (adjust `wait_between_actions` in config)

## Weekly Workflow

1. Script runs automatically (via cron/launchd)
2. Navigates to IBM Cloud pricing page
3. Extracts all 194+ profiles
4. Updates `ibm_cloud_pricing.xlsx`
5. Check the file for updated prices
6. Review screenshots if needed for verification

## Support

If you encounter issues:
1. Check the screenshots in `screenshots/` directory
2. Review error messages in console output
3. Run with `headless=False` to see browser behavior
4. Check if IBM Cloud UI has changed

## License

This tool is for personal/internal use for tracking IBM Cloud pricing.
