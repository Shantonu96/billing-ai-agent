# Billing Support — Solutions Playbook by Issue Type

**Purpose:** Standard responses and resolution steps for each billing issue category, based on how the team has responded in the dataset and support best practices. Use for macros, training, and consistency.

**Data source:** Billing Inbound Raw Data - 03_13_26 - Summary.csv (Support Request Type = Column D). Team response language is inferred from Source Body where Vend Park replies appear in thread.

---

## Bucket A: Invoices & Payments

### A1. Billing: Invoice Concern

| Sub-type | What customer says | What to do | Suggested response / solution |
|----------|--------------------|------------|-------------------------------|
| **Charge details / explanation** | “Can you provide details of the charges?” “What is this charge for?” | Pull invoice; list line items (monthly pass, validations, additions, service fee). If validation, attach or reference validation report. | “Thank you for reaching out. Your invoice includes [list line items]. [If validations:] A detailed validations report is sent separately / I’ve attached the report for [month]. If you need a breakdown by plate or date, I can provide that.” |
| **Duplicate / similar invoice** | “This looks similar to invoice #…” “Double charged” | Check for duplicate invoice or overlapping period. If duplicate: void/cancel duplicate, confirm correct invoice. If not duplicate: explain difference (e.g. different period or line items). | “I’ve reviewed the account. [Invoice #X] covers [period/description]; [Invoice #Y] covers [different period]. They are not duplicates. [If actual duplicate:] I’ve voided the duplicate invoice #X. Please pay only #Y.” |
| **Revise / adjust / credit** | “Adjust invoice to reflect two spots,” “Remove charge for [name],” “Credit back June” | Verify eligibility (e.g. duplicate pass removed, validation due to system issue). Issue credit or revised invoice; resend. | “I’ve [adjusted the invoice / applied a credit] for [reason]. [Revised invoice attached / You’ll receive an updated invoice within 24 hours]. Please pay the revised amount.” |
| **PDF won’t open / link expired** | “I can’t open the PDF.” “Link expired.” | Send new invoice link (Stripe/billing portal) or PDF attachment. Remind: links can expire; use Command Center for 24/7 access. | “I’ve sent a fresh invoice link to [email]. You can also view and download invoices anytime at command.vendpark.io (Tenant Overview). If you don’t have access, reply and we’ll set it up.” |
| **Invoice not received** | “I have not received this month’s invoice.” “Make sure my email is the billing contact.” | Confirm billing email; resend invoice; add/update billing contact and CC if requested. | “I’ve confirmed your billing contact as [email] and sent the current invoice to that address. [If CC requested:] I’ve added [email] as CC for future invoices.” |
| **Wrong recipient / routing** | “Send invoices to [email] and accountspayable@…” | Update billing contact and CC in system; confirm and resend. | “Invoices are now set to go to [list emails]. I’ve sent the current invoice to those addresses.” |
| **No Command Center access** | “I do not have Command Center.” “Email linked to account is X.” | Grant or restore Command Center access for that email; send link: command.vendpark.io. | *From data:* “Business tenants can access their billing portal in the Vend Park Command Center at command.vendpark.io under the Tenant Overview page. If you do not have Command Center access, contact us and we will assist you. For questions or help, email invoices@vendpark.io.” |
| **PO number / depleted PO** | “Need PO on invoice.” “PO funds depleted, need new PO.” | Request new PO from customer’s buyer; re-issue invoice with correct PO once provided. | “Please obtain a new PO from your Buyer and send it to us. We’ll re-issue the invoice with the PO number and resubmit to AP.” |
| **Service fee question** | “What is the service fee?” “We don’t recall being charged a service fee before.” | Explain service fee per contract (e.g. %); confirm it’s in line with agreement. | “The service fee of [X%] is per our agreement for [reason, e.g. payment processing]. It appears on all invoices. If you’d like, I can send the relevant section of your agreement.” |

---

### A2. Billing: Remittance

