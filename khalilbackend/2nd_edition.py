from collections import deque
from datetime import date

from flask import Flask, flash, redirect, render_template, request, url_for
from jinja2 import DictLoader

app = Flask(__name__)
app.secret_key = "change-this-secret-key"  # needed for flash messages


# ==================================================
# 1. DATA STRUCTURES (same as your original code)
# ==================================================

class DonationRecord:
    # Doubly Linked List (DLL)
    def __init__(self, unit_id, donation_date):
        self.unit_id = unit_id
        self.donation_date = donation_date
        self.prev = None
        self.next = None


class Donor:
    # Singly Linked List (SLL)
    def __init__(self, donor_id, name, age, blood_type, phone, address):
        self.donor_id = donor_id
        self.name = name
        self.age = age
        self.blood_type = blood_type
        self.phone = phone
        self.address = address
        self.history_head = None
        self.next = None

    def history(self):
        """Walk the doubly linked list and return the records as a list."""
        records = []
        temp = self.history_head
        while temp:
            records.append(temp)
            temp = temp.next
        return records


class BloodUnit:
    # Binary Search Tree (BST)
    def __init__(self, unit_id, blood_type, expiry_date):
        self.unit_id = unit_id
        self.blood_type = blood_type
        self.expiry_date = expiry_date
        self.available = True
        self.left = None
        self.right = None


# ==================================================
# 2. DONORS (SINGLY LINKED LIST)
# Methods now return (success, message) instead of printing.
# ==================================================

class DonorManagement:

    def __init__(self):
        self.head = None

    def add_donor(self, donor_id, name, age, blood_type, phone, address):
        if self.search_donor(donor_id):
            return False, "Donor ID already exists."

        new_donor = Donor(donor_id, name, age, blood_type, phone, address)

        if self.head is None:
            self.head = new_donor
        else:
            temp = self.head
            while temp.next:
                temp = temp.next
            temp.next = new_donor

        return True, "Donor added successfully."

    def search_donor(self, donor_id):
        temp = self.head
        while temp:
            if temp.donor_id == donor_id:
                return temp
            temp = temp.next
        return None

    def remove_donor(self, donor_id):
        if self.head is None:
            return False, "No donors found."

        if self.head.donor_id == donor_id:
            self.head = self.head.next
            return True, "Donor removed."

        temp = self.head
        while temp.next and temp.next.donor_id != donor_id:
            temp = temp.next

        if temp.next:
            temp.next = temp.next.next
            return True, "Donor removed."
        return False, "Donor not found."

    def to_list(self):
        items = []
        temp = self.head
        while temp:
            items.append(temp)
            temp = temp.next
        return items


# ==================================================
# 3. BLOOD INVENTORY (BINARY SEARCH TREE)
# ==================================================

class BloodInventory:

    def __init__(self):
        self.root = None

    def insert(self, node, unit_id, blood_type, expiry_date):
        if node is None:
            return BloodUnit(unit_id, blood_type, expiry_date)

        if unit_id < node.unit_id:
            node.left = self.insert(node.left, unit_id, blood_type, expiry_date)
        else:
            node.right = self.insert(node.right, unit_id, blood_type, expiry_date)

        return node

    def add_unit(self, unit_id, blood_type, expiry_date):
        if self.search_unit(unit_id):
            return False, "Blood Unit ID already exists."

        self.root = self.insert(self.root, unit_id, blood_type, expiry_date)
        return True, "Blood unit added successfully."

    def search(self, node, unit_id):
        if node is None or node.unit_id == unit_id:
            return node

        if unit_id < node.unit_id:
            return self.search(node.left, unit_id)

        return self.search(node.right, unit_id)

    def search_unit(self, unit_id):
        return self.search(self.root, unit_id)

    def remove(self, node, unit_id):
        if node is None:
            return None

        if unit_id < node.unit_id:
            node.left = self.remove(node.left, unit_id)
        elif unit_id > node.unit_id:
            node.right = self.remove(node.right, unit_id)
        else:
            if node.left is None:
                return node.right
            elif node.right is None:
                return node.left

            temp = node.right
            while temp.left:
                temp = temp.left

            node.unit_id = temp.unit_id
            node.blood_type = temp.blood_type
            node.expiry_date = temp.expiry_date
            node.available = temp.available

            node.right = self.remove(node.right, temp.unit_id)

        return node

    def remove_unit(self, unit_id):
        if self.search_unit(unit_id) is None:
            return False, "Blood unit not found."

        self.root = self.remove(self.root, unit_id)
        return True, "Blood unit removed."

    def in_order(self, node, out):
        if node is None:
            return
        self.in_order(node.left, out)
        out.append(node)
        self.in_order(node.right, out)

    def to_list(self):
        out = []
        self.in_order(self.root, out)
        return out


