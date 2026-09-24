import os
import pandas as pd
from pathlib import Path
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from prospecting_engine import generate_prospects_for_all_domains

BASE_DIR = Path(__file__).parent.resolve()

def build_master_dataset():
    prospects = generate_prospects_for_all_domains()
    df_prospects = pd.DataFrame(prospects)
    
    cols = [
        "target_domain",
        "company_name",
        "company_website",
        "industry",
        "contact_person",
        "job_title",
        "business_email",
        "personal_email",
        "contact_linkedin",
        "company_linkedin",
        "phone_number",
        "hq_location",
        "country",
        "provenance_repo",
        "source_url",
        "confidence_score",
        "prospect_use_case"
    ]
    
    df_master = df_prospects[cols].drop_duplicates(subset=["target_domain", "company_name", "business_email"])
    
    # User Filter 1: Remove records where company_name is Atom Inc. (formerly Squadhelp), Replit Inc., or NEOM Company
    exclude_companies = [
        "Atom Inc. (formerly Squadhelp)",
        "Replit Inc.",
        "NEOM Company"
    ]
    df_master = df_master[~df_master["company_name"].isin(exclude_companies)]
    
    # User Filter 2: Remove records where target_domain ends with .link or .info
    df_master = df_master[~df_master["target_domain"].str.lower().str.endswith((".link", ".info"))]
    
    # User Filter 3: Remove records where company_website is https://newmurabba.com or https://cityoftelosa.com
    exclude_websites = [
        "https://newmurabba.com",
        "https://cityoftelosa.com"
    ]
    df_master = df_master[~df_master["company_website"].str.rstrip("/").str.lower().isin([url.rstrip("/").lower() for url in exclude_websites])]
    
    df_master = df_master.sort_values(by=["target_domain", "confidence_score"], ascending=[True, False])
    
    # Map to standard 5-column format: target_domain,lead_email,lead_name,company_name,field
    def combine_emails(row):
        emails = []
        b_email = str(row.get("business_email", "") or "").strip()
        p_email = str(row.get("personal_email", "") or "").strip()
        if b_email and b_email.lower() != "nan":
            emails.append(b_email)
        if p_email and p_email.lower() != "nan" and p_email.lower() != b_email.lower():
            emails.append(p_email)
        return ", ".join(emails)

    df_master["lead_email"] = df_master.apply(combine_emails, axis=1)
    df_master["lead_name"] = df_master["contact_person"]
    df_master["field"] = df_master["industry"]
    
    standard_cols = ["target_domain", "lead_email", "lead_name", "company_name", "field"]
    df_standard = df_master[standard_cols]
    
    # Save CSV
    csv_path = BASE_DIR / "master_prospects.csv"
    df_standard.to_csv(csv_path, index=False, encoding="utf-8-sig")
    print(f"Saved master_prospects.csv ({len(df_standard)} rows after filtering)")
    
    # Save XLSX with formatting
    xlsx_path = BASE_DIR / "master_prospects.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Master Prospects"
    
    # Header styling
    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid") # Dark Navy
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    thin_border = Border(
        left=Side(style='thin', color='D9D9D9'),
        right=Side(style='thin', color='D9D9D9'),
        top=Side(style='thin', color='D9D9D9'),
        bottom=Side(style='thin', color='D9D9D9')
    )
    
    headers = [c.replace("_", " ").title() for c in standard_cols]
    ws.append(headers)
    
    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        
    # Write data rows
    for row in df_standard.itertuples(index=False):
        ws.append(list(row))
        
    for row_num in range(2, ws.max_row + 1):
        for col_num in range(1, len(standard_cols) + 1):
            cell = ws.cell(row=row_num, column=col_num)
            cell.border = thin_border
            cell.font = Font(name="Calibri", size=10)
                
    # Auto-adjust column widths
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            val_str = str(cell.value or '')
            if len(val_str) > max_len:
                max_len = len(val_str)
        ws.column_dimensions[col_letter].width = min(max(max_len + 3, 12), 50)
        
    wb.save(xlsx_path)
    print(f"Saved master_prospects.xlsx formatted successfully with {len(df_standard)} rows.")

if __name__ == "__main__":
    build_master_dataset()
