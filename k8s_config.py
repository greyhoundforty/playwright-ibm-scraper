"""
Configuration for IBM Cloud Kubernetes/OpenShift (IKS/ROKS) pricing scraper.
"""
from typing import TypedDict, List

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

class ExtractionConfigDict(TypedDict):
    worker_nodes_heading: str
    structured_list_tbody: str
    structured_list_row: str
    structured_list_cell: str

# Scraper configuration
SCRAPER_CONFIG: ScraperConfigDict = {
    'url': 'https://cloud.ibm.com/containers/cluster-management/catalog/pricing',
    'headless': False,  # Set to True for automated runs
    'timeout': 90000,   # 90 seconds for page load
    'page_wait': 5,     # Seconds to wait for dynamic content to render
}

# Excel output configuration
EXCEL_CONFIG: ExcelConfigDict = {
    'output_file': 'ibm_cloud_k8s_pricing.xlsx',
    'sheet_name': 'Worker Nodes',
    'column_order': [
        'flavor',
        'vcpu',
        'memory',
        'primary_storage',
        'secondary_storage',
        'network_speed',
        'gpu',
        'hourly_cost',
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

# Extraction configuration - CSS selectors
EXTRACTION_CONFIG: ExtractionConfigDict = {
    'worker_nodes_heading': 'h2:has-text("Worker nodes"), h3:has-text("Worker node flavors")',
    'structured_list_tbody': '.cds--structured-list-tbody',
    'structured_list_row': '.cds--structured-list-row',
    'structured_list_cell': '.cds--structured-list-td',
}

# Infrastructure types
INFRASTRUCTURE_TYPES = {
    'vpc': 'VPC',
    'classic': 'Classic',
}

# Orchestrator types
ORCHESTRATOR_TYPES = {
    'kubernetes': 'IBM Kubernetes Service',
    'openshift': 'Red Hat OpenShift',
}

# Locations (can be expanded based on availability)
LOCATIONS = {
    'us-south': 'Dallas (us-south)',
    'us-east': 'Washington DC (us-east)',
    'ca-tor': 'Toronto (ca-tor)',
    'ca-mon': 'Montreal (ca-mon)',
    'eu-gb': 'London (eu-gb)',
    'eu-de': 'Frankfurt (eu-de)',
    'jp-tok': 'Tokyo (jp-tok)',
    'jp-osa': 'Osaka (jp-osa)',
    'au-syd': 'Sydney (au-syd)',
    'br-sao': 'São Paulo (br-sao)',
}

# Worker node families (detected from flavor name)
WORKER_NODE_FAMILIES = {
    'bx2': 'Balanced (2nd gen)',
    'bx3': 'Balanced (3rd gen)',
    'bx3d': 'Balanced with instance storage (3rd gen)',
    'cx2': 'Compute (2nd gen)',
    'cx3': 'Compute (3rd gen)',
    'cx3d': 'Compute with instance storage (3rd gen)',
    'mx2': 'Memory (2nd gen)',
    'mx3': 'Memory (3rd gen)',
    'mx3d': 'Memory with instance storage (3rd gen)',
    'ox2': 'Storage Optimized (2nd gen)',
    'ox3': 'Storage Optimized (3rd gen)',
    'gx2': 'GPU (2nd gen)',
    'gx3': 'GPU (3rd gen)',
    'ux2': 'Ultra High Memory (2nd gen)',
    'vx2': 'Very High Memory (2nd gen)',
}
