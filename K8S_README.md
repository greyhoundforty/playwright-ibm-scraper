# IBM Cloud Kubernetes/OpenShift Pricing Scraper

Automated web scraper to extract worker node pricing for IBM Kubernetes Service (IKS) and Red Hat OpenShift on IBM Cloud (ROKS).

## Overview

This scraper uses Playwright to navigate the IBM Cloud Kubernetes pricing page and extract worker node flavor specifications and hourly costs. The data is exported to Excel with professional formatting for easy analysis and tracking.

## Features

- ✅ Extracts all worker node flavors from the pricing page
- ✅ Captures complete specifications: vCPU, memory, storage, network speed, GPU
- ✅ Automatically detects worker node family (Balanced, Compute, Memory, GPU, etc.)
- ✅ Exports to Excel with IBM Blue header formatting
- ✅ Adds timestamp for tracking updates
- ✅ Takes screenshots for verification
- ✅ Comprehensive logging for debugging

## Installation

### 1. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 2. Install Playwright browsers

```bash
playwright install chromium
```

## Usage

### Basic Usage

Run the scraper with default settings:

```bash
python k8s_scraper.py
```

This will:
1. Navigate to the IBM Cloud Kubernetes pricing page
2. Extract all worker node flavors
3. Save to `ibm_cloud_k8s_pricing.xlsx`
4. Take screenshots for verification

### Configuration

Edit `k8s_config.py` to customize:

- **Headless mode**: Set `headless: True` for automated runs
- **Output file**: Change `output_file` name
- **Timeouts**: Adjust page load and wait times
- **Column order**: Customize Excel column layout

## Output Format

The Excel file contains one sheet: **Worker Nodes**

### Columns

| Column | Description | Example |
|--------|-------------|---------|
| flavor | Worker node flavor name | bx2.4x16 |
| family | Detected family type | Balanced (2nd gen) |
| vcpu | Number of vCPUs | 4 |
| memory | RAM amount | 16GB |
| primary_storage | Primary disk storage | 100GB BLOCK |
| secondary_storage | Secondary disk storage | -- (none) |
| network_speed | Network bandwidth | 8Gbps |
| gpu | GPU specifications | -- (none) |
| hourly_cost | Cost per hour | $0.28 |
| last_updated | Scrape timestamp | 2025-12-20 07:23:27 |

## Worker Node Families

The scraper automatically detects families based on flavor prefix:

| Prefix | Family |
|--------|--------|
| bx2 | Balanced (2nd gen) |
| bx3 | Balanced (3rd gen) |
| bx3d | Balanced with instance storage (3rd gen) |
| cx2 | Compute (2nd gen) |
| cx3 | Compute (3rd gen) |
| cx3d | Compute with instance storage (3rd gen) |
| mx2 | Memory (2nd gen) |
| mx3 | Memory (3rd gen) |
| mx3d | Memory with instance storage (3rd gen) |
| gx2 | GPU (2nd gen) |
| gx3 | GPU (3rd gen) |
| ux2 | Ultra High Memory (2nd gen) |
| vx2 | Very High Memory (2nd gen) |

## Pricing Calculations

### Per-Node Hourly Cost

The hourly cost shown is per worker node. For a cluster with multiple worker nodes:

```
Total hourly cost = hourly_cost × number_of_nodes × zones
```

**Example:**
- Flavor: bx2.4x16 ($0.28/hr)
- Worker nodes: 3 per zone
- Zones: 3 (for HA)
- **Total**: $0.28 × 3 × 3 = **$2.52/hr** ($1,857.60/month)

### Monthly Cost Estimation

```
Monthly cost = hourly_cost × 730 hours × number_of_nodes × zones
```

## Scheduling Automated Runs

### Using cron (Linux/macOS)

Add to crontab for weekly runs:

```bash
# Run every Monday at 8 AM
0 8 * * 1 cd /path/to/scraper && python k8s_scraper.py
```

### Using launchd (macOS)

