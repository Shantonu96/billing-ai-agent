# Billing Support Request Type — Holistic Taxonomy & Bucketing

**Purpose:** Support Operations–ready categorization of billing-related tickets based on analysis of 622 manually tagged tickets (Column D: Support Request Type) from the last year. Use this for routing, reporting, and automation.

---

## 1. Executive Summary

| Bucket | Description | Est. % of tagged volume | Priority |
|--------|-------------|--------------------------|----------|
| **Invoices & Payments** | Invoice questions, disputes, adjustments, remittance notices | ~45% | High |
| **Account & Billing Setup** | New tenant, vendor setup, W-9, portal, ACH | ~15% | High |
| **Subscription Changes** | Add/remove passes, cancellation, autopay | ~15% | High |
| **Parker / End-User** | Monthly pass inquiries, charge disputes, validation, profile updates | ~12% | Medium |
| **Tenant / B2B** | Tenant portal, onboarding, reports, POC inquiries | ~8% | Medium |
| **Parking Operator & Property** | Reports, general inquiry, incident | ~2% | Lower |
| **Other & Unclassified** | Out of scope, marketing, no action, specify in notes | ~3% | Low |

**Note:** ~67% of rows (1,293) had no Support Request Type; consider applying this taxonomy to unclassified tickets for consistency.

---

## 2. Proposed Buckets (Holistic Categorization)

### **Bucket A: Invoices & Payments**

*Customer intent: understand, correct, or confirm something about an invoice or payment.*

| Proposed sub-type | Current category (Column D) | Count | When to use |
|-------------------|----------------------------|-------|-------------|
| **A1. Invoice concern / question** | Billing: Invoice Concern | 176 | Wrong amount, duplicate, need details, can’t open PDF, missing invoice, billing contact/email change, invoice routing, PO number, payment link expired |
| **A2. Remittance / payment notice** | Billing: Remittance | 216 | Customer/payer sends remittance advice, ACH notification, “we paid on X” — informational, no ask |
| **A3. Invoice adjustment / revision** | (subset of Invoice Concern, Addition/Subtraction) | — | Request to revise invoice (add/remove line items, correct count, remove charge, credit) |
| **A4. Refund** | Billing: Refund | 8 | Explicit refund request |
| **A5. General billing inquiry** | Billing: General Inquiry | 3 | “What is this charge?” / unknown charge |

**Recommendation:** Keep **Billing: Invoice Concern** as the main label, but add **sub-tags** (e.g. “charge details,” “duplicate,” “revise/credit,” “PDF/link issue,” “not received,” “billing contact”) for routing and deflecting with macros.

---

### **Bucket B: Account & Billing Setup**

*Customer intent: set up or fix how we bill them or how they pay us.*

| Proposed sub-type | Current category (Column D) | Count | When to use |
|-------------------|----------------------------|-------|-------------|
| **B1. New tenant onboarding** | Billing: New Tenant | 34 | Portal setup, W-9, first-time billing, “we never received portal login” |
| **B2. Vendor / payer setup** | Billing: Vendor Set-up | 19 | PaymentWorks, ACH/W-9 with landlord (e.g. JLL), wet signature, vendor registration |
| **B3. Credit / reference** | Billing: Credit Reference | 1 | Credit check, reference request |

**Recommendation:** Keep **Billing: New Tenant** and **Billing: Vendor Set-up**; use **New Tenant** for tenant-side setup and **Vendor Set-up** for payer/ACH/vendor-portal side.

---

### **Bucket C: Subscription & Pass Changes**

*Customer intent: change what is billed (who, how many, or whether to continue).*

