# IBM Cloud Pricing Calculator - User Guide

## Overview

**File**: `ibm_cloud_pricing_calculator.xlsx`

Interactive Excel workbook for sizing and pricing IBM Cloud resources:
- **VPC Virtual Server Instances** - Compute instances with OS pricing
- **IKS Kubernetes Clusters** - Worker node pools (min 1 node/zone)
- **ROKS OpenShift Clusters** - Worker node pools (min 2 nodes/zone)

## Workbook Structure

### Calculator Sheets (User-Facing)

1. **VPC Calculator** - Virtual Server pricing
2. **IKS Calculator** - Kubernetes cluster pricing
3. **ROKS Calculator** - OpenShift cluster pricing

### Data Sheets (Hidden Reference Data)

4. **_VPC_Profiles** - 194 server profiles with pricing
5. **_OS_Pricing** - 20 operating systems with tiered pricing
6. **_Worker_Nodes** - 62 worker node flavors with pricing

## How to Use

### VPC Calculator

**Purpose**: Calculate cost for Virtual Server Instances

**Steps**:
1. **Select Server Profile** (Column B, Row 5)
   - Click dropdown to choose from 194 profiles
   - Examples: bx2-4x16, cx2-8x16, mx2-16x128
   - Pricing auto-populates in Column D

2. **Set Quantity** (Column C, Row 5)
   - Default: 1 instance
   - Adjust for multiple instances

3. **Select Operating System** (Column B, Row 6) - Optional
   - Click dropdown to choose OS
   - Examples: Red Hat Enterprise Linux (1-8 vCPUs), Windows, Ubuntu
   - Pricing is per vCPU and auto-calculates based on profile vCPU count

4. **View Totals**:
   - **Hourly Total** (Row 8): Combined hourly cost
   - **Monthly Estimate** (Row 9): Hourly × 730 hours

**Example Calculation**:
```
Profile: bx2-4x16 (4 vCPU, 16GB RAM) = $0.28/hr
OS: Red Hat Enterprise Linux (1-8 vCPUs) = $0.017/vCPU × 4 = $0.068/hr
Quantity: 3 instances
---
Hourly: ($0.28 + $0.068) × 3 = $1.044/hr
Monthly: $1.044 × 730 = $762.12/month
```

### IKS Calculator

**Purpose**: Calculate cost for Kubernetes cluster with worker node pools

**Minimum**: 1 node per zone

**Steps**:

1. **Base Worker Pool** (Row 5)
   - **Worker Flavor** (Column B): Select from 62 flavors
     - Examples: bx2.4x16, cx3d.8x20, mx3d.16x160
   - **Nodes/Zone** (Column C): Min 1, recommend 3+ for HA
   - **Zones** (Column D): Default 3 for high availability
   - **Total Nodes** (Column E): Auto-calculated (Nodes × Zones)
   - **Total/Hour** (Column F): Auto-calculated

2. **Additional Worker Pools** (Rows 9-13) - Optional
   - Add up to 5 additional pools with different flavors
   - Same configuration as base pool
   - Leave blank if not needed

3. **View Totals**:
   - **Total Nodes** (Row 15, Column E): Sum of all pools
   - **Hourly Total** (Row 15, Column F): Combined hourly cost
   - **Monthly Estimate** (Row 16, Column F): Hourly × 730 hours

**Example Calculation**:
```
Base Pool:
  Flavor: bx2.4x16 = $0.28/hr per node
  Config: 3 nodes/zone × 3 zones = 9 nodes
  Cost: $0.28 × 9 = $2.52/hr

Additional Pool 1:
  Flavor: mx3d.8x80 = $0.65/hr per node
  Config: 2 nodes/zone × 3 zones = 6 nodes
  Cost: $0.65 × 6 = $3.90/hr

---
Hourly: $2.52 + $3.90 = $6.42/hr
Monthly: $6.42 × 730 = $4,686.60/month
```

### ROKS Calculator

**Purpose**: Calculate cost for Red Hat OpenShift cluster

**Minimum**: 2 nodes per zone (OpenShift requirement)

**Steps**: Same as IKS Calculator, but minimum 2 nodes per zone enforced

**Example Calculation**:
```
Base Pool:
  Flavor: bx2.8x32 = $0.48/hr per node
  Config: 2 nodes/zone × 3 zones = 6 nodes (minimum for ROKS HA)
  Cost: $0.48 × 6 = $2.88/hr

---
Hourly: $2.88/hr
Monthly: $2.88 × 730 = $2,102.40/month
```