Create `~/Library/LaunchAgents/com.ibmcloud.k8spricing.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.ibmcloud.k8spricing</string>
    <key>ProgramArguments</key>
    <array>
        <string>/usr/local/bin/python3</string>
        <string>/path/to/k8s_scraper.py</string>
    </array>
    <key>StartCalendarInterval</key>
    <dict>
        <key>Weekday</key>
        <integer>1</integer>
        <key>Hour</key>
        <integer>8</integer>
        <key>Minute</key>
        <integer>0</integer>
    </dict>
</dict>
</plist>
```

## Troubleshooting

### No worker nodes extracted

**Symptom**: Scraper completes but finds 0 flavors

**Solutions**:
1. Check if page structure changed: View `screenshots/k8s_pricing_page.png`
2. Increase `page_wait` in `k8s_config.py`
3. Run with `headless=False` to observe page loading

### Timeout errors

**Symptom**: `TimeoutError: Page.goto: Timeout exceeded`

**Solutions**:
1. Increase timeout in `k8s_config.py`: `timeout: 120000` (2 minutes)
2. Check internet connection
3. Verify IBM Cloud page is accessible

### Missing data columns

**Symptom**: Some columns empty or showing NaN

**Solutions**:
1. Verify page structure: Check `screenshots/k8s_pricing_page.png`
2. Update selectors in `k8s_config.py` if page HTML changed
3. Check browser console logs for JavaScript errors

### Excel formatting issues

**Symptom**: Excel file opens but formatting is incorrect

**Solutions**:
1. Ensure openpyxl is installed: `pip install openpyxl`
2. Check file permissions for output directory
3. Close Excel file if already open during scraping

## Comparison with VPC Pricing

| Feature | VPC Scraper (`scraper.py`) | K8s Scraper (`k8s_scraper.py`) |
|---------|---------------------------|-------------------------------|
| **Target** | Virtual Server Instances | Kubernetes Worker Nodes |
| **Pricing Model** | Per instance | Per node × zones |
| **Data Source** | VPC provisioning page | Kubernetes pricing page |
| **Categories** | Profiles, OS, Storage, Charges | Worker node flavors only |
| **Multi-region** | ✅ Yes | ⚠️  Single page (all regions same) |
| **Pagination** | ✅ Yes (100+ items) | ❌ No (19 items fit on one page) |

## Files

- **k8s_scraper.py**: Main scraper implementation
- **k8s_config.py**: Configuration settings
- **K8S_README.md**: This documentation
- **ibm_cloud_k8s_pricing.xlsx**: Output file (generated)
- **screenshots/k8s_pricing_page.png**: Page screenshot (generated)
- **screenshots/k8s_error.png**: Error screenshot (if errors occur)

## Example Output

```
2025-12-20 07:23:19,348 - INFO - Starting IBM Cloud Kubernetes/OpenShift pricing scraper...
2025-12-20 07:23:20,175 - INFO - Navigating to https://cloud.ibm.com/containers/...
2025-12-20 07:23:27,596 - INFO - Screenshot saved: screenshots/k8s_pricing_page.png
2025-12-20 07:23:27,604 - INFO - Extracted 19 worker node flavors
2025-12-20 07:23:27,734 - INFO - Excel file saved successfully: ibm_cloud_k8s_pricing.xlsx
2025-12-20 07:23:27,734 - INFO - Scraping completed successfully! Found 19 worker node flavors.
```

## Future Enhancements

- [ ] Support for multiple infrastructure types (VPC vs Classic)
- [ ] Support for multiple orchestrators (IKS vs ROKS)
- [ ] Multi-region pricing comparison
- [ ] Historical price tracking
- [ ] Email notifications for price changes
- [ ] Integration with cost estimation calculators
- [ ] Support for GPU and specialized flavors

## Notes

- Worker node pricing is the same across all IBM Cloud regions
- Pricing shown is for VPC infrastructure (Classic may differ)
- GPU flavors may appear on the page based on availability
- The scraper captures current pricing; IBM may update prices periodically
- Screenshots provide audit trail for verification

## Support

For issues or questions:
1. Check the troubleshooting section
2. Review screenshots in `screenshots/` directory
3. Check logs for error messages
4. Verify IBM Cloud page structure hasn't changed
