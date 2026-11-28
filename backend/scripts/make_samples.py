"""Generate authentic pharmaceutical demo scenarios under samples/.
Includes PDF reports (ICH Q7/Q9/Q10), Email alerts (.eml), and floor incident memos (.txt).
Everything here is synthetic and compliant with regulatory teaching standards.
"""
from __future__ import annotations

import io
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

SAMPLES = Path(__file__).resolve().parents[2] / "samples"

# ---------------------------------------------------------------------------
# 1. TEXT MEMOS / MESSAGES
# ---------------------------------------------------------------------------

MEMO_INCIDENT = """Incident memo - Stage-II Condensation, Block C. Report date: 2026-11-03.

During the exothermic coupling step of Atorvastatin Calcium Trihydrate (USP), batch AT-260901 in reactor GLR-204, the reaction mass reached 68 °C against a limit of 45 °C for about 38 minutes on 2026-11-02. Batch size is 450 kg. Deviation reference DEV-2026-0891.

SCADA showed chilled-brine flow dropping at FT-110 during the excursion. The maintenance technician found brine control valve CV-102 sticking when it was stroked after the batch.

QC reported Related Substance A at 0.42 % against NMT 0.15 %, an OOS result. The batch was placed on QA hold in ERP and the mother liquor was segregated.
"""

MEMO_SCADA = """CRITICAL SCADA DCS ALARM LOG - BLOCK B SYNTHESIS
Timestamp: 2026-11-02 14:42:15 UTC+05:30
Equipment: GLR-204 (5000L Glass Lined Reactor)
Batch: AT-260901 | Product: Atorvastatin Calcium Trihydrate (USP) | Stage: Stage-II Coupling
Tag TT-204: PV = 68.2 °C (SP = 42.0 °C, High-High Alarm Limit = 45.0 °C)
Tag FT-110 (Chilled Brine Flow): PV = 0.2 m3/h (Normal operating range = 4.5 - 6.0 m3/h)
Tag CV-102 (Pneumatic Brine Return Control Valve): Command = 100% Demand, Feedback = 28% Jammed

Shift Operator Actions:
- 14:45 Manual emergency cooling dump initiated. Nitrogen blanket maintained at 0.5 bar.
- 15:20 Exothermic excursion brought back to 43.5 °C. Total excursion duration: 38 minutes.
- Immediate Action: Batch placed on strict physical quarantine and digital QA hold in SAP. Mother liquor segregated in Receiver Tank REC-204B.
Deviation logged: DEV-2026-0891. Forwarded to Quality Assurance for formal RCA.
"""

MEMO_CHAT_CUSTOMER_COMPLAINT = """Apollo Pharmacy reported discolored capsules in Amoxicillin Capsules 500 mg. Batch number AMX240602. Manufacturing date March 2026. Expiry date February 2028. Total quantity affected is 12 bottles (1200 capsules). Customer observed yellow-brownish spotting on white capsule shells upon opening sealed amber HDPE bottles. Please log this quality complaint, initiate batch traceback, and trigger risk assessment.
"""

MEMO_MAINTENANCE_TICKET = """WORK ORDER & MAINTENANCE FAILURE LOG: WO-2026-4471
Equipment ID: CV-102 (Flowserve Kammer Pneumatic Linear Control Valve on GLR-204 Chilled Brine Line)
Incident Ref: DEV-2026-0891
Date of Inspection: 2026-11-03 08:30

Technician Findings:
1. Actuator diaphragm exhibited micro-perforations and severe stiffness due to oil/moisture contamination from instrument air line IA-LINE-04.
2. The valve stem was heavily encrusted with dried glycol-brine residue, causing mechanical seizure at 28-30% stroke.
3. Calibration Log Check: Last annual calibration and seal replacement was completed 18 months ago. Scheduled 12-month Preventive Maintenance PM-VALVE-01 was overdue by 6 months due to production scheduling holds.
Conclusion: Valve mechanical lockup caused total loss of cooling capacity during peak exotherm.
"""