# ==================================================
# 4. DONATION HISTORY (DOUBLY LINKED LIST)
# ==================================================

def add_donation_record(donor, unit_id, donation_date):
    new_record = DonationRecord(unit_id, donation_date)

    if donor.history_head is None:
        donor.history_head = new_record
        return

    temp = donor.history_head
    while temp.next:
        temp = temp.next

    temp.next = new_record
    new_record.prev = temp


# ==================================================
# 5. GLOBAL OBJECTS (STACK AND QUEUE)
# ==================================================

donors = DonorManagement()
inventory = BloodInventory()

recent_donations = []        # Stack (LIFO)
blood_requests = deque()     # Queue (FIFO)
next_request_id = 1

VALID_BLOOD_TYPES = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]


# ==================================================
# 6. INPUT VALIDATION HELPERS
# ==================================================

def to_positive_int(value):
    value = (value or "").strip()
    if value.isdigit() and int(value) > 0:
        return int(value)
    return None


def clean_blood_type(value):
    value = (value or "").strip().upper()
    return value if value in VALID_BLOOD_TYPES else None


def valid_date(value):
    try:
        date.fromisoformat((value or "").strip())
        return True
    except ValueError:
        return False


def notify(result):
    """Flash a (success, message) tuple."""
    ok, message = result
    flash(message, "ok" if ok else "err")
    return ok


# ==================================================
# 7. ROUTES
# ==================================================

@app.route("/")
def home():
    units = inventory.to_list()
    stats = {
        "donors": len(donors.to_list()),
        "units": len(units),
        "available": sum(1 for u in units if u.available),
        "requests": len(blood_requests),
    }
    return render_template("home.html", stats=stats)


# ---------- Donors ----------

@app.route("/donors", methods=["GET", "POST"])
def donors_page():
    if request.method == "POST":
        donor_id = to_positive_int(request.form.get("donor_id"))
        age = to_positive_int(request.form.get("age"))
        blood_type = clean_blood_type(request.form.get("blood_type"))
        name = request.form.get("name", "").strip()

        if donor_id is None:
            flash("Donor ID must be a positive number.", "err")
        elif not name:
            flash("Name is required.", "err")
        elif age is None:
            flash("Age must be a positive number.", "err")
        elif age < 18 or age > 65:
            flash("Age outside the demonstration's accepted range (18-65).", "err")
        elif blood_type is None:
            flash("Invalid blood type.", "err")
        else:
            notify(donors.add_donor(
                donor_id, name, age, blood_type,
                request.form.get("phone", "").strip(),
                request.form.get("address", "").strip(),
            ))
        return redirect(url_for("donors_page"))

    query = request.args.get("q", "").strip()
    if query:
        donor_id = to_positive_int(query)
        found = donors.search_donor(donor_id) if donor_id else None
        if found is None:
            flash("Donor not found.", "err")
        items = [found] if found else []
    else:
        items = donors.to_list()

    return render_template("donors.html", donors=items, query=query,
                           blood_types=VALID_BLOOD_TYPES)


@app.route("/donors/<int:donor_id>/remove", methods=["POST"])
def remove_donor(donor_id):
    notify(donors.remove_donor(donor_id))
    return redirect(url_for("donors_page"))


@app.route("/donors/<int:donor_id>/history")
def donor_history(donor_id):
    donor = donors.search_donor(donor_id)
    if donor is None:
        flash("Donor not found.", "err")
        return redirect(url_for("donors_page"))
    return render_template("history.html", donor=donor, records=donor.history())


# ---------- Blood inventory ----------

