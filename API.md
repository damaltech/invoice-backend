# Invoice management API — frontend reference

Base URL for all endpoints: **`/api/`** (e.g. `http://localhost:8000/api/users/`).

## Conventions

| Topic | Detail |
|--------|--------|
| **JSON** | Default for bodies. Use `Content-Type: application/json`. |
| **Multipart** | Use `multipart/form-data` when uploading a **quotation logo** (`logo` file field) together with other fields. |
| **Auth** | Currently **AllowAny** — no token required unless you change server settings later. |
| **Media / logos** | Uploaded files are stored under **`/media/`** (e.g. `http://localhost:8000/media/quotation_logos/2026/03/…`). In development (`DEBUG`), Django serves these URLs. |

### List pagination

`GET` on collection URLs returns:

```json
{
  "count": 120,
  "next": "http://localhost:8000/api/products/?page=2",
  "previous": null,
  "results": []
}
```

Page size: **50**. Use `?page=2`, etc.

- **IDs:** integers unless noted.
- **Decimals:** often returned as strings (e.g. `"99.50"`).

---

## Users

| Method | URL |
|--------|-----|
| `GET` | `/api/users/` |
| `POST` | `/api/users/` |
| `GET` | `/api/users/{id}/` |
| `PUT` / `PATCH` | `/api/users/{id}/` |
| `DELETE` | `/api/users/{id}/` |

### Fields

| Field | Type | Notes |
|-------|------|--------|
| `id` | integer | Read-only |
| `email` | string | Unique |
| `name` | string | |
| `role` | string | `admin` \| `sales` \| `accountant` |
| `created_at` | datetime | Read-only |
| `password` | string | Write-only; optional on create |
| `groups` | integer[] | Group **ids** (Django auth groups) |
| `user_permissions` | integer[] | Permission **ids** (direct; optional) |

On **`PATCH`**, omit `groups` or `user_permissions` if you are not changing them. Send **`[]`** to clear.

### Example

```json
{
  "email": "user@example.com",
  "name": "Jane Doe",
  "role": "sales",
  "password": "secret",
  "groups": [1],
  "user_permissions": []
}
```

---

## Permissions (read-only)

Django **Permission** rows (for building UIs or assigning to users/groups).

| Method | URL |
|--------|-----|
| `GET` | `/api/permissions/` |
| `GET` | `/api/permissions/{id}/` |

### Query

| Parameter | Example |
|-----------|---------|
| `app_label` | `?app_label=invoicing` |
| `model` | `?model=invoice` |

### Response fields

| Field | Type |
|-------|------|
| `id` | integer |
| `name` | string |
| `codename` | string |
| `app_label` | string |
| `model` | string |

---

## Groups

| Method | URL |
|--------|-----|
| `GET` / `POST` | `/api/groups/` |
| `GET` / `PUT` / `PATCH` / `DELETE` | `/api/groups/{id}/` |

### Fields

| Field | Type |
|-------|------|
| `id` | integer (read-only) |
| `name` | string (unique) |
| `permissions` | integer[] — permission ids |

### Example

```json
{
  "name": "Sales",
  "permissions": [12, 15, 18]
}
```

---

## Customers

| Method | URL |
|--------|-----|
| `GET` / `POST` | `/api/customers/` |
| `GET` / `PUT` / `PATCH` / `DELETE` | `/api/customers/{id}/` |

### Fields

`id`, `name`, `phone`, `email`, `address` (see earlier examples in your integration).

---

## Products

| Method | URL |
|--------|-----|
| `GET` / `POST` | `/api/products/` |
| `GET` / `PUT` / `PATCH` / `DELETE` | `/api/products/{id}/` |

### Fields

`id`, `name`, `description`, `price`, `tax_percent`.

---

## Quotations

| Method | URL | Description |
|--------|-----|-------------|
| `GET` | `/api/quotations/` | List |
| `POST` | `/api/quotations/` | Create (JSON or multipart if uploading **logo**) |
| `GET` | `/api/quotations/{id}/` | Detail + `items` |
| `PUT` / `PATCH` | `/api/quotations/{id}/` | Update (see **nested `items`** below) |
| `DELETE` | `/api/quotations/{id}/` | Delete |
| `POST` | `/api/quotations/{id}/convert-to-invoice/` | Convert → invoice |

### Status

`draft` \| `sent` \| `accepted`

### Header & print fields (quotation)

| Field | Type | Notes |
|-------|------|--------|
| `total_amount` | decimal | **Read-only** (sum of line items). |
| `note` | string | e.g. “Prices are negotiable…” |
| `issuer_address` | string | Company address on print |
| `issuer_phone` | string | |
| `issuer_email` | string | |
| `logo` | file / URL | **Write:** upload file (`multipart`). **Read:** absolute URL string or `null`. |

### Logo upload (frontend)