MEMO_HOSPITAL_COMPLAINT = """URGENT HOSPITAL PHARMACY DEFECT NOTICE - CASE #CMP-2026-018
Complainant: Metro Central Hospital Inpatient Pharmacy
Product: Sterile Ceftriaxone Sodium for Injection USP, 1 g/vial
Batch: CTX-261104 | Expiry: Oct 2028 | Quantity: 24 vials reported
Defect: Visible translucent fibrous particulate matter observed floating upon reconstitution with sterile water for injection. Reconstitution was performed under laminar flow hood per hospital SOP.
Immediate Hospital Action: Withheld administration to patients; entire remaining ward supply (250 vials) placed in local quarantine. Demanding urgent manufacturer root cause analysis and impact evaluation.
"""

# ---------------------------------------------------------------------------
# 2. EMAIL SAMPLES (.eml)
# ---------------------------------------------------------------------------

EMAIL_SHIFT_HANDOVER = """From: Shift Supervisor <shift.supervisor@example.invalid>
To: QA Desk <qa.desk@example.invalid>
Subject: Shift handover - GLR-204 temperature excursion
Date: Tue, 03 Nov 2026 07:10:00 +0530
Importance: high
MIME-Version: 1.0
Content-Type: text/plain; charset="utf-8"

Team,

Yesterday around 3 PM during Stage-II Condensation of batch AT-260901, GLR-204 ran hot. Reaction mass touched 68 °C (limit 45 °C) for roughly 38 min. Brine flow fell off and CV-102 was not responding to the controller.

We put the batch on QA hold and segregated the mother liquor. Deviation is logged as DEV-2026-0891.

Regards,
Shift Supervisor

This e-mail and any attachments are confidential and intended solely for the addressee. If you are not the intended recipient, please delete it and notify the sender.

On Mon, 02 Nov 2026 at 18:00, Planner <planner@example.invalid> wrote:
> Please share the handover before morning.
> Thanks
"""

EMAIL_APOLLO_COMPLAINT = """From: Rajiv Sharma <quality.assurance@apollopharmacy.example.invalid>
To: Customer Quality Assurance <complaints@examplepharma.example.invalid>
Cc: Regulatory Affairs <regulatory@apollopharmacy.example.invalid>
Subject: URGENT: Product Quality Complaint - Discolored Amoxicillin 500mg - Batch AMX240602
Date: Wed, 04 Nov 2026 10:15:30 +0530
Importance: High
MIME-Version: 1.0
Content-Type: text/plain; charset="utf-8"

Dear Quality Assurance Team,

We are writing to formally report a serious product quality defect received at our regional distribution hub in Bangalore.

Product Details:
* Product Name & Strength: Amoxicillin Capsules 500 mg
* Batch / Lot Number: AMX240602
* Manufacturing Date: March 2026
* Expiry Date: February 2028
* Affected Quantity: 12 bottles (100 count each, 1200 capsules)
* Storage Condition Observed: Controlled room temperature (22 °C, 45% RH)

Description of Defect:
Upon visual inspection by our pharmacist, capsule shells inside freshly opened, induction-sealed bottles showed distinct yellowish-brown discoloration and surface mottling. The desiccant pouch was present inside the bottle, and the outer tamper-evident seal was intact.

Given the potential risk of active degradation and patient safety concerns, we have quarantined all 450 bottles from Batch AMX240602 currently held in our warehouse. 

Please acknowledge receipt, provide your formal Quality Complaint Reference Number, and advise courier instructions for sample return for chemical assay and stability evaluation.

Sincerely,

Rajiv Sharma, Lead Pharmacist
Apollo Pharmacy Healthcare Services
Bangalore Regional Central Warehouse
"""