@app.route("/inventory", methods=["GET", "POST"])
def inventory_page():
    if request.method == "POST":
        unit_id = to_positive_int(request.form.get("unit_id"))
        blood_type = clean_blood_type(request.form.get("blood_type"))
        expiry = request.form.get("expiry_date", "").strip()

        if unit_id is None:
            flash("Unit ID must be a positive number.", "err")
        elif blood_type is None:
            flash("Invalid blood type.", "err")
        elif not valid_date(expiry):
            flash("Expiry date must be in YYYY-MM-DD format.", "err")
        else:
            notify(inventory.add_unit(unit_id, blood_type, expiry))
        return redirect(url_for("inventory_page"))

    query = request.args.get("q", "").strip()
    if query:
        unit_id = to_positive_int(query)
        found = inventory.search_unit(unit_id) if unit_id else None
        if found is None:
            flash("Blood unit not found.", "err")
        items = [found] if found else []
    else:
        items = inventory.to_list()

    return render_template("inventory.html", units=items, query=query,
                           blood_types=VALID_BLOOD_TYPES)


@app.route("/inventory/<int:unit_id>/remove", methods=["POST"])
def remove_unit(unit_id):
    notify(inventory.remove_unit(unit_id))
    return redirect(url_for("inventory_page"))


# ---------- Register a donation ----------

@app.route("/donate", methods=["GET", "POST"])
def donate_page():
    if request.method == "POST":
        donor_id = to_positive_int(request.form.get("donor_id"))
        unit_id = to_positive_int(request.form.get("unit_id"))
        expiry = request.form.get("expiry_date", "").strip()
        confirmed = request.form.get("confirmed") == "yes"

        donor = donors.search_donor(donor_id) if donor_id else None

        if donor is None:
            flash("Donor not found.", "err")
        elif not confirmed:
            flash("Donation not registered: staff approval must be confirmed.", "err")
        elif unit_id is None:
            flash("Unit ID must be a positive number.", "err")
        elif inventory.search_unit(unit_id):
            flash("Blood Unit ID already exists.", "err")
        elif not valid_date(expiry):
            flash("Expiry date must be in YYYY-MM-DD format.", "err")
        else:
            today = date.today()
            inventory.add_unit(unit_id, donor.blood_type, expiry)
            add_donation_record(donor, unit_id, today)
            recent_donations.append((donor.name, unit_id, today))  # push
            flash("Donation registered successfully.", "ok")
        return redirect(url_for("donate_page"))

    # Stack view: newest first
    return render_template("donate.html", recent=list(reversed(recent_donations)))


# ---------- Blood requests ----------

@app.route("/requests", methods=["GET", "POST"])
def requests_page():
    global next_request_id

    if request.method == "POST":
        hospital = request.form.get("hospital", "").strip()
        blood_type = clean_blood_type(request.form.get("blood_type"))

        if not hospital:
            flash("Hospital name is required.", "err")
        elif blood_type is None:
            flash("Invalid blood type.", "err")
        else:
            blood_requests.append({          # enqueue
                "id": next_request_id,
                "hospital": hospital,
                "blood_type": blood_type,
            })
            flash(f"Request added. ID: {next_request_id}", "ok")
            next_request_id += 1
        return redirect(url_for("requests_page"))

    return render_template("requests.html", queue=list(blood_requests),
                           blood_types=VALID_BLOOD_TYPES)


@app.route("/requests/process", methods=["POST"])
def process_request():
    if not blood_requests:
        flash("No requests available.", "err")
        return redirect(url_for("requests_page"))

    req = blood_requests[0]
    unit_id = to_positive_int(request.form.get("unit_id"))
    confirmed = request.form.get("confirmed") == "yes"
    unit = inventory.search_unit(unit_id) if unit_id else None

    if unit is None:
        flash("Blood unit not found.", "err")
    elif not unit.available:
        flash("Blood unit is already issued.", "err")
    elif unit.blood_type != req["blood_type"]:
        flash("Blood type does not match.", "err")
    elif not confirmed:
        flash("Request not processed: staff authorization must be confirmed.", "err")
    else:
        unit.available = False
        blood_requests.popleft()             # dequeue
        flash("Blood request processed successfully.", "ok")

    return redirect(url_for("requests_page"))


# ==================================================
# 8. TEMPLATES (kept inline so this stays a single file)
# ==================================================

