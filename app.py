"""Rose & Crumb café system: a Flask CRUD app over 45 related SQLite tables.

Each table gets the same four pages (list, add, edit, delete), driven by the
table definitions in schema.py.
"""
import datetime
import math
import os
import sqlite3

from flask import Flask, abort, flash, g, redirect, render_template, request, url_for

from schema import GROUPS, SEED, TABLES

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "cafe.db")

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-me")

SQL_TYPES = {
    "text": "TEXT", "choice": "TEXT", "date": "TEXT", "datetime": "TEXT",
    "int": "INTEGER", "bool": "INTEGER", "fk": "INTEGER", "real": "REAL",
}


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def create_sql(table, cols):
    parts = ['"id" INTEGER PRIMARY KEY AUTOINCREMENT']
    for name, kind, required, opts in cols:
        part = f'"{name}" {SQL_TYPES[kind]}'
        if required:
            part += " NOT NULL"
        if kind == "fk":
            part += f' REFERENCES "{opts["ref"]}"("id")'
        parts.append(part)
    return f'CREATE TABLE IF NOT EXISTS "{table}" (\n  ' + ",\n  ".join(parts) + "\n)"


def init_db():
    db = sqlite3.connect(DATABASE)
    db.execute("PRAGMA foreign_keys = ON")
    for table, cols in TABLES.items():
        db.execute(create_sql(table, cols))
    for table, rows in SEED.items():
        if db.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0] == 0:
            names = [c[0] for c in TABLES[table][: len(rows[0])]]
            cols_sql = ", ".join(f'"{n}"' for n in names)
            marks = ", ".join("?" for _ in names)
            db.executemany(f'INSERT INTO "{table}" ({cols_sql}) VALUES ({marks})', rows)
    db.commit()
    db.close()


# ---------- helpers ----------

def get_table(table):
    if table not in TABLES:
        abort(404)
    return TABLES[table]


def pretty(name):
    return name.replace("_", " ").capitalize()


def label_column(table):
    for col in TABLES[table]:
        if col[1] in ("text", "choice"):
            return col[0]
    return None


def row_label(row, table):
    lc = label_column(table)
    if lc and row[lc]:
        return str(row[lc])
    return f"#{row['id']}"


def fk_options(db, ref):
    rows = db.execute(f'SELECT * FROM "{ref}" ORDER BY id').fetchall()
    return [(r["id"], row_label(r, ref)) for r in rows]


def check_range(value, opts):
    if opts.get("min") is not None and value < opts["min"]:
        raise ValueError(f"Must be at least {opts['min']}.")
    if opts.get("max") is not None and value > opts["max"]:
        raise ValueError(f"Must be at most {opts['max']}.")


def parse_form(db, cols, form):
    """Server-side validation. Returns (values, errors)."""
    values, errors = {}, {}
    for name, kind, required, opts in cols:
        if kind == "bool":
            values[name] = 1 if form.get(name) else 0
            continue
        raw = form.get(name, "").strip()
        if raw == "":
            if required:
                errors[name] = "This field is required."
            values[name] = None
            continue
        try:
            if kind == "text":
                if len(raw) > opts["max"]:
                    raise ValueError(f"Must be {opts['max']} characters or fewer.")
                value = raw
            elif kind == "choice":
                if raw not in opts["choices"]:
                    raise ValueError("Pick one of the listed options.")
                value = raw
            elif kind == "int":
                try:
                    value = int(raw)
                except ValueError:
                    raise ValueError("Enter a whole number.")
                check_range(value, opts)
            elif kind == "real":
                try:
                    value = round(float(raw), 2)
                except ValueError:
                    raise ValueError("Enter a number.")
                if not math.isfinite(value):
                    raise ValueError("Enter a number.")
                check_range(value, opts)
            elif kind == "date":
                try:
                    value = datetime.date.fromisoformat(raw).isoformat()
                except ValueError:
                    raise ValueError("Use the format YYYY-MM-DD.")
            elif kind == "datetime":
                try:
                    value = datetime.datetime.fromisoformat(raw).isoformat(timespec="minutes")
                except ValueError:
                    raise ValueError("Enter a valid date and time.")
            elif kind == "fk":
                try:
                    value = int(raw)
                except ValueError:
                    raise ValueError("Pick an item from the list.")
                exists = db.execute(f'SELECT 1 FROM "{opts["ref"]}" WHERE id = ?', (value,)).fetchone()
                if exists is None:
                    raise ValueError("That item no longer exists.")
        except ValueError as exc:
            errors[name] = str(exc)
            value = raw
        values[name] = value
    return values, errors