EMAIL_CRITICAL_ESCALATION = """From: Dr. Ananya Sen <qa.head@examplepharma.example.invalid>
To: Marcus Vance <qp.approver@examplepharma.example.invalid>
Cc: Plant Operations <plant.ops@examplepharma.example.invalid>
Subject: ESCALATION: Critical Deviation DEV-2026-0891 - Batch AT-260901 Thermal Excursion & OOS
Date: Tue, 03 Nov 2026 11:45:00 +0530
Importance: High
MIME-Version: 1.0
Content-Type: text/plain; charset="utf-8"

Dear Marcus (Qualified Person),

This is a formal escalation of a Critical Deviation logged under DEV-2026-0891 regarding Atorvastatin Calcium Trihydrate (USP), Batch AT-260901 (450 kg batch size, Glass-Lined Reactor GLR-204).

Summary:
During Stage-II Condensation, reaction temperature reached 68 °C (spec: NMT 45 °C) for 38 minutes due to sudden failure of brine valve CV-102. Preliminary QC analytical results confirmed Out-of-Specification for Related Substance A at 0.42 % (USP specification: NMT 0.15 %). Total impurities stand at 0.71 % (limit: NMT 0.50 %).

Immediate Actions Taken:
1. SAP batch status locked to 'RESTRICTED - QA HOLD'.
2. Mother liquor and intermediate cake isolated in Receiver REC-204B.
3. Maintenance has verified actuator diaphragm tear on CV-102.

We are launching a comprehensive 5-Whys and Fishbone root cause analysis. Please review the preliminary deviation file and initiate the Qualified Person review gate.

Best regards,

Dr. Ananya Sen
Head of Quality Assurance & Regulatory Compliance
Example Pharma Active Pharmaceutical Ingredients Manufacturing Unit
"""

EMAIL_SUPPLIER_ALERT = """From: Global Solvents Quality Unit <techservice@globalsolvents.example.invalid>
To: Incoming QA Materials <rawmaterials.qa@examplepharma.example.invalid>
Subject: QUALITY ALERT: Trace Peroxide Excursion in Isopropanol (IPA) Lot IPA-8834
Date: Mon, 02 Nov 2026 09:20:00 +0530
Importance: High
MIME-Version: 1.0
Content-Type: text/plain; charset="utf-8"

Dear Valued Customer,

We are issuing an urgent proactive quality notification regarding Isopropanol Electronic / Pharma Grade Lot IPA-8834, dispatched to your site on 25-Oct-2026 (Delivery Order DO-99214, 20 drums, 3,200 kg).

During our post-packaging retain testing, Lot IPA-8834 exhibited elevated peroxide content of 32 ppm (Specification: NMT 10 ppm) due to UV stabilizer degradation in storage tank TK-402.

If this lot has been staged for production, please immediately withhold use in oxidative-sensitive synthetic steps. Kindly confirm consumption status and notify our quality department.

Warm regards,
Technical Quality Directorate
Global Solvents Specialty Chemicals Ltd.
"""

# ---------------------------------------------------------------------------
# 3. PDF SAMPLES (ICH Q7 / Q9 / Q10 Standard)
# ---------------------------------------------------------------------------

def _footer(c, doc):
    c.setFont("Helvetica", 8)
    c.drawString(20 * mm, 12 * mm, "Example Pharma GxP Quality System - Synthetic Investigation Document")
    c.drawRightString(190 * mm, 12 * mm, f"Page {doc.page}")