| What customer says | What to do | Suggested response / solution |
|--------------------|------------|-------------------------------|
| Sends remittance advice, ACH notification, or “we paid on [date]” (e.g. “Invoice #X was fully paid on 12.11.2025”) | Match remittance to invoice(s); post payment in system if needed; no reply required unless discrepancy. | **If no ask:** No reply, or brief: “Thank you, we’ve received your remittance and applied it to invoice #X.” **If they’re replying to a past-due notice:** “Thank you for the update. We’ve noted payment on [date] and applied it to invoice #X. You may receive one more reminder before our system updates; no further action needed.” |

---

### A3. Invoice adjustment / revision (from Addition/Subtraction or Invoice Concern)

| What customer says | What to do | Suggested response / solution |
|--------------------|------------|-------------------------------|
| “Send us a revised invoice reflecting this change” (after add/remove pass) | Process add/remove; generate revised invoice; send and confirm effective date. | “I’ve [added/removed] [name/pass] effective [date]. Attached is the revised invoice. Please pay the revised amount.” |

---

### A4. Billing: Refund

| What customer says | What to do | Suggested response / solution |
|--------------------|------------|-------------------------------|
| Explicit refund request | Confirm eligibility (duplicate charge, overpayment, cancellation). Process refund per policy; confirm method and timing. | “I’ve processed a refund of $[X] for [reason]. It will appear on your [card/account] within [X] business days. If you have questions, reply to this email.” |

---

### A5. Billing: General Inquiry (e.g. unknown charge)

| What customer says | What to do | Suggested response / solution |
|--------------------|------------|-------------------------------|
| “What is this charge?” (with last 4 of card, amount, date) | Look up charge by card/amount/date; identify invoice or one-time charge; explain. | “The charge of $[X] on [date] is for [invoice # / monthly parking / validation at location]. [One sentence detail.] If you need a receipt, I can send it.” |

---

## Bucket B: Account & Billing Setup

### B1. Billing: New Tenant

| What customer says | What to do | Suggested response / solution |
|--------------------|------------|-------------------------------|
| W-9 request | Complete and return W-9; use correct legal name and TIN. | “Attached is our completed W-9. If your system requires a different format, let us know.” |
| Portal login / “never received portal login” | Send portal invite or reset; confirm email; brief instructions for Command Center. | “I’ve sent portal login instructions to [email]. You can access the billing portal at command.vendpark.io. If you don’t see the email, check spam or reply with the correct email and I’ll resend.” |

---

### B2. Billing: Vendor Set-up

| What customer says | What to do | Suggested response / solution |
|--------------------|------------|-------------------------------|
| PaymentWorks / vendor registration | Complete registration; verify email if required. No reply needed for automated PaymentWorks emails. | **If customer asks:** “PaymentWorks emails are automated. Complete verification within 72 hours and sign in to finish registration. If you need help, contact PaymentWorks support or us.” |
| Landlord/ACH request (e.g. JLL) – “signature not WET signed” | Provide wet-signed ACH form and W-9 as requested; resubmit. | “I’ve attached the ACH form with a wet signature and resubmitted to [contact]. You should receive confirmation from them shortly.” |

---

## Bucket C: Subscription & Pass Changes

### C1–C2. Billing: Addition/Subtraction | Parker / Tenant: Adding/Removing Monthly Pass Member

| What customer says | What to do | Suggested response / solution |
|--------------------|------------|-------------------------------|
| “Add [name], plate X, phone Y” / “Add vehicle to our profile” | Add parker/vehicle to account; confirm garage/location; send confirmation. | “I’ve added [name] / vehicle [plate] to the [location] account. They can start using the garage as of [date]. Confirmation has been sent to [email].” |
| “Remove [names] starting [month]. Send revised invoice.” | Remove parkers effective date; issue revised invoice; send. | *From data:* “I’ve removed [names] effective [date]. Attached is the revised invoice reflecting [X] passes. Please pay the revised amount.” |

---

### C3. Billing: Cancellation

| What customer says | What to do | Suggested response / solution |
|--------------------|------------|-------------------------------|
| “I will not be renewing.” “Cancel my registration.” “Do not charge for invoice #X.” | Process cancellation; stop future billing; void/waive upcoming invoice if appropriate. | “I’ve processed your cancellation effective [date]. You won’t be charged for future periods. [If they have a current invoice:] We’ve voided invoice #X; no payment needed. If you need parking again, contact us to reactivate.” |

---

### C4. Billing: Autopay

| What customer says | What to do | Suggested response / solution |
|--------------------|------------|-------------------------------|
| “Link to update credit card for future billing.” “How to put our account on autopay?” | Send link to billing portal (Command Center) where they can add/update payment method and enable autopay. | “You can update your payment method and turn on autopay in the Vend Park Command Center: command.vendpark.io → Tenant Overview → Payment methods. If you don’t have access, reply with the email you’d like on the account and I’ll send an invite.” |

---

## Bucket D: Parker / End-User

### D1. Parker: Monthly Pass Inquiry

| What customer says | What to do | Suggested response / solution |
|--------------------|------------|-------------------------------|
| “Has the price changed?” “Do you offer military discount?” “What do I do with the access card?” | Confirm current rate for location; state policy on discounts (if any); explain access card (keep for entry, or return if policy). | “Monthly parking at [location] is $[X]/month. [Discount policy if applicable.] Your access card is used for entry; please keep it. If your building has moved to license plate recognition, you may not need the card—check with property management.” |

---

### D2. Parker: Charge Inquiry/Dispute

| What customer says | What to do | Suggested response / solution |
|--------------------|------------|-------------------------------|
| “I was charged $X but I’m monthly.” “Is this email real / spam?” | Verify monthly status and LPR/keycard; if one-off charge in error, credit. Confirm that payment emails from Vend Park/Stripe are legitimate (support@vendpark.io, invoices@vendpark.io). | “Your account is set up as monthly. The $[X] charge was [reason, e.g. one-time session before pass activated]. I’ve [credited it / applied it to your next invoice]. Our payment emails come from …@vendpark.io or …@stripe.com; always reply to support@vendpark.io if unsure.” |

---

### D3–D5. Parker: Update Plate / Email / Card

| Type | What to do | Suggested response / solution |
|------|------------|-------------------------------|
| Update plate | Add/update plate in portal; confirm. | “I’ve updated the license plate to [plate]. You’re all set.” |
| Update email (invoices) | Update billing email; confirm. | “Invoices are now sent to [new email]. I’ve sent the current invoice there.” |
| Update card | Send Command Center link or secure link to update payment method. | “You can update your card at command.vendpark.io under Tenant Overview → Payment methods, or use the link I’ve sent to your email.” |

---

### D6. Parker: Receipt Request

| What to do | Suggested response / solution |
|------------|-------------------------------|
| Send receipt (from Stripe/billing system) or confirm where to download. | “I’ve attached your receipt for [invoice/transaction]. You can also download receipts from command.vendpark.io → Invoices.” |

---

### D7. Parker: Validation Inquiry

| What customer says | What to do | Suggested response / solution |
|--------------------|------------|-------------------------------|
| “How was the $X validation amount calculated?” “Supporting info on plates/dates?” | Pull validation report; send or summarize by plate, date, and rate. | “Attached is the validation detail for [month]: [summary]. The total of $X is from [e.g. X sessions over 1 hour at $Y each]. If you need a different format, say so.” |

---

## Bucket E: Tenant / B2B

### E1. Tenant: Portal Login Issue

| What customer says | What to do | Suggested response / solution |
|--------------------|------------|-------------------------------|
| “Re-issue the link; it’s expired.” | Send new password-reset or invite link to the correct email. | *From data:* “We have sent the reset password link to [email]. Please let us know if this resolved the issue. Best regards, [Support].” |

---

### E2. Tenant: Onboarding

| What customer says | What to do | Suggested response / solution |
|--------------------|------------|-------------------------------|
| “Where do we get the QR validation code?” “Can you review our process summary?” | Send QR validation code or instructions; confirm where in portal/dashboard to find it; review their process and correct if needed. | “The QR validation code is available [in Command Center / from your account manager]. I’ve [attached it / sent the link]. I reviewed your process summary—[confirm or correct one or two points]. If you’d like a live walkthrough, we can schedule a short call.” |

---

### E3. Tenant: Report Request

| What customer says | What to do | Suggested response / solution |
|--------------------|------------|-------------------------------|
| “Send the list of monthly parkers.” “Validation report for [location/tenant].” | Generate report (parkers list, validation detail); attach; send. | “Attached is [report name] for [location/period]. If you need a different date range or format, let me know.” |

---

## Bucket F: Parking Operator & Property

### F1. Parking Operator: Reports

| What customer says | What to do | Suggested response / solution |
|--------------------|------------|-------------------------------|
| “Send data report of those validating with employee QR code.” | Run report filtered by validation type/location; send. | “Attached is the report of [description] for [location/period]. If you need a different filter or format, say so.” |

---

### F3. Property Management: Incident Report

| What customer says | What to do | Suggested response / solution |
|--------------------|------------|-------------------------------|
| Gate damage, site issue | Log incident; coordinate with ops/implementations; invoice to correct party if applicable. | “Thanks for the details. I’ve logged this and [passed to our implementations team / noted for invoice to Legacy Parking]. [Contact name] will follow up on [timeline].” |

---

## Quick reference: contact and portals

- **Billing / invoices:** invoices@vendpark.io  
- **Support (general):** support@vendpark.io or +1 888-965-3793  
- **Command Center (tenant billing portal):** command.vendpark.io — view invoices, update payment method, enable autopay  

Use these in signatures and in macros so customers know where to go for future requests.

---

*Playbook derived from Billing Inbound Raw Data - 03_13_26 - Summary.csv. Update as policies and tools change.*
