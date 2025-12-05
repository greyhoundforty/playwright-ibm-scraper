# Development Notes

## 2025-12-05 - Added Multi-Sheet Excel Export

### Overview
Enhanced scraper to separate pricing data into three distinct Excel sheets: Profile Family, Additional Charges, and Storage (Boot Volume).

### Problem
User requested separation of scraped data into different categories:
1. **Profile Family**: Main server profile pricing (cx2-2x4, bx2-4x16, etc.)
2. **Additional Charges**: Extra charges and fees
3. **Storage**: Boot volume and storage options

Previously, all items were mixed together in a single sheet, making analysis difficult.

### Solution

#### 1. Updated Data Extraction (lines 255-464)
**Section Detection:**
- Scans page for section headers: "Profile family", "Additional charges", "Boot volume"
- Checks previous siblings and parent elements of each table
- Categorizes tables based on nearby headers

**Smart Categorization:**
- Each table row assigned to: `profiles`, `additional`, or `storage`
- Added `description` field for longer text (useful for additional charges)
- Returns dictionary: `{ profiles: [], additional: [], storage: [] }`

**Debug Logging:**
- Logs sections found on page
- Shows which section each table belongs to
- Tracks items added to each category

#### 2. Updated scrape() Method (lines 62-161)
**Changed return type:**
- Old: `List[Dict[str, Any]]` (flat list)
- New: `Dict[str, List[Dict[str, Any]]]` (categorized dictionary)

**Updated pagination:**
- Extends three separate lists: `all_profiles`, `all_additional`, `all_storage`
- Logs counts for each category per page
- Returns complete categorized dataset

#### 3. Updated save_to_excel() Function (lines 573-671)
**Multi-sheet creation:**
- Sheet 1: "Profile Family" - name, family, vcpu, ram, storage, hourly_cost
- Sheet 2: "Additional Charges" - name, description, hourly_cost
- Sheet 3: "Storage" - name, storage, description, hourly_cost

**Column ordering:**
- Each sheet has optimized column order for its data type
- Excludes `raw_data` column (debug info)
- All sheets include `last_updated` timestamp