def build_oos_pdf(path: Path) -> None:
    styles = getSampleStyleSheet()
    body, head = styles["BodyText"], styles["Heading2"]

    doc = SimpleDocTemplate(str(path), pagesize=A4, title="OOS Investigation Report - DEV-2026-0891")
    grid = TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("BACKGROUND", (0, 0), (-1, 0), colors.whitesmoke),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
    ])
    flow = [
        Paragraph("Out-of-Specification (OOS) Investigation Report", styles["Title"]),
        Table([["Field", "Value"],
               ["Deviation Ref", "DEV-2026-0891"],
               ["API Name", "Atorvastatin Calcium Trihydrate"],
               ["Pharmacopoeial Grade", "USP"],
               ["Batch No.", "AT-260901"],
               ["Manufacturing Stage", "Stage-II Condensation"],
               ["Equipment", "GLR-204 (Glass Lined Reactor)"],
               ["Batch Size", "450 kg"],
               ["Date of Occurrence", "2026-11-02"],
               ["Date of Detection", "2026-11-02"],
               ["Incident Source", "Production & In-Process QC"],
               ["Severity", "Critical (OOS Impurity Excursion)"]],
              colWidths=[55 * mm, 105 * mm], style=grid),
        Spacer(1, 10),
        Paragraph("1. Incident Summary & Immediate Containment", head),
        Paragraph("During the exothermic coupling step in reactor GLR-204, the internal reaction mass reached 68 °C against a validated process limit of 45 °C for 38 minutes on 2026-11-02. SCADA chilled-brine flow dropped to near zero at flow transmitter FT-110. Batch AT-260901 was immediately placed on QA hold in SAP and the mother liquor was segregated in Receiver REC-204B.", body),
        Spacer(1, 10),
        Paragraph("2. QC Analytical Results & Defect Analysis", head),
        Table([["Test Parameter", "Specification", "Observed Result", "Disposition"],
               ["Assay (HPLC)", "98.0 % - 102.0 %", "98.6 %", "PASS"],
               ["Related Substance A", "NMT 0.15 %", "0.42 %", "OOS (FAIL)"],
               ["Total Impurities", "NMT 0.50 %", "0.71 %", "OOS (FAIL)"],
               ["Water Content (KF)", "NMT 0.50 % w/w", "0.32 % w/w", "PASS"]],
              colWidths=[50 * mm, 40 * mm, 35 * mm, 35 * mm], style=grid),
        PageBreak(),
        Paragraph("3. Mechanical & Root Cause Findings", head),
        Paragraph("Post-incident mechanical stroking of chilled brine valve CV-102 confirmed mechanical sticking at 28-30% travel. Physical inspection of pneumatic positioner found moisture condensation in air line IA-LINE-04. Scheduled preventive maintenance PM-VALVE-01 was overdue by 6 months.", body),
        Spacer(1, 10),
        Paragraph("4. Recommended Corrective & Preventive Actions (CAPA)", head),
        Table([["CAPA ID", "Action Type", "Action Description", "Target Days", "Owner"],
               ["CAPA-01", "Corrective (CA)", "Replace actuator diaphragm and rebuild valve CV-102", "7 days", "Maintenance"],
               ["CAPA-02", "Preventive (PA)", "Install coalescing desiccant filter on IA-LINE-04", "30 days", "Plant Engineering"],
               ["CAPA-03", "Preventive (PA)", "Audit SAP PM overdue alerts across all critical vessels", "45 days", "Quality Assurance"]],
              colWidths=[25 * mm, 35 * mm, 65 * mm, 25 * mm, 20 * mm], style=grid),
    ]
    doc.build(flow, onFirstPage=_footer, onLaterPages=_footer)


def build_bioburden_pdf(path: Path) -> None:
    styles = getSampleStyleSheet()
    body, head = styles["BodyText"], styles["Heading2"]

    doc = SimpleDocTemplate(str(path), pagesize=A4, title="Sterile API Deviation Report - DEV-2026-0945")
    grid = TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("BACKGROUND", (0, 0), (-1, 0), colors.whitesmoke),
    ])
    flow = [
        Paragraph("Sterile API Manufacturing Deviation Report", styles["Title"]),
        Table([["Field", "Value"],
               ["Deviation Ref", "DEV-2026-0945"],
               ["API Name", "Ceftriaxone Sodium (Sterile Bulk API)"],
               ["Pharmacopoeial Grade", "USP / Ph. Eur."],
               ["Batch No.", "CTX-261104"],
               ["Manufacturing Stage", "Lyophilization & Aseptic Crystallization"],
               ["Equipment", "Freeze Dryer FD-101 / Aseptic Isolator ISO-03"],
               ["Batch Size", "250 kg"],
               ["Date of Event", "2026-11-01"],
               ["Incident Source", "Microbiology Quality Control"],
               ["Severity", "Critical (Sterile Barrier Integrity)"]],
              colWidths=[55 * mm, 105 * mm], style=grid),
        Spacer(1, 10),
        Paragraph("1. Incident Synopsis", head),
        Paragraph("During final stage aseptic lyophilization of sterile Ceftriaxone Sodium batch CTX-261104, in-process bioburden monitoring of freeze dryer condenser chamber revealed 18 CFU/100 mL against an alert limit of NMT 1 CFU/100 mL. Routine differential pressure across HEPA filter H-12 dropped from 125 Pa to 40 Pa. Batch CTX-261104 was rejected from sterile supply chain and placed in quarantine.", body),
        Spacer(1, 10),
        Paragraph("2. Environmental & Microbiological In-Process Data", head),
        Table([["Sampling Point", "Parameter", "Action Limit", "Observed Value", "Status"],
               ["FD-101 Chamber Air", "Bioburden", "NMT 1 CFU / m3", "14 CFU / m3", "ACTION EXCEEDED"],
               ["Condenser Drain", "Microbial Count", "NMT 1 CFU / 100mL", "18 CFU / 100mL", "ACTION EXCEEDED"],
               ["HEPA-H12 Diff Pressure", "DP Monitor", "100 - 150 Pa", "40 Pa", "OUT OF RANGE"]],
              colWidths=[45 * mm, 35 * mm, 35 * mm, 30 * mm, 25 * mm], style=grid),
        PageBreak(),
        Paragraph("3. Causal & Containment Actions", head),
        Paragraph("DOP smoke integrity test of HEPA filter H-12 revealed a torn silicone perimeter gasket, allowing unfiltered mechanical room air bypass into the sterile plenum. Immediate containment: Lyophilizer FD-101 isolated, decontamination cycle VHP (Vaporized Hydrogen Peroxide) scheduled.", body),
        Spacer(1, 10),
        Paragraph("4. Corrective and Preventive Actions (CAPA)", head),
        Table([["CAPA ID", "Type", "Action Description", "Target Days", "Owner"],
               ["CAPA-B01", "CA", "Replace HEPA H-12 gasket and execute full DOP recertification", "7 days", "HVAC Validation"],
               ["CAPA-B02", "PA", "Implement semi-annual gasket elastomeric degradation inspection", "30 days", "Maintenance"],
               ["CAPA-B03", "PA", "Update Cleanroom BMS to trigger automatic isolator interlock on DP drop", "60 days", "Automation Engineering"]],
              colWidths=[25 * mm, 25 * mm, 75 * mm, 25 * mm, 20 * mm], style=grid),
    ]
    doc.build(flow, onFirstPage=_footer, onLaterPages=_footer)