## Key Features

### ✅ Automatic Price Lookup
- Uses Excel VLOOKUP/INDEX-MATCH formulas
- Pulls pricing from hidden data sheets
- Updates instantly when selections change

### ✅ Data Validation
- Dropdown lists prevent typos
- Only valid profiles/flavors/OS can be selected
- Error messages for invalid selections

### ✅ Flexible Configuration
- VPC: Adjust instance quantity
- IKS/ROKS: Multiple worker pools with different flavors
- IKS/ROKS: Configure nodes per zone and number of zones

### ✅ Real Pricing Data
- VPC data from: `ibm_cloud_pricing.xlsx`
- K8s data from: `ibm_cloud_k8s_all_use_cases.xlsx`
- Last updated: See `last_updated` column in data sheets

## Tips & Best Practices

### High Availability Recommendations

**VPC**:
- Deploy across multiple zones (manually configure)
- Use load balancer for redundancy

**IKS/ROKS**:
- **Minimum for HA**: 3 zones
- **Nodes per zone**: At least 2 (ROKS requires 2 minimum)
- Example HA config: 3 nodes/zone × 3 zones = 9 total nodes

### Cost Optimization

**VPC**:
- Start with balanced profiles (bx2.*) for general workloads
- Use compute-optimized (cx2.*) for CPU-intensive tasks
- Use memory-optimized (mx2.*) for memory-intensive tasks
- Consider instance storage profiles (*d.*) for better storage I/O

**IKS/ROKS**:
- Use balanced profiles (bx2.*, bx3.*) for most workloads
- Add specialized pools only when needed (GPU, high memory, storage)
- **bx3d profiles** offer better price/performance with instance storage
- Consider flex profiles for variable workloads (coming soon)

### Monthly Estimates

**730 hours** = average month (365 days / 12 months × 24 hours)

**Real usage may vary**:
- Actual hours in month: 672-744 hours
- Downtime/maintenance: Reduce cost
- Auto-scaling: Adjust node count dynamically

## Regenerating Calculator

If pricing data is updated:

```bash
# 1. Scrape latest VPC pricing
python scraper.py

# 2. Scrape latest K8s pricing
python scrape_all_k8s_use_cases.py

# 3. Regenerate calculator
python create_pricing_calculator.py
```

This creates a fresh `ibm_cloud_pricing_calculator.xlsx` with latest pricing.

## Formulas Reference

### VPC Calculator

**Profile Price Lookup**:
```excel
=INDEX(_VPC_Profiles!$H:$H, MATCH(B5,_VPC_Profiles!$A:$A,0))
```

**OS Price Calculation** (per vCPU × vCPU count):
```excel
=VALUE(SUBSTITUTE(D6,"$","")) * VLOOKUP(B5,_VPC_Profiles!A:C,3,0) * C6
```

### IKS/ROKS Calculator

**Worker Node Price Lookup**:
```excel
=INDEX(_Worker_Nodes!$I:$I, MATCH(B5,_Worker_Nodes!$A:$A,0))
```

**Total Pool Cost**:
```excel
=VALUE(SUBSTITUTE(price,"$","")) * nodes_per_zone * zones
```

## Troubleshooting

**#N/A Error**:
- Profile/flavor not found in data sheets
- Check spelling or select from dropdown

**#VALUE Error**:
- Invalid quantity (must be number)
- Empty required field

**Dropdown Not Working**:
- Cell might be locked
- Ensure macros are enabled (not required but helps)

**Prices Not Updating**:
- Check formulas weren't accidentally deleted
- Verify data sheets still exist (start with `_`)

## Notes

- **Pricing accuracy**: Based on scraped data from IBM Cloud
- **Regional differences**: Currently single region (pricing may vary)
- **Updates**: Re-run scrapers weekly for latest pricing
- **Storage costs**: Not included in VPC calculator (add separately)
- **Network costs**: Not included (typically minimal for internal traffic)
- **Support costs**: Not included (add separately if needed)

## Support

For issues or questions about:
- **Scrapers**: Check `README.md`, `K8S_README.md`
- **Calculator**: This guide
- **IBM Cloud pricing**: https://cloud.ibm.com/pricing
