import sys

import frappe

site = sys.argv[1]
frappe.init(site=site, sites_path=".")
frappe.connect()
frappe.set_user("Administrator")

DOCTYPE = "Delete DocType Check"


def check(label, ok):
	print(("PASS " if ok else "FAIL ") + label)


def make_doctype():
	frappe.get_doc(
		{
			"doctype": "DocType",
			"name": DOCTYPE,
			"module": "Custom",
			"custom": 1,
			"autoname": "hash",
			"fields": [{"fieldname": "message", "fieldtype": "Data", "label": "Message"}],
			"permissions": [{"role": "System Manager", "read": 1, "write": 1, "create": 1}],
		}
	).insert()
	frappe.get_doc({"doctype": DOCTYPE, "message": "kept"}).insert()
	frappe.db.commit()


try:
	make_doctype()
	check("the table exists before the delete", frappe.db.table_exists(DOCTYPE))

	frappe.delete_doc("DocType", DOCTYPE, force=True)
	frappe.db.commit()
	check("the DocType record is gone", not frappe.db.exists("DocType", DOCTYPE))
	left = frappe.db.table_exists(DOCTYPE, cached=False)
	check("delete_doc leaves the table behind", left)
	if left:
		rows = frappe.db.sql(f"select message from `tab{DOCTYPE}`", pluck=True)
		check(f"and its rows stay in it ({rows})", rows == ["kept"])

	frappe.db.sql_ddl(f"DROP TABLE IF EXISTS `tab{DOCTYPE}`")
	check("DROP TABLE removes it", not frappe.db.table_exists(DOCTYPE, cached=False))
finally:
	frappe.db.rollback()
	if frappe.db.exists("DocType", DOCTYPE):
		frappe.delete_doc("DocType", DOCTYPE, force=True)
	frappe.db.sql_ddl(f"DROP TABLE IF EXISTS `tab{DOCTYPE}`")
	frappe.db.commit()
	frappe.destroy()
