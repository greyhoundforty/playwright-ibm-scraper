# GitHub Actions Setup Guide

This guide walks you through setting up automated scraping with GitHub Actions and IBM Cloud Object Storage.

## Overview

The GitHub Actions workflow will:
1. Run **twice per week** (Monday and Thursday at 10:00 UTC)
2. Scrape VPC pricing data → Upload to `vpc/` prefix in COS
3. Scrape K8s worker node pricing → Upload to `k8s/` prefix in COS
4. Download both files from COS → Generate pricing calculator → Upload to COS root
5. Keep artifacts in GitHub for 7-30 days for debugging

## Prerequisites

- GitHub repository with this code
- IBM Cloud account
- IBM Cloud Object Storage instance

---

## Part 1: IBM Cloud Object Storage Setup

### Step 1: Create COS Instance (if needed)

1. Go to [IBM Cloud Catalog](https://cloud.ibm.com/catalog)
2. Search for "Object Storage"
3. Click **Cloud Object Storage**
4. Select plan (Lite or Standard)
5. Click **Create**

### Step 2: Create a Bucket

1. Open your COS instance
2. Click **Create bucket**
3. Choose **Customize your bucket**
4. Configure:
   - **Bucket name**: `pricing-data` (or your preferred name)
   - **Resiliency**: Regional
   - **Location**: `us-south` (or your preferred region)
   - **Storage class**: Standard
5. Click **Create bucket**

### Step 3: Create Service Credentials with HMAC

GitHub Actions needs HMAC credentials (access key + secret key) to upload files.

1. In your COS instance, go to **Service credentials**
2. Click **New credential**
3. Configure:
   - **Name**: `github-actions-scraper`
   - **Role**: Writer (allows upload/delete)
   - **Include HMAC Credential**: ✓ **Enable this!**
4. Click **Add**

### Step 4: Copy Credentials

Click **View credentials** and copy these values:

```json
{
  "apikey": "...",
  "cos_hmac_keys": {
    "access_key_id": "abc123...",       ← Copy this
    "secret_access_key": "xyz789..."    ← Copy this
  },
  "endpoints": "https://control.cloud-object-storage.cloud.ibm.com/v2/endpoints",
  "iam_apikey_description": "...",
  "iam_apikey_name": "...",
  "iam_role_crn": "...",
  "iam_serviceid_crn": "...",
  "resource_instance_id": "..."
}
```

### Step 5: Get Endpoint URL

1. Go to **Endpoints** in your COS instance
2. Find your bucket's region (e.g., `us-south`)
3. Copy the **Public** endpoint URL
4. Format: `https://s3.us-south.cloud-object-storage.appdomain.cloud`

**Regional Endpoints:**
- US South (Dallas): `https://s3.us-south.cloud-object-storage.appdomain.cloud`
- US East (Washington DC): `https://s3.us-east.cloud-object-storage.appdomain.cloud`
- EU Great Britain (London): `https://s3.eu-gb.cloud-object-storage.appdomain.cloud`
- EU Germany (Frankfurt): `https://s3.eu-de.cloud-object-storage.appdomain.cloud`
- AP Tokyo: `https://s3.jp-tok.cloud-object-storage.appdomain.cloud`

---

## Part 2: GitHub Secrets Configuration

### Step 1: Add Repository Secrets

1. Go to your GitHub repository
2. Click **Settings** → **Secrets and variables** → **Actions**
3. Click **New repository secret**
4. Add these 4 secrets:

#### Secret 1: IBM_COS_ENDPOINT
- **Name**: `IBM_COS_ENDPOINT`
- **Value**: `https://s3.us-south.cloud-object-storage.appdomain.cloud`
- Click **Add secret**

#### Secret 2: IBM_COS_ACCESS_KEY_ID
- **Name**: `IBM_COS_ACCESS_KEY_ID`
- **Value**: Your `access_key_id` from service credentials
- Click **Add secret**

#### Secret 3: IBM_COS_SECRET_ACCESS_KEY
- **Name**: `IBM_COS_SECRET_ACCESS_KEY`
- **Value**: Your `secret_access_key` from service credentials
- Click **Add secret**

#### Secret 4: IBM_COS_BUCKET_NAME
- **Name**: `IBM_COS_BUCKET_NAME`
- **Value**: `pricing-data` (or your bucket name)
- Click **Add secret**

### Step 2: Verify Secrets

You should see 4 secrets listed:
- `IBM_COS_ENDPOINT`
- `IBM_COS_ACCESS_KEY_ID`
- `IBM_COS_SECRET_ACCESS_KEY`
- `IBM_COS_BUCKET_NAME`

---

## Part 3: Test the Workflow

### Option 1: Manual Trigger (Recommended First)

1. Go to **Actions** tab in your GitHub repository
2. Click **Scrape IBM Cloud Pricing and Upload to COS**
3. Click **Run workflow** → **Run workflow**
4. Wait 10-15 minutes for completion
5. Check the logs for each job

### Option 2: Wait for Scheduled Run

The workflow runs automatically:
- **Monday** at 10:00 UTC
- **Thursday** at 10:00 UTC

### Expected Results

**Successful run:**
```
✓ scrape-vpc-pricing: Completed successfully
✓ scrape-k8s-pricing: Completed successfully
✓ create-pricing-calculator: Completed successfully
✓ notify-completion: Completed successfully
```

**Files uploaded to COS:**
- `vpc/ibm_cloud_vpc_pricing.xlsx` (VPC pricing data)
- `k8s/ibm_cloud_k8s_all_use_cases.xlsx` (K8s worker nodes)
- `ibm_cloud_pricing_calculator.xlsx` (Interactive calculator)

**GitHub Artifacts:**
- `vpc-pricing-data` (retained 7 days)
- `k8s-pricing-data` (retained 7 days)
- `pricing-calculator` (retained 30 days)

---

## Part 4: Verify Upload to COS

### Using IBM Cloud Console

1. Go to your COS instance
2. Click **Buckets** → `pricing-data`
3. You should see:
   - `vpc/` folder with 1 file
   - `k8s/` folder with 1 file
   - `ibm_cloud_pricing_calculator.xlsx` in root

### Using Command Line

```bash
# Install boto3
pip install boto3

# List objects in bucket
python -c "
import boto3
client = boto3.client(
    's3',
    endpoint_url='https://s3.us-south.cloud-object-storage.appdomain.cloud',
    aws_access_key_id='YOUR_ACCESS_KEY',
    aws_secret_access_key='YOUR_SECRET_KEY'
)
response = client.list_objects_v2(Bucket='pricing-data')
for obj in response.get('Contents', []):
    print(f\"{obj['Key']:50s} {obj['Size']:>10,} bytes {obj['LastModified']}\")
"
```

**Expected output:**
```
ibm_cloud_pricing_calculator.xlsx                    245,321 bytes 2025-12-22 10:35:42+00:00
k8s/ibm_cloud_k8s_all_use_cases.xlsx                  52,847 bytes 2025-12-22 10:32:15+00:00
vpc/ibm_cloud_vpc_pricing.xlsx                       187,932 bytes 2025-12-22 10:28:53+00:00
```

---

## Part 5: Download Files from COS

### Using IBM Cloud Console

1. Go to your bucket
2. Click the file you want
3. Click **Download**

### Using Command Line

```bash
# Download pricing calculator
python upload_to_cos.py --help  # See download options

# Or use boto3 directly
python -c "
import boto3
client = boto3.client(
    's3',
    endpoint_url='https://s3.us-south.cloud-object-storage.appdomain.cloud',
    aws_access_key_id='YOUR_ACCESS_KEY',
    aws_secret_access_key='YOUR_SECRET_KEY'
)
client.download_file('pricing-data', 'ibm_cloud_pricing_calculator.xlsx', 'calculator.xlsx')
print('✓ Downloaded calculator.xlsx')
"
```

### Using AWS CLI (S3-compatible)

```bash
# Install AWS CLI
pip install awscli

# Configure credentials
export AWS_ACCESS_KEY_ID="your_access_key"
export AWS_SECRET_ACCESS_KEY="your_secret_key"

# List files
aws s3 ls s3://pricing-data/ \
  --endpoint-url https://s3.us-south.cloud-object-storage.appdomain.cloud

# Download file
aws s3 cp s3://pricing-data/ibm_cloud_pricing_calculator.xlsx . \
  --endpoint-url https://s3.us-south.cloud-object-storage.appdomain.cloud
```

---

## Part 6: Troubleshooting

### Workflow Fails with "Credentials not available"

**Problem**: GitHub Secrets not configured correctly

**Solution**:
1. Go to **Settings** → **Secrets and variables** → **Actions**
2. Verify all 4 secrets exist: `IBM_COS_ENDPOINT`, `IBM_COS_ACCESS_KEY_ID`, `IBM_COS_SECRET_ACCESS_KEY`, `IBM_COS_BUCKET_NAME`
3. Check for typos in secret names (must match exactly)
4. Re-create secrets if needed

### Workflow Fails with "Bucket does not exist" (404)

**Problem**: Bucket name incorrect or doesn't exist

**Solution**:
1. Go to IBM Cloud COS and verify bucket name
2. Update `IBM_COS_BUCKET_NAME` secret with correct name
3. Ensure bucket exists in the same region as your endpoint

### Workflow Fails with "Access denied" (403)

**Problem**: Service credentials don't have Write permission

**Solution**:
1. Go to COS **Service credentials**
2. Delete old credential
3. Create new credential with **Writer** role
4. Ensure **Include HMAC Credential** is checked
5. Update GitHub secrets with new credentials

### Scraper Fails (VPC or K8s job)

**Problem**: Page structure changed or timeout

**Solution**:
1. Check job logs in GitHub Actions
2. Download artifacts (screenshots folder)
3. Review screenshots to see what page looked like
4. Update selectors in `scraper.py` or `k8s_scraper.py` if needed

### Calculator Creation Fails

**Problem**: Cannot download input files from COS

**Solution**:
1. Verify VPC and K8s jobs completed successfully
2. Check COS bucket contains `vpc/` and `k8s/` files
3. Ensure credentials have Read permission
4. Check endpoint URL matches bucket region

### Upload Times Out

**Problem**: Large file or slow network

**Solution**:
1. Check file size in job logs
2. Increase workflow timeout (default: 30 minutes per job)
3. Use multipart upload for files >100MB (boto3 handles this automatically)

---

## Part 7: Customization

### Change Schedule

Edit `.github/workflows/scrape-and-upload.yml`:

```yaml
schedule:
  # Every Monday at 9am UTC
  - cron: '0 9 * * 1'

  # Every day at midnight UTC
  - cron: '0 0 * * *'

  # First day of month at 8am UTC
  - cron: '0 8 1 * *'
```

Cron syntax: `minute hour day month weekday`
- `0 10 * * 1,4` = 10:00 UTC on Monday and Thursday
- `0 */6 * * *` = Every 6 hours
- Use [crontab.guru](https://crontab.guru) to test expressions

### Change Artifact Retention

Edit `.github/workflows/scrape-and-upload.yml`:

```yaml
- name: Upload VPC artifacts
  uses: actions/upload-artifact@v4
  with:
    name: vpc-pricing-data
    retention-days: 14  # Change from 7 to 14 days
```

### Add Email Notifications

Add a notification step using GitHub Actions marketplace actions:
- [action-send-mail](https://github.com/marketplace/actions/send-email)
- [slack-notify](https://github.com/marketplace/actions/slack-notify)

### Scrape Additional Regions

Edit workflow to run scraper multiple times:

```yaml
- name: Run VPC scraper (all regions)
  run: |
    python scraper.py us-south all ibm_cloud_vpc_pricing_us_south.xlsx
    python scraper.py us-east all ibm_cloud_vpc_pricing_us_east.xlsx
    python scraper.py ca-tor all ibm_cloud_vpc_pricing_ca_tor.xlsx
```

---

## Part 8: Cost Considerations

### IBM Cloud Object Storage Costs

**Storage**:
- Standard tier: $0.0235/GB/month (first 500TB)
- Pricing files: ~0.5MB total = **~$0.00001/month** ≈ **FREE**

**Data Transfer**:
- Outbound from COS: First 5GB/month FREE
- Downloads: ~1.5MB per workflow run × 8 runs/month = 12MB = **FREE**

**Operations**:
- PUT/POST/LIST: $0.005 per 1,000 operations
- GET/HEAD: $0.0004 per 10,000 operations
- ~20 operations per workflow × 8 runs/month = 160 operations = **~$0.001/month**

**Total estimated cost: < $0.01/month**

### GitHub Actions Costs

**Public repositories**: Unlimited free minutes ✓

**Private repositories**:
- Free tier: 2,000 minutes/month (Linux runners)
- Each workflow run: ~15 minutes
- 8 runs/month × 15 minutes = 120 minutes = **FREE**

---

## Part 9: Security Best Practices

### ✓ DO:
- Use HMAC credentials (access key + secret key)
- Store credentials in GitHub Secrets (never in code)
- Use Writer role (not Manager) for upload-only access
- Rotate credentials every 90 days
- Enable bucket versioning for data recovery
- Use regional endpoints (not global)

### ✗ DON'T:
- Commit credentials to repository
- Use API key directly (use HMAC instead)
- Give Manager role unless needed
- Share credentials across projects
- Use public buckets for sensitive data

---

## Summary

**You now have:**
- ✓ Automated VPC pricing scraping
- ✓ Automated K8s worker node pricing scraping
- ✓ Automated pricing calculator generation
- ✓ All files uploaded to IBM Cloud Object Storage
- ✓ Scheduled runs twice per week
- ✓ Artifacts retained for debugging
- ✓ Secure credential management

**Next steps:**
1. Test the workflow manually
2. Verify files appear in COS bucket
3. Download calculator and verify it works
4. Wait for next scheduled run (Monday/Thursday 10:00 UTC)
5. Share COS download link with users

**Access your pricing calculator:**
```bash
# Download latest calculator from COS
python -c "
import boto3, os
client = boto3.client(
    's3',
    endpoint_url=os.getenv('IBM_COS_ENDPOINT'),
    aws_access_key_id=os.getenv('IBM_COS_ACCESS_KEY_ID'),
    aws_secret_access_key=os.getenv('IBM_COS_SECRET_ACCESS_KEY')
)
client.download_file('pricing-data', 'ibm_cloud_pricing_calculator.xlsx', 'calculator.xlsx')
print('✓ Latest calculator downloaded!')
"
```

---

## Quick Reference

**GitHub Actions:**
- Workflow file: `.github/workflows/scrape-and-upload.yml`
- Schedule: Monday & Thursday 10:00 UTC
- Manual trigger: Actions tab → Run workflow

**IBM COS:**
- Endpoint: `https://s3.{region}.cloud-object-storage.appdomain.cloud`
- Bucket structure:
  - `vpc/ibm_cloud_vpc_pricing.xlsx`
  - `k8s/ibm_cloud_k8s_all_use_cases.xlsx`
  - `ibm_cloud_pricing_calculator.xlsx`

**Local testing:**
```bash
# Test upload script
python upload_to_cos.py test.xlsx

# Test scraper + upload
python scraper.py && python upload_to_cos.py --prefix vpc/ ibm_cloud_vpc_pricing.xlsx
```

**Get help:**
```bash
python upload_to_cos.py --help
python scraper.py --help
```
