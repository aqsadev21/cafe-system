# Rose & Crumb: café system (50 tables)

A Flask app with a SQLite database of 50 related tables for running a café: menu and recipes,
inventory and suppliers, staff and shifts, customers and loyalty, and orders, payments and seating.

## Setup

```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
python app.py
```

Open http://127.0.0.1:5000. The database file `cafe.db` is created on first run, and the
11 lookup tables are filled with starter values (categories, allergens, units, payment methods,
order statuses, staff roles, table areas, discount types, cancellation reasons, loyalty tiers, tags).

## Structure

- `schema.py`: all 50 table definitions, the groups used on the home page, and the starter data.
- `app.py`: one generic set of CRUD routes that works for every table:

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | Home page: all tables grouped, with record counts |
| GET | `/t/<table>/` | List records in a table |
| GET, POST | `/t/<table>/new` | Add a record |
| GET, POST | `/t/<table>/<id>/edit` | Edit a record |
| POST | `/t/<table>/<id>/delete` | Delete a record |

- `templates/`: base layout, home page, list page, and form page.

## Notes
- Foreign keys are enforced. Deleting a record that other records refer to is blocked with a message.
- Validation runs on the server for every field type: text length, numbers and ranges, dates, choice lists, and foreign keys.
- Successful changes use Post/Redirect/Get.
- Database access uses Python's built-in `sqlite3` module.