BASE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Blood Donation Management</title>
<style>
  :root {
    --bg: #f7f5f4; --surface: #ffffff; --ink: #231a1c; --muted: #6f6165;
    --line: #e3dcda; --red: #a3122a; --red-dark: #7d0d20;
    --ok-bg: #e6f3ea; --ok: #1d6b3a; --err-bg: #fbe8e8; --err: #9b1c1c;
  }
  @media (prefers-color-scheme: dark) {
    :root {
      --bg: #181213; --surface: #231a1c; --ink: #f2eaea; --muted: #a8999c;
      --line: #3a2c2f; --red: #e0455c; --red-dark: #f06b7e;
      --ok-bg: #16301f; --ok: #7fd49b; --err-bg: #3a1a1c; --err: #f19a9a;
    }
  }
  * { box-sizing: border-box; }
  body { margin: 0; background: var(--bg); color: var(--ink);
         font: 16px/1.5 Georgia, "Times New Roman", serif; }
  header { background: var(--surface); border-bottom: 1px solid var(--line); }
  .bar { max-width: 960px; margin: 0 auto; padding: 14px 20px;
         display: flex; flex-wrap: wrap; gap: 6px 22px; align-items: baseline; }
  .brand { font-weight: bold; font-size: 1.15rem; color: var(--red); margin-right: auto; }
  nav a { color: var(--ink); text-decoration: none; padding: 4px 0;
          font-family: system-ui, sans-serif; font-size: .95rem; }
  nav a:hover, nav a:focus-visible { color: var(--red); text-decoration: underline; }
  main { max-width: 960px; margin: 0 auto; padding: 24px 20px 60px; }
  h1 { margin: 0 0 4px; font-size: 1.7rem; }
  h2 { margin: 28px 0 10px; font-size: 1.2rem; }
  p.lead { margin: 0 0 20px; color: var(--muted); }
  .flash { padding: 10px 14px; border-radius: 6px; margin-bottom: 10px;
           font-family: system-ui, sans-serif; font-size: .95rem; }
  .flash.ok { background: var(--ok-bg); color: var(--ok); }
  .flash.err { background: var(--err-bg); color: var(--err); }
  form.grid { display: grid; gap: 12px; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
              background: var(--surface); border: 1px solid var(--line);
              border-radius: 8px; padding: 16px; align-items: end; }
  label { display: flex; flex-direction: column; gap: 4px; font-family: system-ui, sans-serif;
          font-size: .85rem; color: var(--muted); }
  label.check { flex-direction: row; align-items: center; gap: 8px; color: var(--ink); }
  input, select { font: inherit; padding: 8px 10px; border: 1px solid var(--line);
                  border-radius: 6px; background: var(--bg); color: var(--ink); }
  input:focus-visible, select:focus-visible, button:focus-visible {
    outline: 2px solid var(--red); outline-offset: 1px; }
  input[type=checkbox] { width: 18px; height: 18px; padding: 0; }
  button { font: 600 .95rem system-ui, sans-serif; padding: 9px 16px; border: 0;
           border-radius: 6px; background: var(--red); color: #fff; cursor: pointer; }
  button:hover { background: var(--red-dark); }
  button.quiet { background: transparent; color: var(--red); border: 1px solid var(--line);
                 padding: 5px 10px; }
  button.quiet:hover { background: var(--err-bg); }
  .tablewrap { overflow-x: auto; background: var(--surface); border: 1px solid var(--line);
               border-radius: 8px; }
  table { border-collapse: collapse; width: 100%; font-family: system-ui, sans-serif;
          font-size: .93rem; }
  th, td { text-align: left; padding: 10px 14px; border-bottom: 1px solid var(--line);
           white-space: nowrap; }
  th { color: var(--muted); font-weight: 600; }
  tr:last-child td { border-bottom: 0; }
  .empty { color: var(--muted); padding: 16px; font-family: system-ui, sans-serif; }
  .stats { display: grid; gap: 12px; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); }
  .stat { background: var(--surface); border: 1px solid var(--line); border-radius: 8px;
          padding: 16px; }
  .stat b { display: block; font-size: 2rem; color: var(--red); }
  .stat span { color: var(--muted); font-family: system-ui, sans-serif; font-size: .9rem; }
  .tag { font-family: system-ui, sans-serif; font-size: .8rem; padding: 2px 8px;
         border-radius: 99px; background: var(--ok-bg); color: var(--ok); }
  .tag.off { background: var(--err-bg); color: var(--err); }
  .search { display: flex; gap: 8px; margin: 18px 0 10px; }
  .search input { flex: 1; max-width: 280px; }
  a.link { color: var(--red); }
  @media (prefers-reduced-motion: reduce) { * { transition: none !important; } }