| Proposed sub-type | Current category (Column D) | Count | When to use |
|-------------------|----------------------------|-------|-------------|
| **C1. Add/remove monthly pass (account-level)** | Billing: Addition/Subtraction | 12 | Add/remove parkers or vehicles at account level; request revised invoice |
| **C2. Add/remove monthly pass (parker/tenant request)** | Parker: Adding/Removing Monthly Pass Member; Tenant: Adding/Removing Monthly Pass Member | 20 + 14 | Same intent, different requester (parker vs tenant admin) |
| **C3. Cancellation** | Billing: Cancellation | 37 | “Cancel,” “will not renew,” “do not charge” |
| **C4. Autopay** | Billing: Autopay | 16 | Enable autopay, update card, payment link for future billing |
| **C5. Monthly add/remove vehicle** | Monthly: Add/Remove Vehicle | 1 | Single-vehicle add/remove (consider merging into C1/C2) |

**Recommendation:** Optionally merge **Parker: Adding/Removing Monthly Pass Member** and **Tenant: Adding/Removing Monthly Pass Member** into one **“Add/Remove Monthly Pass Member”** with a **Requester** field (Parker vs Tenant). Keep **Billing: Addition/Subtraction** for bulk/account-level changes and revised invoice requests.

---

### **Bucket D: Parker / End-User**

*Customer intent: individual parker — rates, charges, disputes, profile.*

| Proposed sub-type | Current category (Column D) | Count | When to use |
|-------------------|----------------------------|-------|-------------|
| **D1. Monthly pass inquiry** | Parker: Monthly Pass Inquiry | 7 | Rates, military discount, price change, what to do with access card |
| **D2. Charge inquiry / dispute** | Parker: Charge Inquiry/Dispute | 6 | “Charged but I’m monthly,” LPR/keycard issues, confirm email is not spam |
| **D3. Update plate** | Parker: Update Plate Information Request | 7 | Add/change license plate |
| **D4. Update email** | Parker: Update Email Address Request | 2 | Change email for invoices/account |
| **D5. Update card** | Parker: Update Card Information Request | 1 | Update payment method |
| **D6. Receipt request** | Parker: Receipt Request | 3 | Need receipt |
| **D7. Validation inquiry** | Parker: Validation Inquiry | 3 | How validation amount was calculated, supporting detail for validation line |
| **D8. General (non–new parker)** | Parker: General Inquiry (Non new parker) | 3 | Where to buy monthly pass, general parker questions |
| **D9. New parker** | Parker: New Parker Inquiries; New parker: Location rates / location hours | 1 + 1 | Location rates, hours, new parker signup |
| **D10. Disabled monthly pass** | Parker: Disabled Monthly Pass | 2 | Pass disabled, access issue |

**Recommendation:** Keep **Parker:** prefix for all; consider collapsing **Update Plate / Email / Card** into **“Parker: Profile Update”** with a sub-field for type.

---

### **Bucket E: Tenant / B2B (Property & Tenant Admins)**

*Customer intent: tenant or property admin — portal, reports, onboarding, validations.*

| Proposed sub-type | Current category (Column D) | Count | When to use |
|-------------------|----------------------------|-------|-------------|
| **E1. Portal login** | Tenant: Portal Login Issue | 1 | Can’t log in, reset password, expired link |
| **E2. Onboarding** | Tenant: Onboarding | 1 | Training, process clarification, QR validation code, how it works |
| **E3. Report request** | Tenant: Report Request | 4 | Request report (e.g. monthly parkers list, validation report) |
| **E4. General inquiry** | Tenant: General Inquiry; Tenant POC: Gen Inquiry | 1 + 7 | General tenant/POC questions |
| **E5. Validation creation** | Tenant: Validation Creation | 1 | Create or fix validation setup |
| **E6. Lane change for event** | Tenant: Lane Change For Event | 1 | One-off event configuration |

**Recommendation:** Keep **Tenant:** and **Tenant POC:** for reporting; consider **“Tenant: Report Request”** vs **“Parking Operator: Reports”** by requester (tenant vs operator).

---

### **Bucket F: Parking Operator & Property Management**

*Customer intent: operator or property — reporting, incidents, general.*

