"""Schema for the Rose & Crumb café system: 45 related tables.

Every table gets an automatic integer `id` primary key. Columns are declared
with the helpers below, and foreign keys point at other tables with F().
"""


def T(name, required=False, max=120):
    """Text column with a maximum length."""
    return (name, "text", required, {"max": max})


def I(name, required=False, min=None, max=None):
    """Whole-number column."""
    return (name, "int", required, {"min": min, "max": max})


def R(name, required=False, min=None, max=None):
    """Decimal-number column."""
    return (name, "real", required, {"min": min, "max": max})


def D(name, required=False):
    """Date column (YYYY-MM-DD)."""
    return (name, "date", required, {})


def DT(name, required=False):
    """Date and time column."""
    return (name, "datetime", required, {})


def B(name):
    """Yes/no column."""
    return (name, "bool", False, {})


def C(name, choices, required=False):
    """One value from a fixed list."""
    return (name, "choice", required, {"choices": choices})


def F(name, ref, required=False):
    """Foreign key to the `id` column of table `ref`."""
    return (name, "fk", required, {"ref": ref})


TABLES = {
    # ---- Lookups (11) ----
    "menu_categories": [T("name", True, 40), I("sort_order", min=0)],
    "allergens": [T("name", True, 40)],
    "units": [T("name", True, 20)],
    "payment_methods": [T("name", True, 40)],
    "order_statuses": [T("name", True, 40)],
    "staff_roles": [T("name", True, 40), R("hourly_rate", min=0)],
    "table_areas": [T("name", True, 40)],
    "discount_types": [T("name", True, 40)],
    "cancellation_reasons": [T("name", True, 80)],
    "loyalty_tiers": [T("name", True, 40), I("min_points", min=0)],
    "tags": [T("name", True, 40)],

    # ---- Inventory (8) ----
    "ingredients": [T("name", True, 60), F("unit", "units", True), R("reorder_level", min=0)],
    "ingredient_allergens": [F("ingredient", "ingredients", True), F("allergen", "allergens", True)],
    "suppliers": [T("name", True, 80), T("phone", max=30), T("email", max=120)],
    "supplier_ingredients": [
        F("supplier", "suppliers", True), F("ingredient", "ingredients", True), R("unit_cost", True, min=0),
    ],
    "supplier_contacts": [
        F("supplier", "suppliers", True), T("full_name", True, 80), T("phone", max=30), T("role", max=60),
    ],
    "purchase_orders": [
        F("supplier", "suppliers", True), D("placed_on", True),
        C("status", ["draft", "sent", "received"], True),
    ],
    "purchase_order_items": [
        F("purchase_order", "purchase_orders", True), F("ingredient", "ingredients", True),
        R("quantity", True, min=0), R("unit_cost", True, min=0),
    ],
    "stock_movements": [
        F("ingredient", "ingredients", True), R("quantity_change", True), T("reason", True, 120),
        DT("moved_on", True),
    ],

    # ---- Menu (10) ----
    "menu_items": [
        T("name", True, 60), F("category", "menu_categories", True), R("price", True, min=1, max=10000),
        T("description", max=200), B("available"),
    ],
    "menu_item_allergens": [F("menu_item", "menu_items", True), F("allergen", "allergens", True)],
    "menu_item_tags": [F("menu_item", "menu_items", True), F("tag", "tags", True)],
    "menu_item_variants": [
        F("menu_item", "menu_items", True), T("label", True, 40), R("price_delta", min=-100, max=100),
    ],
    "modifier_groups": [T("name", True, 60), I("max_choices", min=1)],
    "modifiers": [F("group", "modifier_groups", True), T("name", True, 60), R("price", min=0, max=100)],
    "menu_item_modifier_groups": [
        F("menu_item", "menu_items", True), F("modifier_group", "modifier_groups", True),
    ],
    "recipes": [F("menu_item", "menu_items", True), T("notes", max=300)],
    "recipe_ingredients": [
        F("recipe", "recipes", True), F("ingredient", "ingredients", True),
        R("quantity", True, min=0), F("unit", "units", True),
    ],
    "menu_specials": [
        F("menu_item", "menu_items", True), R("special_price", True, min=0), D("starts_on"), D("ends_on"),
    ],

    # ---- Staff (7) ----
    "staff_members": [
        T("full_name", True, 80), F("role", "staff_roles", True), T("phone", max=30), D("hired_on"), B("active"),
    ],
    "shifts": [DT("starts_at", True), DT("ends_at", True)],
    "staff_shifts": [F("staff_member", "staff_members", True), F("shift", "shifts", True)],
    "timesheets": [F("staff_member", "staff_members", True), DT("clock_in", True), DT("clock_out")],
    "training_courses": [T("title", True, 80), R("hours", min=0)],
    "staff_training": [
        F("staff_member", "staff_members", True), F("course", "training_courses", True), D("completed_on"),
    ],

    "staff_leave_requests": [
        F("staff_member", "staff_members", True), D("starts_on", True), D("ends_on", True),
        C("status", ["Pending", "Approved", "Declined"], True),
    ],

    # ---- Customers (5) ----
    "customers": [T("full_name", True, 80), T("phone", max=30), T("email", max=120), D("joined_on")],
    "customer_addresses": [
        F("customer", "customers", True), T("line1", True, 120), T("city", True, 60), T("postal_code", max=20),
    ],
    "loyalty_accounts": [
        F("customer", "customers", True), F("tier", "loyalty_tiers"), I("points", True, min=0),
    ],
    "loyalty_transactions": [
        F("loyalty_account", "loyalty_accounts", True), I("points", True), T("reason", True, 120),
        DT("occurred_on", True),
    ],
    "reviews": [
        F("customer", "customers", True), F("menu_item", "menu_items", True),
        I("rating", True, min=1, max=5), T("comment", max=500),
    ],

    # ---- Orders and seating (9) ----
    "cafe_tables": [T("label", True, 20), I("seats", True, min=1, max=20), F("area", "table_areas", True)],
    "reservations": [
        F("customer", "customers", True), F("cafe_table", "cafe_tables", True),
        I("party_size", True, min=1, max=20), DT("starts_at", True),
    ],
    "orders": [
        F("status", "order_statuses", True), F("customer", "customers"), F("cafe_table", "cafe_tables"),
        F("staff_member", "staff_members"), DT("created_at", True),
        F("cancellation_reason", "cancellation_reasons"),
    ],
    "order_items": [
        F("order", "orders", True), F("menu_item", "menu_items", True),
        I("quantity", True, min=1, max=50), R("unit_price", True, min=0),
    ],
    "order_item_modifiers": [F("order_item", "order_items", True), F("modifier", "modifiers", True)],
    "payments": [
        F("order", "orders", True), F("method", "payment_methods", True), R("amount", True, min=0),
        DT("paid_at", True),
    ],
    "discounts": [F("discount_type", "discount_types", True), T("code", True, 30), R("value", True, min=0)],
    "order_discounts": [F("order", "orders", True), F("discount", "discounts", True)],
    "kitchen_tickets": [
        F("order", "orders", True), C("station", ["Bar", "Kitchen", "Bakery"], True),
        C("status", ["Queued", "Making", "Ready", "Collected"], True), DT("sent_at", True), DT("ready_at"),
    ],
}