</style>
</head>
<body>
<header>
  <div class="bar">
    <a class="brand" href="{{ url_for('home') }}" style="text-decoration:none">Blood Donation Management</a>
    <nav>
      <a href="{{ url_for('donors_page') }}">Donors</a>
      <a href="{{ url_for('inventory_page') }}">Inventory</a>
      <a href="{{ url_for('donate_page') }}">Register donation</a>
      <a href="{{ url_for('requests_page') }}">Requests</a>
    </nav>
  </div>
</header>
<main>
  {% for category, message in get_flashed_messages(with_categories=true) %}
    <div class="flash {{ category }}" role="status">{{ message }}</div>
  {% endfor %}
  {% block content %}{% endblock %}
</main>
</body>
</html>"""

HOME = """{% extends "base.html" %}
{% block content %}
<h1>Overview</h1>
<p class="lead">Current state of donors, stock and hospital requests.</p>
<div class="stats">
  <div class="stat"><b>{{ stats.donors }}</b><span>Donors registered</span></div>
  <div class="stat"><b>{{ stats.units }}</b><span>Blood units in inventory</span></div>
  <div class="stat"><b>{{ stats.available }}</b><span>Units available</span></div>
  <div class="stat"><b>{{ stats.requests }}</b><span>Requests waiting</span></div>
</div>
{% endblock %}"""

DONORS = """{% extends "base.html" %}
{% block content %}
<h1>Donors</h1>
<p class="lead">Add a donor, look one up by ID, or open their donation history.</p>

<form class="grid" method="post">
  <label>Donor ID <input name="donor_id" inputmode="numeric" required></label>
  <label>Name <input name="name" required></label>
  <label>Age <input name="age" inputmode="numeric" required></label>
  <label>Blood type
    <select name="blood_type" required>
      {% for t in blood_types %}<option>{{ t }}</option>{% endfor %}
    </select>
  </label>
  <label>Phone <input name="phone"></label>
  <label>Address <input name="address"></label>
  <button type="submit">Add donor</button>
</form>

<form class="search" method="get">
  <input name="q" value="{{ query }}" placeholder="Search by donor ID" inputmode="numeric" aria-label="Search by donor ID">
  <button type="submit">Search</button>
  {% if query %}<a class="link" href="{{ url_for('donors_page') }}" style="align-self:center">Show all</a>{% endif %}
</form>

<div class="tablewrap">
{% if donors %}
<table>
  <tr><th>ID</th><th>Name</th><th>Age</th><th>Blood type</th><th>Phone</th><th>Address</th><th></th></tr>
  {% for d in donors %}
  <tr>
    <td>{{ d.donor_id }}</td><td>{{ d.name }}</td><td>{{ d.age }}</td>
    <td>{{ d.blood_type }}</td><td>{{ d.phone }}</td><td>{{ d.address }}</td>
    <td>
      <a class="link" href="{{ url_for('donor_history', donor_id=d.donor_id) }}">History</a>
      <form method="post" action="{{ url_for('remove_donor', donor_id=d.donor_id) }}"
            style="display:inline" onsubmit="return confirm('Remove this donor?')">
        <button class="quiet" type="submit">Remove</button>
      </form>
    </td>
  </tr>
  {% endfor %}
</table>
{% else %}<p class="empty">No donors to show.</p>{% endif %}
</div>
{% endblock %}"""

HISTORY = """{% extends "base.html" %}
{% block content %}
<h1>Donation history</h1>
<p class="lead">{{ donor.name }} (ID {{ donor.donor_id }}, {{ donor.blood_type }})</p>
<div class="tablewrap">
{% if records %}
<table>
  <tr><th>Unit ID</th><th>Donation date</th></tr>
  {% for r in records %}<tr><td>{{ r.unit_id }}</td><td>{{ r.donation_date }}</td></tr>{% endfor %}
</table>
{% else %}<p class="empty">This donor has no donations yet.</p>{% endif %}
</div>
<p><a class="link" href="{{ url_for('donors_page') }}">Back to donors</a></p>
{% endblock %}"""

INVENTORY = """{% extends "base.html" %}
{% block content %}
<h1>Blood inventory</h1>
<p class="lead">Units are listed in order of unit ID.</p>

<form class="grid" method="post">
  <label>Unit ID <input name="unit_id" inputmode="numeric" required></label>
  <label>Blood type
    <select name="blood_type" required>
      {% for t in blood_types %}<option>{{ t }}</option>{% endfor %}
    </select>
  </label>
  <label>Expiry date <input type="date" name="expiry_date" required></label>
  <button type="submit">Add unit</button>
