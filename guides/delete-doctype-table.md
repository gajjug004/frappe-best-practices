# Removing a DocType: `delete_doc` leaves its table behind

## The rule

- When you remove a DocType from an app, write a patch that deletes the DocType record and then drops its table.
- `frappe.delete_doc("DocType", name)` alone does not drop the table.

## Why

`delete_doc` for a DocType deletes the DocType record, its fields and permissions, Custom Fields that point to it as a table, its global search rows and, in developer mode, its controller folder. It never runs `DROP TABLE`. Source: `frappe/model/delete_doc.py`, the `if doctype == "DocType":` branch.

- So the old table and every row in it stay in the database after the patch runs. The data you meant to delete is still there, and the table shows up in backups.
- Frappe drops tables only when it uninstalls an app. Source: `frappe/installer.py`, `DROP TABLE IF EXISTS`.

We hit this in a real app: a patch removed two chat DocTypes with `delete_doc`. The DocType records went away, but both tables and all their rows stayed.

## What we tested

On frappe `develop`, with a custom DocType that has one row:

| Check | Result |
|---|---|
| `frappe.delete_doc("DocType", name, force=True)` | the DocType record is gone |
| `frappe.db.table_exists(name, cached=False)` after it | true |
| Rows in the table after it | still there |
| `frappe.db.sql_ddl("DROP TABLE IF EXISTS ...")` | the table is gone |

The test is `checks/verify_delete_doctype.py`.

## Do

- In a `post_model_sync` patch, call `frappe.delete_doc("DocType", name, ignore_missing=True, force=True)`, then `frappe.db.sql_ddl(f"DROP TABLE IF EXISTS `tab{name}`")`.
- Pass `cached=False` to `frappe.db.table_exists` when you check right after a drop.

## Do not

- Do not trust a missing DocType record as proof that the data is gone.

## Examples

Bad: the record goes, the table and its rows stay.

```python
def execute():
	frappe.delete_doc("DocType", "Chat Message", ignore_missing=True, force=True)
```

Good: the record and the table both go.

```python
def execute():
	for doctype in ("Chat Message", "Chat Session"):
		frappe.delete_doc("DocType", doctype, ignore_missing=True, force=True)
		frappe.db.sql_ddl(f"DROP TABLE IF EXISTS `tab{doctype}`")
```
