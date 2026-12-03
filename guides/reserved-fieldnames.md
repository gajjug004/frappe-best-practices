# Field names: do not use a reserved keyword like `meta`

## The rule

- Do not name a field after a `Document` attribute. The reserved names are in `frappe.model.document.RESERVED_KEYWORDS`: `doctype`, `flags`, `meta`, `permitted_fieldnames` and a few names that start with `_`.
- Check this yourself when you write DocType JSON by hand or with a script. Nothing stops a bad name on that path.

## Why

`Document.meta` is a `cached_property` that returns the DocType's `Meta`. Source: `frappe/model/document.py`, `def meta(self)`. Every cached property of `Document` goes into `RESERVED_KEYWORDS`, through `CACHED_PROPERTIES`.

- `Document.update()` and `Document.set()` skip any key in `RESERVED_KEYWORDS`. So `frappe.get_doc({"meta": "..."})` and `doc.set("meta", "...")` drop the value without an error.
- On insert, `get_valid_dict` builds the row from `doc.__dict__`. A `cached_property` stores its value in `__dict__` under its own name, so `__dict__["meta"]` is the `Meta` object. The column gets its text: `DocType (Your DocType)`.
- The DocType form refuses the name: `validate_fields` throws "fieldname cannot be set to reserved keyword". Source: `frappe/core/doctype/doctype/doctype.py`, `check_invalid_fieldnames`.
- `bench migrate` syncs DocType JSON with `doc.flags.ignore_validate = True`, so that check never runs. Source: `frappe/modules/import_file.py`, `import_doc`. A JSON file with a `meta` field migrates cleanly and the field stays broken.

We hit this in a real app: a log DocType had a `meta` field for JSON details. All 2205 rows held `DocType (Import Log Entry)`. Nothing failed, so nobody noticed.

## What we tested

On frappe `develop`, with a custom DocType that has a Small Text field `meta`:

| Check | Result |
|---|---|
| `"meta" in RESERVED_KEYWORDS` | true |
| Insert the DocType through the form path | refused: "fieldname cannot be set to reserved keyword meta" |
| Insert it with `ignore_validate`, as a JSON sync does | works, the table has a `meta` column |
| `get_doc({"meta": '{"page": 1}'}).insert()`, then read the column | `DocType (Reserved Fieldname Check)` |
| `doc.meta` after insert | the `Meta` object |
| `doc.set("meta", ...)` | ignored |
| `frappe.db.set_value(..., "meta", ...)` | the column changes, but `get_doc(...).meta` still returns the `Meta` object |

The test is `checks/verify_reserved_fieldnames.py`.

## Do

- Pick a name that says what the field holds: `details`, `payload`, `extra_data`.
- Before you add a field in JSON, check the name: `fieldname in frappe.model.document.RESERVED_KEYWORDS`.
- If a field already has a reserved name, rename it in the JSON and migrate. The old values are only the `Meta` text, so there is nothing to move.

## Do not

- Do not name a field `meta`, `flags` or `doctype`.
- Do not trust a clean `bench migrate` as proof that a fieldname is valid.
- Do not work around it with `frappe.db.set_value`. The column changes, but the document API still cannot read or write the field.

## Examples

Bad: the value is dropped on every insert.

```json
{"fieldname": "meta", "fieldtype": "Small Text", "label": "Meta (JSON)"}
```

```python
frappe.get_doc({"doctype": "Import Log Entry", "meta": json.dumps(details)}).insert()
```

Good: a plain name, and a JSON field type.

```json
{"fieldname": "details", "fieldtype": "JSON", "label": "Details"}
```

```python
frappe.get_doc({"doctype": "Import Log Entry", "details": json.dumps(details)}).insert()
```