</form>

<form class="search" method="get">
  <input name="q" value="{{ query }}" placeholder="Search by unit ID" inputmode="numeric" aria-label="Search by unit ID">
  <button type="submit">Search</button>
  {% if query %}<a class="link" href="{{ url_for('inventory_page') }}" style="align-self:center">Show all</a>{% endif %}
</form>

<div class="tablewrap">
{% if units %}
<table>
  <tr><th>Unit ID</th><th>Blood type</th><th>Expiry date</th><th>Status</th><th></th></tr>
  {% for u in units %}
  <tr>
    <td>{{ u.unit_id }}</td><td>{{ u.blood_type }}</td><td>{{ u.expiry_date }}</td>
    <td>{% if u.available %}<span class="tag">Available</span>{% else %}<span class="tag off">Issued</span>{% endif %}</td>
    <td>
      <form method="post" action="{{ url_for('remove_unit', unit_id=u.unit_id) }}"
            onsubmit="return confirm('Remove this unit?')">
        <button class="quiet" type="submit">Remove</button>
      </form>
    </td>
  </tr>
  {% endfor %}
</table>
{% else %}<p class="empty">No blood units to show.</p>{% endif %}
</div>
{% endblock %}"""

DONATE = """{% extends "base.html" %}
{% block content %}
<h1>Register a donation</h1>
<p class="lead">Creates a new blood unit using the donor's blood type and adds it to their history.</p>

<form class="grid" method="post">
  <label>Donor ID <input name="donor_id" inputmode="numeric" required></label>
  <label>New unit ID <input name="unit_id" inputmode="numeric" required></label>
  <label>Unit expiry date <input type="date" name="expiry_date" required></label>
  <label class="check"><input type="checkbox" name="confirmed" value="yes">
    Donation completed and approved by qualified staff</label>
  <button type="submit">Register donation</button>
</form>

<h2>Recent donations, newest first</h2>
<div class="tablewrap">
{% if recent %}
<table>
  <tr><th>Donor</th><th>Unit ID</th><th>Date</th></tr>
  {% for name, unit_id, d in recent %}<tr><td>{{ name }}</td><td>{{ unit_id }}</td><td>{{ d }}</td></tr>{% endfor %}
</table>
{% else %}<p class="empty">No donations registered yet.</p>{% endif %}
</div>
{% endblock %}"""

REQUESTS = """{% extends "base.html" %}
{% block content %}
<h1>Blood requests</h1>
<p class="lead">Requests are handled in the order they arrive. Matching uses exact blood type.</p>

<form class="grid" method="post">
  <label>Hospital name <input name="hospital" required></label>
  <label>Blood type
    <select name="blood_type" required>
      {% for t in blood_types %}<option>{{ t }}</option>{% endfor %}
    </select>
  </label>
  <button type="submit">Add request</button>
</form>

{% if queue %}
<h2>Next in line: request {{ queue[0].id }}</h2>
<form class="grid" method="post" action="{{ url_for('process_request') }}">
  <div>{{ queue[0].hospital }}<br>Needs {{ queue[0].blood_type }}</div>
  <label>Authorized unit ID <input name="unit_id" inputmode="numeric" required></label>
  <label class="check"><input type="checkbox" name="confirmed" value="yes">
    Unit authorized for issue by qualified staff</label>
  <button type="submit">Process request</button>
</form>
{% endif %}

<h2>Queue</h2>
<div class="tablewrap">
{% if queue %}
<table>
  <tr><th>Request ID</th><th>Hospital</th><th>Blood type</th></tr>
  {% for r in queue %}<tr><td>{{ r.id }}</td><td>{{ r.hospital }}</td><td>{{ r.blood_type }}</td></tr>{% endfor %}
</table>
{% else %}<p class="empty">No requests waiting.</p>{% endif %}
</div>
{% endblock %}"""

app.jinja_loader = DictLoader({
    "base.html": BASE,
    "home.html": HOME,
    "donors.html": DONORS,
    "history.html": HISTORY,
    "inventory.html": INVENTORY,
    "donate.html": DONATE,
    "requests.html": REQUESTS,
})


# ==================================================
# 9. START PROGRAM
# ==================================================

if __name__ == "__main__":
    app.run(debug=True)
