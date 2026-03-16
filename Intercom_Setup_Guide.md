# Intercom setup — Billing taxonomy & playbook

Use this to implement the billing issue taxonomy and solutions playbook in Intercom: **tags**, **saved replies**, and **inbox rules**.

---

## 1. Conversation tags to create

Create these in **Settings → Inbox → Tags** (or **Workspace settings → Tags**). Use one **bucket tag** per conversation; add a **sub-tag** when it helps reporting.

### Bucket tags (primary — use for reporting & routing)

| Tag name | Bucket | Use when |
|----------|--------|----------|
| `billing-invoice` | A | Any invoice question, remittance, refund, or billing inquiry |
| `billing-setup` | B | New tenant, W-9, portal, vendor/ACH setup |
| `billing-subscription` | C | Add/remove pass, cancellation, autopay |
| `billing-parker` | D | Parker: rates, dispute, update plate/email/card, receipt, validation |
| `billing-tenant` | E | Tenant: portal login, onboarding, reports |
| `billing-operator` | F | Operator/property: reports, incident |
| `billing-other` | G | Out of scope, no action, specify in notes |

### Sub-tags (optional — for deeper reporting)

| Tag name | Parent bucket | Use when |
|----------|----------------|----------|
| `invoice-details` | billing-invoice | Customer wants charge breakdown |
| `invoice-duplicate` | billing-invoice | Duplicate or double-charge concern |
| `invoice-revise` | billing-invoice | Adjust/revise invoice or credit |
| `invoice-pdf-link` | billing-invoice | Can’t open PDF / link expired |
| `invoice-not-received` | billing-invoice | Didn’t get invoice / billing contact |
| `invoice-remittance` | billing-invoice | They’re just sending payment notice (no ask) |
| `setup-new-tenant` | billing-setup | W-9, portal login, first-time setup |
| `setup-vendor` | billing-setup | PaymentWorks, ACH, landlord forms |
| `sub-add-remove-pass` | billing-subscription | Add or remove monthly pass(es) |
| `sub-cancel` | billing-subscription | Cancellation / will not renew |
| `sub-autopay` | billing-subscription | Autopay or update card |
| `parker-rates` | billing-parker | Monthly pass rate / discount question |
| `parker-dispute` | billing-parker | Charge dispute / “I’m monthly” |
| `parker-update-profile` | billing-parker | Update plate, email, or card |
| `tenant-portal` | billing-tenant | Portal login / password reset |
| `tenant-report` | billing-tenant | Request report (parkers, validations) |

**Naming:** Intercom allows letters, numbers, and hyphens. Keep tags lowercase and short so they’re easy to type and filter.

---

## 2. Saved replies (macros)

Create **Saved replies** in Intercom (**Inbox → Saved replies** or from the composer). Name them so agents can find them quickly; paste or adapt the text from **Billing_Solutions_Playbook.md**.

### Naming convention

Use a short prefix + intent, e.g. **Billing – [intent]**.

### Suggested saved replies

| Saved reply name | When to use | Content (paste from playbook) |
|------------------|-------------|------------------------------|
| **Billing – Invoice details** | Charge breakdown requested | Playbook A1 → “Charge details / explanation” |
| **Billing – Duplicate invoice** | “Double charged” / similar invoice | Playbook A1 → “Duplicate / similar invoice” |
| **Billing – Revise/credit** | Adjust invoice or credit | Playbook A1 → “Revise / adjust / credit” |
| **Billing – PDF/link expired** | Can’t open PDF or link expired | Playbook A1 → “PDF won’t open / link expired” |
| **Billing – Invoice not received** | Missing invoice / billing contact | Playbook A1 → “Invoice not received” + “Wrong recipient / routing” |
| **Billing – Command Center access** | No Command Center / portal access | Playbook A1 → “No Command Center access” (exact wording from data) |
| **Billing – PO / new PO** | PO on invoice / depleted PO | Playbook A1 → “PO number / depleted PO” |
| **Billing – Service fee** | Question about service fee | Playbook A1 → “Service fee question” |
| **Billing – Remittance received** | They sent payment notice | Playbook A2 → “Remittance” (short reply) |
| **Billing – Refund processed** | After processing refund | Playbook A4 |
| **Billing – Unknown charge** | “What is this charge?” | Playbook A5 |
| **Billing – W-9** | W-9 request | Playbook B1 → W-9 |
| **Billing – Portal login** | Portal / login / never received | Playbook B1 → Portal login + E1 (reset link) |
| **Billing – Vendor / PaymentWorks** | PaymentWorks / vendor registration | Playbook B2 → PaymentWorks |
| **Billing – ACH wet signature** | Landlord needs wet-signed ACH | Playbook B2 → Landlord/ACH |
| **Billing – Add pass confirmed** | After adding parker/vehicle | Playbook C1–C2 → Add |
| **Billing – Remove pass + revised invoice** | After removing pass(es) | Playbook C1–C2 → Remove (with revised invoice line) |
| **Billing – Cancellation confirmed** | After processing cancel | Playbook C3 |
| **Billing – Autopay / update card** | How to update card or enable autopay | Playbook C4 (command.vendpark.io) |
| **Billing – Parker rates** | Monthly rate / discount / access card | Playbook D1 |
| **Billing – Parker dispute** | “Charged but I’m monthly” / legit email | Playbook D2 |
| **Billing – Reset password link sent** | After sending portal reset | Playbook E1 (from data) |
| **Billing – Report attached** | After sending report | Playbook E3 / F1 |