def form_values_for_edit(row, cols):
    values = {}
    for name, kind, _required, _opts in cols:
        value = row[name]
        if kind == "datetime" and value:
            value = value[:16]  # format used by <input type="datetime-local">
        values[name] = value
    return values


def display(col, value, fk_maps):
    name, kind, _required, _opts = col
    if value is None or value == "":
        return "-"
    if kind == "bool":
        return "Yes" if value else "No"
    if kind == "fk":
        return fk_maps.get(name, {}).get(value, f"#{value}")
    return str(value)


# ---------- routes ----------

@app.route("/")
def index():
    db = get_db()
    counts = {t: db.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in TABLES}
    return render_template("index.html", groups=GROUPS, counts=counts, pretty=pretty,
                           total=len(TABLES))


@app.route("/t/<table>/")
def list_rows(table):
    cols = get_table(table)
    db = get_db()
    rows = db.execute(f'SELECT * FROM "{table}" ORDER BY id DESC').fetchall()
    fk_maps = {c[0]: dict(fk_options(db, c[3]["ref"])) for c in cols if c[1] == "fk"}
    table_rows = [
        (row["id"], [display(c, row[c[0]], fk_maps) for c in cols]) for row in rows
    ]
    return render_template("list.html", table=table, title=pretty(table), cols=cols,
                           table_rows=table_rows, total=len(rows), pretty=pretty)


@app.route("/t/<table>/new", methods=["GET", "POST"])
def create_row(table):
    cols = get_table(table)
    db = get_db()
    if request.method == "POST":
        values, errors = parse_form(db, cols, request.form)
        if errors:
            return render_form(db, table, cols, values, errors, action=url_for("create_row", table=table),
                               heading=f"New {pretty(table).lower()}")
        names = [c[0] for c in cols]
        cols_sql = ", ".join(f'"{n}"' for n in names)
        marks = ", ".join("?" for _ in names)
        db.execute(f'INSERT INTO "{table}" ({cols_sql}) VALUES ({marks})',
                   [values[n] for n in names])
        db.commit()
        flash(f"{pretty(table)} record added.", "success")
        return redirect(url_for("list_rows", table=table))  # Post/Redirect/Get
    defaults = {c[0]: "1" for c in cols if c[1] == "bool"}  # new yes/no fields start checked
    return render_form(db, table, cols, defaults, {}, action=url_for("create_row", table=table),
                       heading=f"New {pretty(table).lower()}")


@app.route("/t/<table>/<int:row_id>/edit", methods=["GET", "POST"])
def edit_row(table, row_id):
    cols = get_table(table)
    db = get_db()
    row = db.execute(f'SELECT * FROM "{table}" WHERE id = ?', (row_id,)).fetchone()
    if row is None:
        abort(404)
    action = url_for("edit_row", table=table, row_id=row_id)
    heading = f"Edit {pretty(table).lower()} #{row_id}"
    if request.method == "POST":
        values, errors = parse_form(db, cols, request.form)
        if errors:
            return render_form(db, table, cols, values, errors, action=action, heading=heading)
        names = [c[0] for c in cols]
        set_sql = ", ".join(f'"{n}" = ?' for n in names)
        db.execute(f'UPDATE "{table}" SET {set_sql} WHERE id = ?', [values[n] for n in names] + [row_id])
        db.commit()
        flash(f"{pretty(table)} record updated.", "success")
        return redirect(url_for("list_rows", table=table))
    return render_form(db, table, cols, form_values_for_edit(row, cols), {}, action=action, heading=heading)


@app.route("/t/<table>/<int:row_id>/delete", methods=["POST"])
def delete_row(table, row_id):
    get_table(table)
    db = get_db()
    try:
        db.execute(f'DELETE FROM "{table}" WHERE id = ?', (row_id,))
        db.commit()
        flash(f"{pretty(table)} record deleted.", "info")
    except sqlite3.IntegrityError:
        db.rollback()
        flash("Can't delete this record: other records still refer to it.", "error")
    return redirect(url_for("list_rows", table=table))


def render_form(db, table, cols, values, errors, action, heading):
    fk_opts = {c[0]: fk_options(db, c[3]["ref"]) for c in cols if c[1] == "fk"}
    return render_template("form.html", table=table, title=pretty(table), cols=cols, values=values,
                           errors=errors, action=action, heading=heading, fk_options=fk_opts,
                           pretty=pretty)


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