def build_particulate_pdf(path: Path) -> None:
    styles = getSampleStyleSheet()
    body, head = styles["BodyText"], styles["Heading2"]

    doc = SimpleDocTemplate(str(path), pagesize=A4, title="Foreign Particulate Deviation - DEV-2026-0932")
    grid = TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("BACKGROUND", (0, 0), (-1, 0), colors.whitesmoke),
    ])
    flow = [
        Paragraph("Foreign Particulate Matter Deviation Report", styles["Title"]),
        Table([["Field", "Value"],
               ["Deviation Ref", "DEV-2026-0932"],
               ["API Name", "Pantoprazole Sodium Sesquihydrate"],
               ["Pharmacopoeial Grade", "USP"],
               ["Batch No.", "PX-260455"],
               ["Manufacturing Stage", "Stage-IV Vacuum Drying & Milling"],
               ["Equipment", "RCVD-310 (Rotary Cone Vacuum Dryer)"],
               ["Batch Size", "320 kg"],
               ["Date of Event", "2026-10-21"],
               ["Incident Source", "Cleanroom Milling Operators"],
               ["Severity", "Major (Particulate Contamination)"]],
              colWidths=[55 * mm, 105 * mm], style=grid),
        Spacer(1, 10),
        Paragraph("1. Description of Deviation", head),
        Paragraph("During final packaging sifting of Pantoprazole Sodium batch PX-260455 after unloading from Rotary Cone Vacuum Dryer RCVD-310, cleanroom operators noticed dark black specks on the 40-mesh vibrating sieve screen. Unloading was immediately aborted, and all drums (Drums 1 through 8, total 320 kg) were tagged and quarantined.", body),
        Spacer(1, 10),
        Paragraph("2. Analytical Chemistry & FTIR Identification", head),
        Table([["Sample", "Technique", "Identified Chemical Composition", "Match Confidence"],
               ["Black Particle #1", "FTIR Spectroscopy", "Virgin PTFE (Polytetrafluoroethylene)", "99.4 % Match"],
               ["Black Particle #2", "SEM-EDX Microscopy", "Fluorocarbon polymer with Carbon black", "98.7 % Match"]],
              colWidths=[40 * mm, 45 * mm, 55 * mm, 30 * mm], style=grid),
        PageBreak(),
        Paragraph("3. Mechanical Root Cause Investigation", head),
        Paragraph("Inspection inside RCVD-310 identified the drive trunnion mechanical shaft seal had experienced dry-run friction due to lack of vacuum purge lubrication, resulting in shredding of the PTFE lip seal directly into the dried API cake.", body),
        Spacer(1, 10),
        Paragraph("4. CAPA Program", head),
        Table([["CAPA ID", "Type", "Action Description", "Target Days", "Owner"],
               ["CAPA-P01", "CA", "Replace RCVD-310 trunnion lip seal with FDA-compliant USP Class VI seal", "10 days", "Maintenance"],
               ["CAPA-P02", "PA", "Install differential pressure sensor across trunnion purge line to detect dry runs", "45 days", "Instrumentation"]],
              colWidths=[25 * mm, 25 * mm, 80 * mm, 25 * mm, 20 * mm], style=grid),
    ]
    doc.build(flow, onFirstPage=_footer, onLaterPages=_footer)