Add **placeholders** where agents must fill in (e.g. `[invoice #]`, `[email]`, `[amount]`) and remind the team to replace them before sending.

---

## 3. Inbox rules (optional auto-tagging)

Use **Inbox rules** to suggest or apply tags when certain words appear. Go to **Settings → Inbox → Inbox rules** (or **Automation**).

**Rule logic:** *When* **Conversation is created** or **First message received** *and* **Message content contains** [keywords] *then* **Add tag** [tag].

### Suggested rules (keyword → tag)

| If message contains (any) | Add tag | Notes |
|---------------------------|---------|--------|
| `remittance`, `ACH payment`, `we paid on`, `payment has been made` | `invoice-remittance` | Often no reply needed |
| `duplicate`, `double charg`, `same invoice` | `invoice-duplicate` | |
| `revise`, `adjusted`, `remove charge`, `credit back` | `invoice-revise` | |
| `can't open`, `link expired`, `PDF` | `invoice-pdf-link` | |
| `have not received`, `missing invoice`, `billing contact` | `invoice-not-received` | |
| `Command Center`, `don't have access`, `portal access` | `billing-invoice` (+ manual: Command Center reply) | |
| `W-9`, `W9` | `setup-new-tenant` | |
| `portal login`, `reset password`, `forgot password` | `tenant-portal` or `setup-new-tenant` | |
| `PaymentWorks`, `vendor registration` | `setup-vendor` | |
| `add vehicle`, `add parker`, `add monthly pass`, `remove parker`, `remove pass` | `sub-add-remove-pass` | |
| `cancel`, `will not renew`, `do not charge` | `sub-cancel` | |
| `autopay`, `update credit card`, `update card`, `payment method` | `sub-autopay` | |
| `military discount`, `price change`, `monthly rate` | `parker-rates` | |
| `charged but I'm monthly`, `wrong charge`, `dispute` | `parker-dispute` | |

**Tip:** Use **Add tag** only (don’t auto-assign or send) so agents confirm the tag and pick the right saved reply. You can add a second action like **Assign to [Billing team]** for tags `billing-invoice`, `billing-setup`, `billing-subscription` if you use teams.

---

## 4. Quick reference in the inbox

Share this with the team so they can tag and reply in one place:

- **Tags:** Always add one bucket tag (`billing-invoice`, `billing-setup`, etc.). Add a sub-tag when it fits.
- **Saved replies:** Search by “Billing –” and the intent (e.g. “Billing – Command Center”, “Billing – Autopay”).
- **Placeholders:** Replace `[invoice #]`, `[email]`, `[amount]`, `[date]` before sending.
- **Links:** command.vendpark.io | invoices@vendpark.io | support@vendpark.io | +1 888-965-3793

---

## 5. Where things live

| In this folder | Purpose |
|----------------|---------|
| **Billing_Issue_Type_Taxonomy.md** | Full buckets, sub-types, current → proposed mapping |
| **Billing_Solutions_Playbook.md** | Full response text for each category (source for saved replies) |
| **Intercom_Setup_Guide.md** | This file — Intercom tags, saved replies, inbox rules |

After you create the tags and first few saved replies in Intercom, you can refine names or add more sub-tags based on what your team uses most.
