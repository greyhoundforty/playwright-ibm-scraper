"""
Create IBM Cloud Pricing Calculator Excel workbook.

This script creates an interactive Excel workbook with pricing calculators for:
- VPC Virtual Server Instances
- IKS Kubernetes Clusters
- ROKS OpenShift Clusters
"""

import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.worksheet.datavalidation import DataValidation


def create_calculator_workbook():
    """Create pricing calculator workbook with all data and calculators."""

    print("Creating IBM Cloud Pricing Calculator...")

    # Load scraped data
    print("\n1. Loading scraped pricing data...")

    # Load VPC pricing data
    vpc_data = pd.read_excel('ibm_cloud_vpc_pricing.xlsx', sheet_name=None)
    vpc_profiles = vpc_data.get('Profile Family', pd.DataFrame())
    vpc_os = vpc_data.get('Operating Systems', pd.DataFrame())
    vpc_storage = vpc_data.get('Storage', pd.DataFrame())

    print(f"   - VPC Profiles: {len(vpc_profiles)} rows")
    print(f"   - Operating Systems: {len(vpc_os)} rows")
    print(f"   - Storage: {len(vpc_storage)} rows")

    # Load K8s pricing data
    k8s_data = pd.read_excel('ibm_cloud_k8s_all_use_cases.xlsx')
    print(f"   - Worker Nodes: {len(k8s_data)} rows")

    # Create new workbook
    print("\n2. Creating workbook structure...")
    wb = Workbook()

    # Remove default sheet
    if 'Sheet' in wb.sheetnames:
        wb.remove(wb['Sheet'])

    # Create sheets
    vpc_calc_sheet = wb.create_sheet('VPC Calculator', 0)
    iks_calc_sheet = wb.create_sheet('IKS Calculator', 1)
    roks_calc_sheet = wb.create_sheet('ROKS Calculator', 2)
    vpc_profiles_sheet = wb.create_sheet('_VPC_Profiles', 3)
    vpc_os_sheet = wb.create_sheet('_OS_Pricing', 4)
    worker_nodes_sheet = wb.create_sheet('_Worker_Nodes', 5)

    print("   ✓ Created 6 sheets")

    # Populate data sheets
    print("\n3. Populating data sheets...")

    # VPC Profiles data
    for r_idx, row in enumerate(dataframe_to_rows(vpc_profiles, index=False, header=True), 1):
        for c_idx, value in enumerate(row, 1):
            vpc_profiles_sheet.cell(row=r_idx, column=c_idx, value=value)
    print(f"   ✓ VPC Profiles: {len(vpc_profiles)} rows")

    # OS Pricing data
    for r_idx, row in enumerate(dataframe_to_rows(vpc_os, index=False, header=True), 1):
        for c_idx, value in enumerate(row, 1):
            vpc_os_sheet.cell(row=r_idx, column=c_idx, value=value)
    print(f"   ✓ OS Pricing: {len(vpc_os)} rows")

    # Worker Nodes data
    for r_idx, row in enumerate(dataframe_to_rows(k8s_data, index=False, header=True), 1):
        for c_idx, value in enumerate(row, 1):
            worker_nodes_sheet.cell(row=r_idx, column=c_idx, value=value)
    print(f"   ✓ Worker Nodes: {len(k8s_data)} rows")

    # Create VPC Calculator
    print("\n4. Creating VPC Calculator...")
    create_vpc_calculator(vpc_calc_sheet, vpc_profiles, vpc_os)

    # Create IKS Calculator
    print("\n5. Creating IKS Calculator...")
    create_iks_calculator(iks_calc_sheet, k8s_data, min_nodes=1)

    # Create ROKS Calculator
    print("\n6. Creating ROKS Calculator...")
    create_roks_calculator(roks_calc_sheet, k8s_data, min_nodes=2)

    # Save workbook
    output_file = 'ibm_cloud_pricing_calculator.xlsx'
    wb.save(output_file)
    print(f"\n✅ Calculator saved: {output_file}")

    return output_file