def build_scanned_pdf(path: Path) -> None:
    """Image-only PDF: exercises the OCR path (Scenario C)."""
    import pypdfium2 as pdfium
    from reportlab.lib.utils import ImageReader

    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(25 * mm, 270 * mm, "DEVIATION REPORT: DEV-2026-0932 (SCANNED COPY)")
    c.setFont("Helvetica", 11)
    lines = [
        "Product: Pantoprazole Sodium USP",
        "Batch: PX-260455 in Dryer RCVD-310",
        "Occurrence Date: 2026-10-21",
        "Observation: Dark foreign particles observed on the 40-mesh sieve screen.",
        "Immediate Containment: 320 kg quarantined under QA Hold Tag #Q-8812.",
        "Maintenance observation: Trunnion mechanical seal PTFE degradation.",
    ]
    for i, line in enumerate(lines):
        c.drawString(25 * mm, (250 - i * 10) * mm, line)
    c.save()

    image = pdfium.PdfDocument(buffer.getvalue())[0].render(scale=2.5).to_pil()
    out = canvas.Canvas(str(path), pagesize=A4)
    out.drawImage(ImageReader(image), 0, 0, width=A4[0], height=A4[1])
    out.save()


def main() -> None:
    SAMPLES.mkdir(exist_ok=True)

    # 1. Text Memos & Messages
    (SAMPLES / "Incident_Memo.txt").write_text(MEMO_INCIDENT, encoding="utf-8")
    (SAMPLES / "Control_Room_SCADA_Alarm_Memo.txt").write_text(MEMO_SCADA, encoding="utf-8")
    (SAMPLES / "Customer_Complaint_Quick_Chat.txt").write_text(MEMO_CHAT_CUSTOMER_COMPLAINT, encoding="utf-8")
    (SAMPLES / "Floor_Technician_Mechanical_Failure_Note.txt").write_text(MEMO_MAINTENANCE_TICKET, encoding="utf-8")
    (SAMPLES / "Hospital_Pharmacy_Particulate_Complaint.txt").write_text(MEMO_HOSPITAL_COMPLAINT, encoding="utf-8")

    # 2. Email Files (.eml)
    (SAMPLES / "Shift_Handover.eml").write_text(EMAIL_SHIFT_HANDOVER, encoding="utf-8", newline="\n")
    (SAMPLES / "Customer_Complaint_Apollo_Pharmacy.eml").write_text(EMAIL_APOLLO_COMPLAINT, encoding="utf-8", newline="\n")
    (SAMPLES / "QA_Critical_Deviation_Escalation.eml").write_text(EMAIL_CRITICAL_ESCALATION, encoding="utf-8", newline="\n")
    (SAMPLES / "Supplier_Material_Excursion_Alert.eml").write_text(EMAIL_SUPPLIER_ALERT, encoding="utf-8", newline="\n")

    # 3. PDF Files
    build_oos_pdf(SAMPLES / "OOS_Report.pdf")
    build_oos_pdf(SAMPLES / "Sample_API_Thermal_Excursion_OOS.pdf")
    build_bioburden_pdf(SAMPLES / "Sample_Sterile_API_Bioburden_Deviation.pdf")
    build_particulate_pdf(SAMPLES / "Sample_Particulate_Contamination_Report.pdf")
    build_scanned_pdf(SAMPLES / "Scanned_Deviation.pdf")

    print(f"All authentic pharmaceutical samples successfully written to {SAMPLES}")


if __name__ == "__main__":
    main()