| Proposed sub-type | Current category (Column D) | Count | When to use |
|-------------------|----------------------------|-------|-------------|
| **F1. Reports** | Parking Operator: Reports | 3 | Validation report, data report (e.g. employee QR validation list) |
| **F2. General inquiry** | Parking Operator: General Inquiry; Property Management: General Inquiry | 1 + 1 | Operator/property question |
| **F3. Incident report** | Property Management: Incident Report | 1 | Gate damage, site issue |

---

### **Bucket G: Other & Unclassified**

| Proposed sub-type | Current category (Column D) | Count | When to use |
|-------------------|----------------------------|-------|-------------|
| **G1. Out of scope** | Other: Out of Scope | 2 | Not billing/parking support |
| **G2. No action** | No action: Marketing Email; Other: Resolved - No Support Required; Other: Abandoned Call | 1 + 1 + 1 | No reply needed |
| **G3. Specify in notes** | Other: Specify in notes | 1 | One-off; resolve and add note |
| **G4. Nest violation** | Other: Nest Violation | 1 | Internal/process |

---

## 3. Current → Proposed Mapping (Quick Reference)

| Current Support Request Type (Column D) | Proposed bucket | Proposed sub-type |
|----------------------------------------|-----------------|--------------------|
| Billing: Invoice Concern | A | A1 |
| Billing: Remittance | A | A2 |
| Billing: Refund | A | A4 |
| Billing: General Inquiry | A | A5 |
| Billing: New Tenant | B | B1 |
| Billing: Vendor Set-up | B | B2 |
| Billing: Credit Reference | B | B3 |
| Billing: Addition/Subtraction | C | C1 |
| Parker: Adding/Removing Monthly Pass Member | C | C2 |
| Tenant: Adding/Removing Monthly Pass Member | C | C2 |
| Billing: Cancellation | C | C3 |
| Billing: Autopay | C | C4 |
| Monthly: Add/Remove Vehicle | C | C5 |
| Parker: Monthly Pass Inquiry | D | D1 |
| Parker: Charge Inquiry/Dispute | D | D2 |
| Parker: Update Plate Information Request | D | D3 |
| Parker: Update Email Address Request | D | D4 |
| Parker: Update Card Information Request | D | D5 |
| Parker: Receipt Request | D | D6 |
| Parker: Validation Inquiry | D | D7 |
| Parker: General Inquiry (Non new parker) | D | D8 |
| Parker: New Parker Inquiries / New parker: Location rates / location hours | D | D9 |
| Parker: Disabled Monthly Pass | D | D10 |
| Tenant: Portal Login Issue | E | E1 |
| Tenant: Onboarding | E | E2 |
| Tenant: Report Request | E | E3 |
| Tenant: General Inquiry / Tenant POC: Gen Inquiry | E | E4 |
| Tenant: Validation Creation | E | E5 |
| Tenant: Lane Change For Event | E | E6 |
| Parking Operator: Reports | F | F1 |
| Parking Operator: General Inquiry / Property Management: General Inquiry | F | F2 |
| Property Management: Incident Report | F | F3 |
| Other: Out of Scope / No action / Specify in notes / Nest Violation | G | G1–G4 |

---

## 4. Recommendations for Support Ops

1. **Standardize on 7 buckets (A–G)** for dashboards and SLA; keep or collapse sub-types based on tooling (e.g. Zendesk/Intercom tags).
2. **Tag unclassified tickets:** Apply this taxonomy to the ~1,293 rows with blank Support Request Type (e.g. via keyword rules or a one-time review).
3. **Sub-tag Invoice Concern:** Add sub-types (details, duplicate, revise, PDF/link, not received, billing contact) to reduce handle time and enable macros.
4. **Merge add/remove pass:** Consider single category “Add/Remove Monthly Pass Member” with Requester = Parker | Tenant | Billing.
5. **Ownership:** Assign Bucket A (Invoices & Payments) and B (Setup) to Billing team; C–D to Support; E–F to Account/Operations as needed.

---

*Generated from Billing Inbound Raw Data - 03_13_26 - Summary.csv (Support Request Type = Column D).*