**Consistent formatting:**
- IBM Blue headers (#366092) on all sheets
- Frozen header rows for scrolling
- Auto-adjusted column widths (max 50 chars)
- Center-aligned headers

#### 4. Updated Helper Functions
**main() function (lines 674-719):**
- Calculates total items across all three categories
- Updated success logging

**scrape_all_regions() function (lines 722-774):**
- Updated to handle new dictionary return type
- Logs total items per region
- Proper empty data structure on failure

### Changes Summary
- `scraper.py:62-161`: Modified `scrape()` to return categorized dictionary
- `scraper.py:255-464`: Rewrote `_extract_page_data()` with section detection
- `scraper.py:573-671`: Rewrote `save_to_excel()` to create three sheets
- `scraper.py:674-719`: Updated `main()` for new data structure
- `scraper.py:722-774`: Updated `scrape_all_regions()` for new data structure

### Excel Output Format

**Sheet 1: Profile Family**
```
name | family | vcpu | ram | storage | hourly_cost | last_updated
cx2-2x4 | Balanced | 2 | 4 GB | 100 GB | $0.053 | 2025-12-05 17:30:00
```

**Sheet 2: Additional Charges**
```
name | description | hourly_cost | last_updated
Monitoring | Cloud monitoring service | $0.01 | 2025-12-05 17:30:00
```

**Sheet 3: Storage**
```
name | storage | description | hourly_cost | last_updated
Boot Volume | 100 GB | SAN storage | $0.002 | 2025-12-05 17:30:00
```

### Testing
Run scraper and verify:
- Three sheets created in Excel file
- Profile data in "Profile Family" sheet
- Additional charges in "Additional Charges" sheet
- Boot volume items in "Storage" sheet
- All sheets have IBM Blue headers and proper formatting
- Debug logs show sections detected and items categorized correctly

---

## 2025-12-05 - Fixed Data Extraction and Pagination Bugs

### Problem
User reported scraper only extracted one row (boot volume pricing) and failed to navigate to page 2, despite screenshot showing page 1 correctly.

### Root Causes

**Bug 1: Pagination Parsing Error (lines 355-420)**
- Old regex matched "12 of 2" from pagination text "1-12 of 2 pages"
- Incorrectly set `current_page = 12, total_pages = 2`
- Since `12 < 2 = False`, scraper thought there was no next page
- Stopped after page 1

**Bug 2: Data Extraction Issues (lines 237-353)**
- Early break when finding first table with data
- No debugging to see what tables/rows were found
- Header rows not explicitly filtered out
- Difficult to diagnose extraction problems

### Solutions

**Fix 1: Pagination Parsing**
- Changed to parse "1-100 of 194 items" format (more common in IBM Cloud)
- Extracts: `start_item (1)`, `end_item (100)`, `total_items (194)`
- Calculates: `has_next = end_item < total_items` (100 < 194 = True ✓)
- Fallback: "Page 1 of 2" format still supported
- Uses `[-–]` pattern to handle different dash characters

**Fix 2: Data Extraction Debugging**
- Added extensive console logging:
  - Tables found on page
  - Rows per table
  - Cells per row (first 3 shown)
  - Profile names as they're added/skipped
- Returns debug info: `{ tablesFound, rowsPerTable, totalRowsProcessed }`
- Removed early break - now processes ALL tables
- Explicitly filters header rows (skips "Profile", "Name", "Server")
- Logs warning if no profiles extracted

### Changes Summary
- `scraper.py:237-353`: Enhanced `_extract_page_data()` with debugging and improved filtering
- `scraper.py:355-420`: Fixed `_has_next_page()` to properly parse items format

### Testing
User should run scraper and check logs for:
- Debug info showing tables/rows found
- Pagination parsing showing correct item ranges
- Multiple pages being processed
- All profiles extracted to Excel

---

## 2025-12-05 - Added Jujutsu (jj) VCS Tasks

### Changes
Added 11 mise tasks to `mise.toml` for common jj VCS operations, designed to help transition from git:

**Status & Inspection:**
- `mise run jj:status` (alias: `jjs`) - Show working copy status (like `git status`)
- `mise run jj:log` (alias: `jjl`) - Show commit history (like `git log`)
- `mise run jj:diff` (alias: `jjd`) - Show changes in working copy (like `git diff`)
- `mise run jj:show` (alias: `jjsh`) - Show changes in current revision (like `git show`)

**Creating Changes:**
- `mise run jj:new` (alias: `jjn`) - Create a new change and start working on it
- `mise run jj:describe` (alias: `jjdesc`) - Edit description of current change (like `git commit -m`)
- `mise run jj:squash` (alias: `jjsq`) - Squash current change into parent (like `git commit --amend`)

**Undoing/Restoring:**
- `mise run jj:undo` (alias: `jju`) - Undo the last operation (safer than `git reset`)
- `mise run jj:abandon` (alias: `jja`) - Abandon current change, keeping files (like `git reset --soft`)
- `mise run jj:restore` (alias: `jjr`) - Restore files from a revision (like `git checkout -- <file>`)

All tasks include aliases for quick access (e.g., `mise jjs` for status).

---

## 2025-12-05 04:14 - Initial Implementation

### Overview
Created IBM Cloud Virtual Server pricing scraper using Playwright to automate data extraction and Excel export for weekly price tracking.

### Components Created

#### 1. `scraper.py` - Main Scraper Implementation
- **Class: `IBMCloudPricingScraper`**
  - Initializes Playwright browser (Chromium) with configurable headless mode
  - Navigates to IBM Cloud provisioning page: https://cloud.ibm.com/infrastructure/provision/vs
  - Handles interaction with pricing interface (clicking tabs, selecting dropdowns)
  - Implements pagination to scrape all 194+ profiles across multiple pages (100 items per page max)
  - Takes full-page screenshots of each page for audit/verification
  - Extracts pricing and specification data using JavaScript evaluation

- **Key Methods:**
  - `scrape()`: Main orchestration method that handles entire scraping workflow
  - `_click_pricing_tab()`: Navigates to Pricing tab using multiple selector strategies
  - `_select_all_profiles()`: Selects "All Profiles" from Family dropdown
  - `_set_items_per_page()`: Sets pagination to 100 items per page
  - `_extract_page_data()`: Extracts profile data (name, family, vCPU, RAM, storage, hourly cost) from page using JavaScript
  - `_has_next_page()` / `_go_to_next_page()`: Handles pagination navigation

- **Function: `save_to_excel()`**
  - Converts scraped data to pandas DataFrame
  - Adds last_updated timestamp to each record
  - Exports to Excel with professional formatting:
    - Frozen header row
    - IBM Blue header background (#366092)
    - Auto-adjusted column widths
    - Proper alignment
  - Uses openpyxl for advanced Excel formatting

- **Function: `main()`**
  - Entry point that orchestrates scraping and Excel export
  - Includes error handling and logging

#### 2. `config.py` - Configuration Management
- **SCRAPER_CONFIG**: Browser settings, timeouts, pagination, filters
- **EXCEL_CONFIG**: Output file settings, column order, formatting preferences
- **LOGGING_CONFIG**: Logging level and format
- **RETRY_CONFIG**: Retry logic for resilience
- **EXTRACTION_CONFIG**: CSS selectors for page elements (allows easy updates if UI changes)
- **SCHEDULE_CONFIG**: Settings for automated weekly runs

#### 3. `requirements.txt` - Dependencies
- `playwright==1.48.0`: Browser automation framework
- `openpyxl==3.1.5`: Excel file manipulation with formatting
- `pandas==2.2.3`: Data manipulation and Excel export
- `python-dateutil==2.9.0`: Date/time utilities

#### 4. `README.md` - Documentation
- Comprehensive setup and usage instructions
- Installation steps for dependencies and Playwright browsers
- Configuration guide
- Scheduling options for weekly runs (launchd for macOS, cron for Linux)
- Troubleshooting guide
- Tips for customization and maintenance

### Technical Approach

#### Pagination Strategy
- IBM Cloud shows max 100 items per page, with 194+ total profiles
- Scraper sets items per page to 100, then:
  1. Extracts data from page 1 (profiles 1-100)
  2. Clicks "Next" button
  3. Extracts data from page 2 (profiles 101-194+)
  4. Continues until no "Next" button is available
- Takes screenshot of each page for verification

#### Data Extraction
- Uses JavaScript evaluation (`page.evaluate()`) to extract data from DOM
- Searches for table rows or list items containing profile information
- Extracts: name, vCPU, RAM, hourly cost, family, storage
- Flexible CSS selectors handle various HTML structures

#### Error Handling
- Multiple selector strategies for UI elements (tries various selectors)
- Timeout handling with configurable limits
- Screenshots saved on errors for debugging
- Comprehensive logging at each step
- Graceful fallbacks when optional elements aren't found

#### Excel Output
- Pandas DataFrame for data manipulation
- openpyxl for advanced formatting:
  - Header row: IBM Blue background, white text, bold font
  - Frozen header for scrolling
  - Auto-adjusted column widths (max 50 chars)
  - Timestamp column for tracking update time

### Usage Pattern
1. Run manually: `python scraper.py`
2. Or schedule weekly via cron/launchd
3. Output: `ibm_cloud_pricing.xlsx` with all profile data
4. Screenshots saved to `screenshots/` directory

### Future Enhancements
- Add retry logic for network failures
- Implement comparison with previous week's pricing
- Add email notifications for significant price changes
- Support for multiple regions/architectures in single run
- Historical price tracking (append to existing Excel sheets)

### Notes
- Scraper runs with `headless=False` by default for first-time verification
- Set to `headless=True` for automated/production runs
- Page structure may change - selectors in `config.py` and `scraper.py` may need updates
- Screenshots provide audit trail and help debug selector issues

---

## 2025-12-05 04:32 - Fixed Timeout Issue

### Problem
Initial test run encountered `TimeoutError` with 60-second timeout exceeded:
```
playwright._impl._errors.TimeoutError: Page.goto: Timeout 60000ms exceeded.
Call log:
navigating to "https://cloud.ibm.com/infrastructure/provision/vs", waiting until "networkidle"
```

Error screenshot showed the page actually loaded correctly, indicating the timeout was due to waiting strategy rather than actual loading failure.

### Root Cause
The `wait_until="networkidle"` parameter waits for network activity to cease completely. IBM Cloud's page has continuous background network activity (likely analytics, polling, or real-time updates) that prevents the "networkidle" state from ever being reached.

### Solution
Changed wait strategy in `scraper.py`:
1. **Line 71**: Changed `wait_until="networkidle"` to `wait_until="load"`
   - "load" waits only for the initial page load (DOM + resources), not for all network activity to stop
   - More reliable for modern SPAs with continuous background activity

2. **Line 76**: Increased initial wait from 3 to 5 seconds
   - Gives more time for dynamic content to render after initial load

3. **Lines 155-157**: Improved `_click_pricing_tab()` method
   - Increased timeout from 5s to 10s for finding Pricing tab
   - Added 3-second wait after clicking to ensure pricing content loads

4. **Lines 78-80**: Removed duplicate wait after clicking pricing tab
   - Wait is now handled inside `_click_pricing_tab()` method

### Changes Summary
- `scraper.py:71`: `wait_until="networkidle"` → `wait_until="load"`
- `scraper.py:76`: `asyncio.sleep(3)` → `asyncio.sleep(5)`
- `scraper.py:155`: `timeout=5000` → `timeout=10000`
- `scraper.py:157`: Added `await asyncio.sleep(3)` after clicking Pricing tab
- `scraper.py:82`: Removed duplicate `await asyncio.sleep(2)`

### Testing Notes
- User confirmed error screenshot showed page loaded correctly
- Fix addresses timing issue, not loading failure
- More robust wait strategy should handle IBM Cloud's continuous network activity

---

## 2025-12-05 04:45 - Fixed Pagination and Data Extraction

### Problem
After fixing the initial timeout issue, the scraper failed to find the "next" button for pagination. User provided screenshot showing pagination controls are located at the bottom of the table (highlighted in red square showing "1-12 of 2 pages" with arrow navigation).

### Root Cause
1. **Pagination controls not visible**: The pagination controls (items per page selector, page navigation, next/previous arrows) are at the bottom of the page. The scraper wasn't scrolling down to make them visible before attempting to interact with them.

2. **Insufficient selectors**: The original selectors weren't comprehensive enough to handle IBM Cloud's specific pagination UI implementation.

3. **Generic data extraction**: The original data extraction logic used generic selectors that didn't match the actual table structure on the IBM Cloud pricing page.

### Solution

#### 1. Enhanced `_set_items_per_page()` (lines 191-216)
- **Added scrolling**: Scroll to bottom of page before looking for items-per-page selector
- **More selectors**: Added `pageSize`, `pagination` class patterns
- **Better logging**: Added debug logging to see which selectors fail
- **Wait after change**: Added 2-second wait after changing page size to let content reload

#### 2. Improved `_has_next_page()` (lines 262-335)
- **Scroll to bottom**: Ensures pagination controls are visible
- **Smart pagination detection**: Parses text like "1-12 of 2 pages" to determine if more pages exist
  - Uses regex to extract current page and total pages
  - Returns `True` if current < total
- **Multiple fallback strategies**:
  1. Parse pagination info text
  2. Look for enabled next button (multiple selectors)
  3. Look for page number buttons (like "2", "3")
- **Better visibility checks**: Checks both `is_disabled()` and `is_visible()` before returning true

#### 3. Enhanced `_go_to_next_page()` (lines 337-401)
- **Scroll to bottom**: Makes pagination controls visible
- **Three navigation strategies**:
  1. **Arrow button**: Try various selectors for next arrow button
  2. **Page number**: Try clicking page "2" button directly
  3. **SVG/Icon**: Try finding and clicking arrow SVG/icon elements
- **Visibility validation**: Checks element is visible and not disabled before clicking
- **Proper waits**: 2-second wait after clicking to let new page load

#### 4. Improved `_extract_page_data()` (lines 218-308)
- **Scroll to top**: Ensures all table rows are visible
- **Better table detection**: Looks for `table` or `[role="table"]` elements
- **Row detection**: Handles both `tbody tr` and `[role="row"]` patterns
- **Smart cell parsing**: Intelligently identifies data based on patterns:
  - **Profile name**: First cell (e.g., "cx2-2x4")
  - **vCPU**: Matches patterns like "2 vCPU" or "4"
  - **RAM**: Matches "4 GB", "8 GiB", etc.
  - **Storage**: Matches GB/TB or "SAN"/"Local" patterns
  - **Hourly cost**: Matches "$0.053" format
  - **Family**: Matches "Balanced", "Compute", "Memory", etc.
- **Raw data preservation**: Stores `raw_data` array with all cell texts for debugging
- **Better logging**: Logs count of profiles extracted from each page

#### 5. Added missing import (line 12)
- Added `import re` for regex matching in pagination text parsing

### Changes Summary
- `scraper.py:12`: Added `import re`
- `scraper.py:191-216`: Enhanced `_set_items_per_page()` with scrolling and more selectors
- `scraper.py:218-308`: Rewrote `_extract_page_data()` with smart table parsing
- `scraper.py:262-335`: Enhanced `_has_next_page()` with pagination text parsing and multiple strategies
- `scraper.py:337-401`: Enhanced `_go_to_next_page()` with three navigation strategies and scrolling

### Technical Details

**Pagination Text Parsing**:
```javascript
// Finds text like "1-12 of 2 pages" anywhere on page
const text = el.textContent || '';
if (text.match(/\d+\s*of\s*\d+\s*pages?/i)) { ... }
```

**Smart Cell Detection**:
The scraper uses pattern matching to identify data types:
- vCPU: `^\d+\s*(vCPU)?$` → matches "2", "4 vCPU"
- RAM: `^\d+(\.\d+)?\s*(GB|GiB)` → matches "4 GB", "8.5 GiB"
- Cost: `\$\d+\.\d+` → matches "$0.053", "$1.234"
- Family: `/Balanced|Compute|Memory|Storage|GPU/i` → keyword matching

### Testing Notes
- User identified pagination controls location via screenshot
- Controls are at bottom of table, require scrolling to interact
- Pagination shows "1-12 of 2 pages" format
- Multiple strategies ensure robustness if UI changes slightly

---

## 2025-12-05 05:00 - Added Exact Selectors and Multi-Region Support

### Problem
User provided exact HTML structure for all dropdowns and pagination controls from IBM Cloud page. Needed to:
1. Use exact selectors instead of generic patterns
2. Support geography and region selection
3. Enable multi-region scraping for all North America regions
4. Support multi-family scraping for future use

### Solution

#### 1. Updated Scraper Class (scraper.py:34-60)
Changed constructor parameters:
- Removed generic `architecture` parameter
- Added `geography` parameter (default: "na" for North America)
- Added specific `region` parameter (default: "us-south" for Dallas)
- Added `family` parameter (default: "all" for All profiles)

**Old signature:**
```python
def __init__(self, url, region=None, architecture=None, headless=True)
```

**New signature:**
```python
def __init__(self, url, geography="na", region="us-south", family="all", headless=True)
```

#### 2. Added Geography Selection Method (scraper.py:166-180)
```python
async def _select_geography(self, page: Page, geography: str)
```
- Uses exact selector: `select:has(option[value="na"])`
- Selects by value attribute (e.g., value="na")
- Waits 2 seconds for region dropdown to update

#### 3. Added Region Selection Method (scraper.py:182-197)
```python
async def _select_region(self, page: Page, region: str)
```
- Selects from regions: us-south, ca-mon, ca-tor, us-east
- Uses selector: `select:has(option[value="{region}"])`
- Waits 2 seconds for pricing data to reload

#### 4. Added Family Selection Method (scraper.py:199-215)
```python
async def _select_family(self, page: Page, family: str)
```
- Replaces old `_select_all_profiles()` method
- Supports all family codes: all, balanced, compute, gpu, memory, storage-optimized, high-memory, very-high-memory, flex
- Uses selector: `select:has(option[value="{family}"])`
- Waits 2 seconds for table to update

#### 5. Updated Items Per Page Method (scraper.py:217-235)
- Now uses exact selector: `select:has(option[value="{count}"])`
- Selects by value attribute: value="100"
- Raises exception instead of warning if fails (critical operation)

#### 6. Updated Pagination Methods (scraper.py:366-422)
- **_has_next_page()**: Uses exact selector `button[aria-label="Next page"]`
- **_go_to_next_page()**: Uses exact selector `button[aria-label="Next page"]`
- Both methods check `is_disabled()` and `is_visible()` before interacting
- Takes error screenshot if navigation fails

#### 7. Updated config.py
Added comprehensive configuration for regions and families:

```python
GEOGRAPHIES = {
    "na": "North America",
}

NA_REGIONS = {
    "us-south": "Dallas (us-south)",
    "ca-mon": "Montreal (ca-mon)",
    "ca-tor": "Toronto (ca-tor)",
    "us-east": "Washington DC (us-east)",
}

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
```

#### 8. Enhanced main() Function (scraper.py:487-530)
Now accepts parameters for flexible scraping:
```python
async def main(geography="na", region="us-south", family="all", output_file="...", headless=False)
```

Added command-line argument support:
```bash
python scraper.py                    # Default: us-south, all
python scraper.py us-east all        # Dallas, all profiles
python scraper.py ca-tor balanced    # Toronto, balanced family
```

#### 9. Added scrape_all_regions() Function (scraper.py:533-584)
Multi-region scraping helper:
- Loops through all specified regions
- Creates region-specific screenshot directories
- Saves each region to separate Excel file: `ibm_cloud_pricing_{region}.xlsx`
- Returns dictionary of results
- Continues even if one region fails

#### 10. Created scrape_all_regions.py
Standalone script for scraping all North America regions:
```bash
python scrape_all_regions.py
```
- Scrapes us-south, ca-mon, ca-tor, us-east
- Runs in headless mode for efficiency
- Saves separate Excel file per region
- Displays summary with success/failure status

#### 11. Created scrape_all_families.py
Standalone script for scraping all families in a region:
```bash
python scrape_all_families.py
```
- Scrapes all 9 family types
- Configurable region (default: us-south)
- Saves separate Excel file per family: `ibm_cloud_pricing_{region}_{family}.xlsx`
- Displays summary with profile counts

### HTML Structure Reference

User provided exact HTML structure for all interactive elements:

**Geography Dropdown:**
```html
<option class="cds--select-option" value="na">North America</option>
```

**Region Dropdown (North America):**
```html
<option class="cds--select-option" value="us-south">Dallas (us-south)</option>
<option class="cds--select-option" value="ca-mon">Montreal (ca-mon)</option>
<option class="cds--select-option" value="ca-tor">Toronto (ca-tor)</option>
<option class="cds--select-option" value="us-east">Washington DC (us-east)</option>
```

**Family Dropdown:**
```html
<option class="cds--select-option" value="all">All profiles</option>
<option class="cds--select-option" value="balanced">Balanced</option>
<!-- ... 7 more options ... -->
```

**Items Per Page Dropdown:**
```html
<option class="cds--select-option" value="10">10</option>
<option class="cds--select-option" value="25">25</option>
<option class="cds--select-option" value="50">50</option>
<option class="cds--select-option" value="100">100</option>
```

**Next Page Button:**
```html
<button aria-label="Next page" class="cds--pagination__button cds--pagination__button--forward">
  <svg>...</svg>
</button>
```

### Usage Examples

**Single region, all profiles (default):**
```bash
python scraper.py
# Output: ibm_cloud_pricing.xlsx (us-south, all profiles)
```

**Specific region and family:**
```bash
python scraper.py ca-tor balanced
# Output: ibm_cloud_pricing.xlsx (Toronto, balanced profiles)
```

**All North America regions:**
```bash
python scrape_all_regions.py
# Output: ibm_cloud_pricing_us-south.xlsx
#         ibm_cloud_pricing_ca-mon.xlsx
#         ibm_cloud_pricing_ca-tor.xlsx
#         ibm_cloud_pricing_us-east.xlsx
```

**All families for one region:**
```bash
python scrape_all_families.py
# Output: ibm_cloud_pricing_us-south_all.xlsx
#         ibm_cloud_pricing_us-south_balanced.xlsx
#         ... (9 files total)
```

### Changes Summary
- `scraper.py:34-60`: Updated constructor with geography, region, family parameters
- `scraper.py:82-100`: Updated filter selection to use new methods
- `scraper.py:166-215`: Added _select_geography(), _select_region(), _select_family()
- `scraper.py:217-235`: Updated _set_items_per_page() with exact selector
- `scraper.py:366-422`: Simplified pagination methods with exact selectors
- `scraper.py:487-530`: Enhanced main() with parameters and CLI args
- `scraper.py:533-584`: Added scrape_all_regions() function
- `config.py:30-61`: Added GEOGRAPHIES, NA_REGIONS, FAMILIES dicts
- `scrape_all_regions.py`: New script for multi-region scraping
- `scrape_all_families.py`: New script for multi-family scraping

### Testing Notes
- All selectors use exact HTML structure from IBM Cloud page
- Selects by `value` attribute instead of label text for reliability
- Geography selection triggers region dropdown update
- Region/family selection triggers pricing table update
- Proper waits (2-3 seconds) after each selection
- Multi-region/family scripts enable bulk data collection