def create_vpc_calculator(sheet, profiles_df, os_df):
    """Create VPC pricing calculator sheet."""

    # Set column widths
    sheet.column_dimensions['A'].width = 25
    sheet.column_dimensions['B'].width = 20
    sheet.column_dimensions['C'].width = 15
    sheet.column_dimensions['D'].width = 20
    sheet.column_dimensions['E'].width = 15

    # Header styling
    header_fill = PatternFill(start_color='366092', end_color='366092', fill_type='solid')
    header_font = Font(bold=True, color='FFFFFF', size=14)

    # Title
    sheet['A1'] = 'IBM Cloud VPC Instance Calculator'
    sheet['A1'].font = Font(bold=True, size=16, color='366092')
    sheet.merge_cells('A1:E1')

    # Section headers
    row = 3
    sheet[f'A{row}'] = 'Instance Configuration'
    sheet[f'A{row}'].font = Font(bold=True, size=12, color='366092')

    # Column headers
    row = 4
    headers = ['Item', 'Selection', 'Quantity', 'Hourly Cost', 'Total/Hour']
    for col, header in enumerate(headers, 1):
        cell = sheet.cell(row=row, column=col, value=header)
        cell.fill = header_fill
        cell.font = Font(bold=True, color='FFFFFF')
        cell.alignment = Alignment(horizontal='center', vertical='center')

    # Profile selection
    row = 5
    sheet[f'A{row}'] = 'Server Profile'
    sheet[f'B{row}'] = ''  # Dropdown will be here
    sheet[f'C{row}'] = 1
    sheet[f'D{row}'] = ''  # VLOOKUP formula
    sheet[f'E{row}'] = ''  # Quantity * Hourly Cost

    # Add profile dropdown
    profile_list = '"' + ','.join(profiles_df['name'].astype(str).tolist()[:50]) + '"'  # Limit to 50 for validation
    dv_profile = DataValidation(type="list", formula1=profile_list, allow_blank=False)
    dv_profile.error = 'Please select a valid profile'
    dv_profile.errorTitle = 'Invalid Profile'
    sheet.add_data_validation(dv_profile)
    dv_profile.add(f'B{row}')

    # Add VLOOKUP for profile price
    sheet[f'D{row}'] = f'=IFERROR(INDEX(_VPC_Profiles!$H:$H,MATCH(B{row},_VPC_Profiles!$A:$A,0)),"")'
    sheet[f'E{row}'] = f'=IF(D{row}="","",VALUE(SUBSTITUTE(D{row},"$",""))*C{row})'

    # Operating System (only add if OS data exists)
    if len(os_df) > 0:
        row = 6
        sheet[f'A{row}'] = 'Operating System'
        sheet[f'B{row}'] = ''  # Dropdown will be here
        sheet[f'C{row}'] = ''  # Uses same qty as profile
        sheet[f'D{row}'] = ''  # VLOOKUP formula
        sheet[f'E{row}'] = ''  # vCPU * OS cost * qty

        # Add OS dropdown
        os_list = '"' + ','.join(os_df['name'].astype(str).tolist()[:30]) + '"'
        dv_os = DataValidation(type="list", formula1=os_list, allow_blank=True)
        dv_os.error = 'Please select a valid OS'
        dv_os.errorTitle = 'Invalid OS'
        sheet.add_data_validation(dv_os)
        dv_os.add(f'B{row}')

        # Add VLOOKUP for OS price (per vCPU)
        sheet[f'C{row}'] = f'=C5'  # Same quantity as profile
        sheet[f'D{row}'] = f'=IFERROR(INDEX(_OS_Pricing!$C:$C,MATCH(B{row},_OS_Pricing!$A:$A,0)),"")'

        # Get vCPU count from profile
        vcpu_lookup = f'IFERROR(INDEX(_VPC_Profiles!$C:$C,MATCH(B5,_VPC_Profiles!$A:$A,0)),0)'
        sheet[f'E{row}'] = f'=IF(D{row}="","",VALUE(SUBSTITUTE(D{row},"$",""))*{vcpu_lookup}*C{row})'

    # Total row
    row = 8
    sheet[f'A{row}'] = 'TOTAL'
    sheet[f'A{row}'].font = Font(bold=True, size=12)
    # Sum profile and OS rows if OS exists, otherwise just profile
    sum_range = 'E5:E6' if len(os_df) > 0 else 'E5:E5'
    sheet[f'E{row}'] = f'=SUM({sum_range})'
    sheet[f'E{row}'].font = Font(bold=True, size=12)
    sheet[f'E{row}'].number_format = '$0.00'

    # Monthly estimate
    row = 9
    sheet[f'A{row}'] = 'Monthly Estimate (730 hrs)'
    sheet[f'A{row}'].font = Font(bold=True)
    sheet[f'E{row}'] = f'=E8*730'
    sheet[f'E{row}'].font = Font(bold=True, size=12, color='366092')
    sheet[f'E{row}'].number_format = '$#,##0.00'

    # Instructions
    row = 11
    sheet[f'A{row}'] = 'Instructions:'
    sheet[f'A{row}'].font = Font(bold=True, size=11)

    instructions = [
        '1. Select a server profile from the dropdown',
        '2. Adjust quantity if needed',
        '3. Select an operating system (optional)',
        '4. Total cost will be calculated automatically'
    ]

    for i, instruction in enumerate(instructions, 1):
        sheet[f'A{row + i}'] = instruction

    # Format currency cells
    rows_to_format = [5, 6] if len(os_df) > 0 else [5]
    for r in rows_to_format:
        sheet[f'D{r}'].number_format = '$0.00'
        sheet[f'E{r}'].number_format = '$0.00'

    print("   ✓ VPC Calculator created")