# Sections used to group the tables on the home page. Same order as TABLES.
GROUPS = {
    "Lookups": ["menu_categories", "allergens", "units", "payment_methods", "order_statuses",
                "staff_roles", "table_areas", "discount_types", "cancellation_reasons", "loyalty_tiers", "tags"],
    "Inventory": ["ingredients", "ingredient_allergens", "suppliers", "supplier_ingredients",
                  "purchase_orders", "purchase_order_items", "stock_movements", "supplier_contacts"],
    "Menu": ["menu_items", "menu_item_allergens", "menu_item_variants", "modifier_groups", "modifiers",
             "menu_item_modifier_groups", "recipes", "recipe_ingredients", "menu_specials", "menu_item_tags"],
    "Staff": ["staff_members", "shifts", "staff_shifts", "timesheets", "training_courses", "staff_training", "staff_leave_requests"],
    "Customers": ["customers", "customer_addresses", "loyalty_accounts", "loyalty_transactions", "reviews"],
    "Orders": ["cafe_tables", "reservations", "orders", "order_items", "order_item_modifiers",
               "payments", "discounts", "order_discounts", "kitchen_tickets"],
}

# Starter rows for the lookup tables so the forms have choices on first run.
SEED = {
    "menu_categories": [("Pastries", 1), ("Cakes", 2), ("Coffee", 3), ("Tea", 4), ("Cold drinks", 5)],
    "allergens": [("Gluten",), ("Dairy",), ("Eggs",), ("Nuts",), ("Soy",)],
    "units": [("gram",), ("millilitre",), ("piece",)],
    "payment_methods": [("Cash",), ("Card",), ("Mobile wallet",)],
    "order_statuses": [("Open",), ("Preparing",), ("Served",), ("Paid",), ("Cancelled",)],
    "staff_roles": [("Barista",), ("Baker",), ("Cashier",), ("Manager",)],
    "table_areas": [("Indoor",), ("Terrace",), ("Garden",)],
    "discount_types": [("Percent off",), ("Fixed amount",)],
    "cancellation_reasons": [("Customer changed mind",), ("Out of stock",), ("Duplicate order",)],
    "loyalty_tiers": [("Bronze", 0), ("Silver", 200), ("Gold", 500)],
    "tags": [("Vegan",), ("Gluten-free",), ("Seasonal",), ("Best seller",)],
}