1. **Option A:** `POST` or `PATCH` **`multipart/form-data`**: include `logo` (file) plus other fields (`quotation_number`, `customer`, `date`, …). Nested `items` as JSON in multipart is awkward; often you **create** the quotation with JSON first, then **`PATCH`** with multipart **only** for `logo`.
2. **Option B:** Create quotation without logo, then `PATCH /api/quotations/{id}/` with `Content-Type: multipart/form-data` and field `logo` = file.

Use **PNG/JPEG** (etc.). **SVG** may fail (`ImageField` + Pillow).

### List (`GET /api/quotations/`)

Includes: `note`, `issuer_*`, **`logo`** (URL or null), plus core fields.

### Detail / nested lines

| Field | Type |
|-------|------|
| `items` | array of **quotation line** objects (below) |

### Quotation line (`items[]` and `/api/quotation-items/`)

| Field | Type | Notes |
|-------|------|--------|
| `product` | integer | Required |
| `quantity` | integer | ≥ 1 |
| `unit_price` | decimal | Optional; defaults from product |
| `tax_rate` | decimal | Optional; defaults from product |
| `plan_label` | string | e.g. “Yearly”, “Monthly” (Plan column) |
| `line_description` | string | Longer line text (System description) |
| `product_name` | string | Read-only |
| `plan_display` | string | Read-only: `plan_label` or fallback `product.name` |
| `description_display` | string | Read-only: `line_description` or fallback `product.description` |
| `line_total` | decimal | Read-only |

### `PATCH` / `PUT` and nested `items`

- If the body **does not** include **`items`**, only quotation header/print fields are updated; **existing lines are unchanged**.
- If the body **includes `items`**, existing lines are **removed** and replaced by the new array (full replace). Send the complete new list of lines.

`total_amount` cannot be set manually; it is recalculated from lines.

### Create example (JSON)

```json
{
  "quotation_number": "DS2361-23",
  "customer": 1,
  "date": "2026-03-25",
  "status": "draft",
  "note": "Note: Prices are negotiable depending on project requirements and agreement with the client.",
  "issuer_address": "Macruuf, Buloxubay Banadir, Mogadishu-Somalia",
  "issuer_phone": "+252770269393",
  "issuer_email": "damaltech5@gmail.com",
  "items": [
    {
      "product": 1,
      "plan_label": "Yearly",
      "line_description": "Dental Clinic Management System:",
      "quantity": 1,
      "unit_price": "60.00",
      "tax_rate": "0"
    }
  ]
}
```

### Convert to invoice

`POST /api/quotations/{id}/convert-to-invoice/`

Requires `status === "accepted"`. Body:

```json
{
  "invoice_number": "INV-2025-042",
  "date": "2026-03-26"
}
```

**201** with full invoice; line **`plan_label`** / **`line_description`** are copied to invoice lines.

---

## Quotation items

| Method | URL |
|--------|-----|
| CRUD | `/api/quotation-items/` … `/api/quotation-items/{id}/` |

**Query:** `?quotation=5` — filter by quotation id.

---

## Invoices

Same CRUD pattern as `/api/invoices/`.

- **`total_amount`:** read-only.
- **`PATCH`/`PUT` with `items`:** same **replace-all** behavior as quotations when `items` is present.

Invoice lines include **`plan_label`**, **`line_description`**, **`plan_display`**, **`description_display`** (same idea as quotation lines).

---

## Invoice items

**Query:** `?invoice=8`

---

## Payments

**Query:** `?invoice=8`

---

## Print formats (HTML/CSS templates)

Stored layouts for printing (e.g. quotation PDF/HTML).

| Method | URL |
|--------|-----|
| CRUD | `/api/print-formats/` … `/api/print-formats/{id}/` |

### Fields

| Field | Type |
|-------|------|
| `name` | string |
| `document_type` | `invoice` \| `quotation` \| `generic` |
| `is_default` | boolean — only one default per `document_type` is kept server-side |
| `html` | string |
| `css` | string |
| `created_at` / `updated_at` | read-only |

### Query

| Example | Effect |
|---------|--------|
| `?document_type=quotation` | Filter |
| `?default=true` | Only default for that type (combine with `document_type` as needed) |

### Frontend: template picker (recommended UX)

Use a **dropdown** (`<select>`) with one `<option>` per template (`value` = template **`id`**, label = **`name`**, append “— Default” if **`is_default`**). Prefer this over **radio lists** (noisy when you have several templates) or **range sliders** (unclear).

Load options from `GET /api/print-formats/?document_type=quotation` (or `invoice`). On Print, use the selected template’s **`html`** and **`css`**.

Example (dropdown only): **`frontend/examples/PrintQuotationTemplateModal.tsx`** in this repo.

---

## Errors

Typical **400** validation:

```json
{
  "email": ["This field must be unique."]
}
```

Convert quotation:

```json
{
  "detail": "Only accepted quotations can be converted to an invoice."
}
```

---

## API root

`GET /api/` returns browsable links to list endpoints.