def create_iks_calculator(sheet, k8s_df, min_nodes=1):
    """Create IKS pricing calculator sheet."""

    # Set column widths
    sheet.column_dimensions['A'].width = 25
    sheet.column_dimensions['B'].width = 25
    sheet.column_dimensions['C'].width = 12
    sheet.column_dimensions['D'].width = 12
    sheet.column_dimensions['E'].width = 15
    sheet.column_dimensions['F'].width = 15

    # Header styling
    header_fill = PatternFill(start_color='366092', end_color='366092', fill_type='solid')
    header_font = Font(bold=True, color='FFFFFF')

    # Title
    sheet['A1'] = f'IBM Kubernetes Service (IKS) Calculator - Min {min_nodes} node(s)'
    sheet['A1'].font = Font(bold=True, size=16, color='366092')
    sheet.merge_cells('A1:F1')

    # Section: Base Worker Pool
    row = 3
    sheet[f'A{row}'] = 'Base Worker Pool'
    sheet[f'A{row}'].font = Font(bold=True, size=12, color='366092')

    # Column headers
    row = 4
    headers = ['Pool Name', 'Worker Flavor', 'Nodes/Zone', 'Zones', 'Total Nodes', 'Total/Hour']
    for col, header in enumerate(headers, 1):
        cell = sheet.cell(row=row, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center')

    # Base pool
    row = 5
    sheet[f'A{row}'] = 'default'
    sheet[f'B{row}'] = ''  # Worker flavor dropdown
    sheet[f'C{row}'] = min_nodes  # Min nodes per zone
    sheet[f'D{row}'] = 3  # Default 3 zones for HA
    sheet[f'E{row}'] = f'=C{row}*D{row}'  # Total nodes
    sheet[f'F{row}'] = f'=IF(B{row}="","",VALUE(SUBSTITUTE(INDEX(_Worker_Nodes!$I:$I,MATCH(B{row},_Worker_Nodes!$A:$A,0)),"$",""))*E{row})'

    # Add worker flavor dropdown for base pool
    flavor_list = '"' + ','.join(k8s_df['flavor'].astype(str).tolist()[:50]) + '"'
    dv_flavor = DataValidation(type="list", formula1=flavor_list, allow_blank=False)
    dv_flavor.error = 'Please select a valid worker flavor'
    dv_flavor.errorTitle = 'Invalid Flavor'
    sheet.add_data_validation(dv_flavor)
    dv_flavor.add(f'B{row}')

    # Section: Additional Worker Pools
    row = 7
    sheet[f'A{row}'] = 'Additional Worker Pools (Optional)'
    sheet[f'A{row}'].font = Font(bold=True, size=12, color='366092')

    # Column headers for additional pools
    row = 8
    for col, header in enumerate(headers, 1):
        cell = sheet.cell(row=row, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center')

    # Additional pools (5 slots)
    for i in range(5):
        row = 9 + i
        sheet[f'A{row}'] = f'pool-{i+1}'
        sheet[f'B{row}'] = ''  # Worker flavor dropdown
        sheet[f'C{row}'] = ''  # Nodes per zone
        sheet[f'D{row}'] = 3  # Default 3 zones
        sheet[f'E{row}'] = f'=IF(C{row}="","",C{row}*D{row})'
        sheet[f'F{row}'] = f'=IF(B{row}="","",VALUE(SUBSTITUTE(INDEX(_Worker_Nodes!$I:$I,MATCH(B{row},_Worker_Nodes!$A:$A,0)),"$",""))*E{row})'

        # Add dropdown for each additional pool
        dv_flavor_add = DataValidation(type="list", formula1=flavor_list, allow_blank=True)
        sheet.add_data_validation(dv_flavor_add)
        dv_flavor_add.add(f'B{row}')

    # Total row
    row = 15
    sheet[f'A{row}'] = 'TOTAL'
    sheet[f'A{row}'].font = Font(bold=True, size=12)
    sheet[f'E{row}'] = f'=SUM(E5,E9:E13)'
    sheet[f'E{row}'].font = Font(bold=True)
    sheet[f'F{row}'] = f'=SUM(F5,F9:F13)'
    sheet[f'F{row}'].font = Font(bold=True, size=12)
    sheet[f'F{row}'].number_format = '$0.00'

    # Monthly estimate
    row = 16
    sheet[f'A{row}'] = 'Monthly Estimate (730 hrs)'
    sheet[f'A{row}'].font = Font(bold=True)
    sheet.merge_cells(f'A{row}:E{row}')
    sheet[f'F{row}'] = f'=F15*730'
    sheet[f'F{row}'].font = Font(bold=True, size=12, color='366092')
    sheet[f'F{row}'].number_format = '$#,##0.00'

    # Instructions
    row = 18
    sheet[f'A{row}'] = 'Instructions:'
    sheet[f'A{row}'].font = Font(bold=True, size=11)

    instructions = [
        f'1. Select worker flavor for base pool (minimum {min_nodes} node per zone)',
        '2. Adjust nodes per zone and number of zones',
        '3. Add additional worker pools if needed (different flavors)',
        '4. Total cost will be calculated automatically',
        '',
        'Note: Default is 3 zones for high availability'
    ]

    for i, instruction in enumerate(instructions, 1):
        sheet[f'A{row + i}'] = instruction

    # Format currency cells
    for r in range(5, 14):
        sheet[f'F{r}'].number_format = '$0.00'

    print(f"   ✓ {'IKS' if min_nodes == 1 else 'ROKS'} Calculator created")


def create_roks_calculator(sheet, k8s_df, min_nodes=2):
    """Create ROKS pricing calculator sheet (same as IKS but min 2 nodes)."""
    create_iks_calculator(sheet, k8s_df, min_nodes)

    # Update title
    sheet['A1'] = f'Red Hat OpenShift (ROKS) Calculator - Min {min_nodes} nodes/zone'
    sheet['A1'].font = Font(bold=True, size=16, color='CC0000')  # Red Hat red


if __name__ == "__main__":
    create_calculator_workbook()
