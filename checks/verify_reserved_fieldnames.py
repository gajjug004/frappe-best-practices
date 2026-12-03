import sys

import frappe
from frappe.model.document import RESERVED_KEYWORDS

site = sys.argv[1]
frappe.init(site=site, sites_path=".")
frappe.connect()
frappe.set_user("Administrator")

DOCTYPE = "Reserved Fieldname Check"


def check(label, ok):
	print(("PASS " if ok else "FAIL ") + label)


def doctype(**flags):
	doc = frappe.get_doc(
		{
			"doctype": "DocType",
			"name": DOCTYPE,
			"module": "Custom",
			"custom": 1,
			"autoname": "hash",
			"fields": [
				{"fieldname": "message", "fieldtype": "Data", "label": "Message"},
				{"fieldname": "meta", "fieldtype": "Small Text", "label": "Meta"},
			],
			"permissions": [{"role": "System Manager", "read": 1, "write": 1, "create": 1}],
		}
	)
	doc.flags.update(flags)
	return doc


try:
	print("reserved fieldnames:", ", ".join(sorted(RESERVED_KEYWORDS)))
	check("'meta' is a reserved keyword", "meta" in RESERVED_KEYWORDS)

	try:
		doctype().insert()
		check("the DocType form refuses a field named 'meta'", False)
	except frappe.ValidationError as error:
		check(f"the DocType form refuses a field named 'meta' ({error})", True)
	frappe.db.rollback()

	# What a JSON sync on migrate does: frappe/modules/import_file.py sets ignore_validate.
	doctype(ignore_validate=True).insert()
	check("a DocType synced from JSON keeps the 'meta' field", frappe.db.has_column(DOCTYPE, "meta"))

	row = frappe.get_doc({"doctype": DOCTYPE, "message": "hi", "meta": '{"page": 1}'}).insert()
	stored = frappe.db.get_value(DOCTYPE, row.name, "meta")
	print("stored meta:", repr(stored))
	check("insert drops the value and stores the Meta object's text", stored == f"DocType ({DOCTYPE})")
	check("doc.meta is the Meta object, not the field", isinstance(row.meta, frappe.model.meta.Meta))

	row.set("meta", '{"page": 2}')
	check("doc.set('meta', ...) is ignored", isinstance(row.meta, frappe.model.meta.Meta))

	frappe.db.set_value(DOCTYPE, row.name, "meta", '{"page": 3}')
	check(
		"frappe.db.set_value writes the column, but get_doc cannot read it back",
		frappe.db.get_value(DOCTYPE, row.name, "meta") == '{"page": 3}'
		and isinstance(frappe.get_doc(DOCTYPE, row.name).meta, frappe.model.meta.Meta),
	)
finally:
	frappe.db.rollback()
	if frappe.db.exists("DocType", DOCTYPE):
		frappe.delete_doc("DocType", DOCTYPE, ignore_permissions=True, force=True)
	frappe.db.commit()
	frappe.db.sql_ddl(f"drop table if exists `tab{DOCTYPE}`")
	frappe.destroy()
