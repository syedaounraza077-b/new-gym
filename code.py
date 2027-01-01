
import os
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date, datetime, timedelta

# ----------------------------------------------------------
# 1. FILES  (data text files mein save hota hai)
# ----------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MEMBERS_FILE = os.path.join(BASE_DIR, "members.txt")
ATTENDANCE_FILE = os.path.join(BASE_DIR, "attendance.txt")
WORKOUT_FILE = os.path.join(BASE_DIR, "workouts.txt")
PAYMENT_FILE = os.path.join(BASE_DIR, "payments.txt")

# Har file ki row mein kitne columns hote hain
MEMBER_COLS = 10
ATTENDANCE_COLS = 6
WORKOUT_COLS = 11
PAYMENT_COLS = 6

PLANS = {
    "1 Month": (30, 2000),
    "3 Months": (90, 5000),
    "6 Months": (180, 9000),
    "1 Year": (365, 16000),
}

GENDERS = ("Male", "Female", "Other")

SLOTS = (
    "Morning 06:00-09:00",
    "Afternoon 12:00-15:00",
    "Evening 17:00-20:00",
    "Night 20:00-23:00",
)

# Colours (poore app mein yehi use hote hain)
BG = "#f1f5f9"          # light background
DARK = "#0f172a"        # dark header / table heading
TEXT = "#1e293b"
PRIMARY = "#2563eb"
BAR_COLORS = ("#2563eb", "#16a34a", "#ea580c", "#7c3aed", "#db2777")

# Button styles: (naam, normal colour, hover colour)
BUTTON_STYLES = (
    ("Green", "#16a34a", "#15803d"),
    ("Red", "#dc2626", "#b91c1c"),
    ("Blue", "#2563eb", "#1d4ed8"),
    ("Orange", "#ea580c", "#c2410c"),
)

EXERCISES = (
    "Chest", "Back", "Legs", "Shoulders", "Arms",
    "Abs", "Cardio", "Full Body", "Yoga",
)

members = []      # [id, name, phone, age, gender, plan, start, expiry, slot, trainer]
attendance = []   # [id, member_id, date, status, visit_no, check_in]
workouts = []     # [id, member_id, date, session_no, start, end, minutes, exercise, sets, reps, notes]
payments = []     # [id, member_id, date, amount, note, type]

# Set: ek member ki ek date par sirf ek attendance
attendance_keys = set()


def load_file(path, expected_cols):
    """File se rows padhta hai. Kharab line ko skip kar deta hai."""
    rows = []
    if not os.path.exists(path):
        return rows
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line == "":
                continue
            parts = line.split("|")
            if len(parts) == expected_cols:
                rows.append(parts)
    return rows


def save_file(path, rows):
    """Saari rows ko file mein likh deta hai."""
    with open(path, "w", encoding="utf-8") as f:
        for row in rows:
            f.write("|".join(row) + "\n")


def load_all_data():
    members[:] = load_file(MEMBERS_FILE, MEMBER_COLS)
    attendance[:] = load_file(ATTENDANCE_FILE, ATTENDANCE_COLS)
    workouts[:] = load_file(WORKOUT_FILE, WORKOUT_COLS)
    payments[:] = load_file(PAYMENT_FILE, PAYMENT_COLS)
    rebuild_attendance_keys()


def rebuild_attendance_keys():
    attendance_keys.clear()
    for a in attendance:
        attendance_keys.add((a[1], a[2]))


def clean(text):
    """'|' file ka separator hai, isliye input se hata dete hain."""
    return text.replace("|", "-").strip()


def next_id(rows):
    biggest = 0
    for r in rows:
        if int(r[0]) > biggest:
            biggest = int(r[0])
    return biggest + 1


def parse_date(text):
    try:
        return datetime.strptime(text.strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


def to_minutes(text):
    """'HH:MM' ko minutes mein badalta hai. Galat ho to None."""
    parts = text.strip().split(":")
    if len(parts) != 2:
        return None
    if not parts[0].isdigit() or not parts[1].isdigit():
        return None
    hours = int(parts[0])
    mins = int(parts[1])
    if hours > 23 or mins > 59:
        return None
    return hours * 60 + mins


def find_member(member_id):
    for m in members:
        if m[0] == member_id:
            return m
    return None


def get_status(expiry_text):
    if expiry_text >= date.today().isoformat():
        return "Active"
    return "Expired"


def days_left(expiry_text):
    expiry = parse_date(expiry_text)
    return (expiry - date.today()).days


def is_expired(member_id):
    m = find_member(member_id)
    if m is None:
        return False
    return get_status(m[7]) == "Expired"


def age_group(age):
    if age < 13:
        return "Kids"
    elif age < 18:
        return "Teen"
    elif age < 50:
        return "Adult"
    else:
        return "Senior"


def get_phone_set():
    phones = set()
    for m in members:
        if m[2] != "":
            phones.add(m[2])
    return phones


def member_options():
    options = []
    for m in members:
        options.append(m[0] + " - " + m[1])
    return options


def get_member_id(text):
    if text == "":
        return None
    return text.split(" - ")[0]


def keep_other_rows(rows, member_id, col):
    """Ek member ki rows hata kar baaki rows rakhta hai."""
    kept = []
    for r in rows:
        if r[col] != member_id:
            kept.append(r)
    rows[:] = kept


def add_payment_record(member_id, amount_text, note, kind):
    amount_text = amount_text.strip()
    if member_id is None:
        return False, "Select a member."
    if not amount_text.isdigit() or int(amount_text) <= 0:
        return False, "Amount must be a positive number."
    row = [
        str(next_id(payments)), member_id, date.today().isoformat(),
        str(int(amount_text)), clean(note), kind,
    ]
    payments.append(row)
    save_file(PAYMENT_FILE, payments)
    return True, "Payment of Rs " + amount_text + " saved."


def add_member_record(name, phone, age, gender, plan, start_text, slot, trainer):
    name = clean(name)
    phone = clean(phone)
    trainer = clean(trainer)
    if trainer == "":
        trainer = "No Trainer"
    age = age.strip()

    if name == "":
        return False, "Please enter member name."
    if phone != "":
        if not phone.isdigit() or len(phone) < 10 or len(phone) > 13:
            return False, "Phone must be 10 to 13 digits."
        if phone in get_phone_set():
            return False, "This phone number is already registered."
    if not age.isdigit() or int(age) < 5 or int(age) > 90:
        return False, "Age must be a number between 5 and 90."
    start = parse_date(start_text)
    if start is None:
        return False, "Start date must be in YYYY-MM-DD format."
    if plan not in PLANS:
        return False, "Select a valid plan."

    days, fee = PLANS[plan]
    expiry = start + timedelta(days=days)
    member_id = str(next_id(members))

    members.append([
        member_id, name, phone, str(int(age)), gender, plan,
        start.isoformat(), expiry.isoformat(), slot, trainer,
    ])
    save_file(MEMBERS_FILE, members)
    add_payment_record(member_id, str(fee), "New " + plan + " plan", "Joining")

    return True, "Member added! ID: " + member_id + ", Expiry: " + expiry.isoformat()


def renew_member_record(member_id):
    m = find_member(member_id)
    if m is None:
        return False, "Select a member first."

    days, fee = PLANS[m[5]]
    old_expiry = parse_date(m[7])
    # Agar plan chal raha hai to expiry se aage badhao, warna aaj se
    if old_expiry > date.today():
        base = old_expiry
    else:
        base = date.today()
    new_expiry = base + timedelta(days=days)
    m[7] = new_expiry.isoformat()

    save_file(MEMBERS_FILE, members)
    add_payment_record(member_id, str(fee), "Renewed " + m[5] + " plan", "Renewal")
    return True, m[1] + " renewed. New expiry: " + m[7]


def delete_member_record(member_id):
    m = find_member(member_id)
    if m is None:
        return False, "Select a member first."
    members.remove(m)
    keep_other_rows(attendance, member_id, 1)
    keep_other_rows(workouts, member_id, 1)
    keep_other_rows(payments, member_id, 1)
    save_file(MEMBERS_FILE, members)
    save_file(ATTENDANCE_FILE, attendance)
    save_file(WORKOUT_FILE, workouts)
    save_file(PAYMENT_FILE, payments)
    rebuild_attendance_keys()
    return True, "Member and all their records deleted."


def mark_attendance_record(member_id, date_text, status, time_text):
    if member_id is None:
        return False, "Select a registered member."
    day = parse_date(date_text)
    if day is None:
        return False, "Date must be in YYYY-MM-DD format."
    if day > date.today():
        return False, "Attendance cannot be marked for a future date."
    if (member_id, day.isoformat()) in attendance_keys:
        return False, "Attendance for this member and date already exists."

    check_in = "-"
    visit_no = "-"
    if status == "Present":
        time_text = time_text.strip()
        if to_minutes(time_text) is None:
            return False, "Check-in time must be HH:MM (24 hour)."
        check_in = time_text
        # Visit number = pehle ki Present entries + 1
        count = 0
        for a in attendance:
            if a[1] == member_id and a[3] == "Present":
                count += 1
        visit_no = str(count + 1)

    row = [str(next_id(attendance)), member_id, day.isoformat(), status, visit_no, check_in]
    attendance.append(row)
    attendance_keys.add((member_id, day.isoformat()))
    save_file(ATTENDANCE_FILE, attendance)

    if status == "Present":
        return True, "Present saved. This is visit no. " + visit_no
    return True, "Absent saved."


def delete_attendance_record(record_id):
    for a in attendance:
        if a[0] == record_id:
            attendance.remove(a)
            save_file(ATTENDANCE_FILE, attendance)
            rebuild_attendance_keys()
            return True, "Attendance record deleted."
    return False, "Select a record first."


def add_workout_record(member_id, date_text, start_text, end_text,
                       exercise, sets, reps, notes):
    if member_id is None:
        return False, "Select a registered member."
    day = parse_date(date_text)
    if day is None:
        return False, "Date must be in YYYY-MM-DD format."
    if day > date.today():
        return False, "Workout date cannot be in the future."

    start_min = to_minutes(start_text)
    end_min = to_minutes(end_text)
    if start_min is None or end_min is None:
        return False, "Start and End time must be HH:MM (24 hour)."
    if end_min <= start_min:
        return False, "End time must be after start time."
    minutes = end_min - start_min
    if minutes > 300:
        return False, "A single session cannot be more than 5 hours."

    sets = sets.strip()
    reps = reps.strip()
    if not sets.isdigit() or not reps.isdigit():
        return False, "Sets and Reps must be numbers."

    # Session number = is member ke pehle workouts + 1
    count = 0
    for w in workouts:
        if w[1] == member_id:
            count += 1
    session_no = str(count + 1)

    row = [
        str(next_id(workouts)), member_id, day.isoformat(), session_no,
        start_text.strip(), end_text.strip(), str(minutes), exercise,
        sets, reps, clean(notes),
    ]
    workouts.append(row)
    save_file(WORKOUT_FILE, workouts)
    return True, "Workout saved. Session no. " + session_no + " (" + str(minutes) + " min)"


def delete_workout_record(record_id):
    for w in workouts:
        if w[0] == record_id:
            workouts.remove(w)
            save_file(WORKOUT_FILE, workouts)
            return True, "Workout record deleted."
    return False, "Select a record first."


def get_stats():
    today_text = date.today().isoformat()
    month_text = today_text[:7]          # "2026-12"

    active = 0
    new_this_month = 0
    gender_count = {}
    group_count = {}
    slot_count = {}
    expiring = []

    for m in members:
        if get_status(m[7]) == "Active":
            active += 1
        if m[6][:7] == month_text:
            new_this_month += 1

        gender_count[m[4]] = gender_count.get(m[4], 0) + 1
        group = age_group(int(m[3]))
        group_count[group] = group_count.get(group, 0) + 1
        slot_count[m[8]] = slot_count.get(m[8], 0) + 1

        left = days_left(m[7])
        if 0 <= left <= 7:
            expiring.append((m[1], left))

    present_today = 0
    for a in attendance:
        if a[2] == today_text and a[3] == "Present":
            present_today += 1

    total_revenue = 0
    month_revenue = 0
    for p in payments:
        total_revenue += int(p[3])
        if p[2][:7] == month_text:
            month_revenue += int(p[3])

    workouts_today = 0
    for w in workouts:
        if w[2] == today_text:
            workouts_today += 1

    return {
        "total": len(members),
        "active": active,
        "expired": len(members) - active,
        "new_month": new_this_month,
        "present_today": present_today,
        "workouts_today": workouts_today,
        "total_revenue": total_revenue,
        "month_revenue": month_revenue,
        "gender": gender_count,
        "group": group_count,
        "slot": slot_count,
        "expiring": expiring,
    }


def build_member_report(member_id):
    m = find_member(member_id)
    if m is None:
        return "Select a member to see the report."

    present = 0
    absent = 0
    for a in attendance:
        if a[1] == member_id:
            if a[3] == "Present":
                present += 1
            else:
                absent += 1

    sessions = 0
    total_minutes = 0
    exercise_count = {}
    workout_days = set()
    last_workout = "-"
    for w in workouts:
        if w[1] == member_id:
            sessions += 1
            total_minutes += int(w[6])
            exercise_count[w[7]] = exercise_count.get(w[7], 0) + 1
            workout_days.add(w[2])
            if last_workout == "-" or w[2] > last_workout:
                last_workout = w[2]

    favourite = "-"
    best = 0
    for name in exercise_count:
        if exercise_count[name] > best:
            best = exercise_count[name]
            favourite = name

    paid = 0
    for p in payments:
        if p[1] == member_id:
            paid += int(p[3])

    average = 0
    if sessions > 0:
        average = total_minutes // sessions

    text = "MEMBER REPORT\n" + "=" * 40 + "\n"
    text += "Name         : " + m[1] + "  (ID " + m[0] + ")\n"
    text += "Age / Group  : " + m[3] + " / " + age_group(int(m[3])) + "\n"
    text += "Gender       : " + m[4] + "\n"
    text += "Phone        : " + m[2] + "\n"
    text += "Plan         : " + m[5] + "\n"
    text += "Start Date   : " + m[6] + "\n"
    text += "Expiry Date  : " + m[7] + "  (" + get_status(m[7]) + ", "
    text += str(days_left(m[7])) + " days left)\n"
    text += "Time Slot    : " + m[8] + "\n"
    text += "Trainer      : " + m[9] + "\n\n"
    text += "Total Visits (Present) : " + str(present) + "\n"
    text += "Absent Days            : " + str(absent) + "\n"
    text += "Workout Sessions       : " + str(sessions) + "\n"
    text += "Different Days Trained : " + str(len(workout_days)) + "\n"
    text += "Total Workout Minutes  : " + str(total_minutes) + "\n"
    text += "Average Session        : " + str(average) + " min\n"
    text += "Favourite Exercise     : " + favourite + "\n"
    text += "Last Workout           : " + last_workout + "\n"
    text += "Total Fees Paid        : Rs " + str(paid) + "\n"
    return text


# ==========================================================
# 8. GUI SETUP
# ==========================================================

load_all_data()

root = tk.Tk()
root.title("Gym Management System")
root.geometry("1180x740")
root.minsize(980, 650)

root.configure(bg=BG)

style = ttk.Style()
style.theme_use("clam")
style.configure("TFrame", background=BG)
style.configure("TLabel", background=BG, foreground=TEXT, font=("Arial", 10))
style.configure("Title.TLabel", background=BG, foreground=PRIMARY, font=("Arial", 18, "bold"))
style.configure("TEntry", fieldbackground="white")
style.configure("TNotebook", background=DARK, borderwidth=0)
style.configure("TNotebook.Tab", padding=(18, 9), font=("Arial", 10, "bold"),
                background="#cbd5e1", foreground=TEXT)
style.map("TNotebook.Tab",
          background=[("selected", PRIMARY)],
          foreground=[("selected", "white")])
style.configure("Treeview", rowheight=26, font=("Arial", 10),
                background="white", fieldbackground="white", foreground=TEXT)
style.map("Treeview",
          background=[("selected", PRIMARY)],
          foreground=[("selected", "white")])
style.configure("Treeview.Heading", font=("Arial", 10, "bold"),
                background=DARK, foreground="white")
style.map("Treeview.Heading", background=[("active", PRIMARY)])

for _name, _color, _hover in BUTTON_STYLES:
    style.configure(_name + ".TButton", background=_color, foreground="white",
                    font=("Arial", 10, "bold"), padding=(12, 6), borderwidth=0)
    style.map(_name + ".TButton", background=[("active", _hover)])

status_var = tk.StringVar()


def set_status(text):
    status_var.set(text)


def show_result(ok, message):
    """Result ko message box mein dikhata hai."""
    if ok:
        set_status(message)
        messagebox.showinfo("Success", message)
    else:
        messagebox.showerror("Error", message)


def make_title(parent, text):
    ttk.Label(parent, text=text, style="Title.TLabel").pack(pady=8)


def make_label(parent, text, row, col):
    ttk.Label(parent, text=text).grid(row=row, column=col, padx=6, pady=6, sticky="e")


def make_entry(parent, row, col, width, default=""):
    entry = ttk.Entry(parent, width=width)
    entry.grid(row=row, column=col, padx=6, sticky="w")
    entry.insert(0, default)
    return entry


def make_combo(parent, values, row, col, width):
    combo = ttk.Combobox(parent, values=values, state="readonly", width=width)
    combo.grid(row=row, column=col, padx=6, sticky="w")
    if len(values) > 0:
        combo.set(values[0])
    return combo


def make_table(parent, columns, widths, height):
    frame = ttk.Frame(parent)
    tree = ttk.Treeview(frame, columns=columns, show="headings", height=height)
    scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scroll.set)
    for i in range(len(columns)):
        tree.heading(columns[i], text=columns[i])
        tree.column(columns[i], width=widths[i], anchor="center")
    tree.tag_configure("even", background="white")
    tree.tag_configure("odd", background="#e0e7ff")
    tree.tag_configure("expired", background="#fee2e2", foreground="#b91c1c")
    tree.pack(side="left", fill="both", expand=True)
    scroll.pack(side="right", fill="y")
    return frame, tree


def clear_table(tree):
    for item in tree.get_children():
        tree.delete(item)


def add_row(tree, values, tag=""):
    """Row jodta hai. Ek row white, ek row light blue (striped table)."""
    if tag != "":
        tags = (tag,)
    elif len(tree.get_children()) % 2 == 0:
        tags = ("even",)
    else:
        tags = ("odd",)
    tree.insert("", tk.END, values=values, tags=tags)


def make_button(parent, text, command, color="Blue"):
    return ttk.Button(parent, text=text, command=command, style=color + ".TButton")


def selected_value(tree, index=0):
    """Table mein select ki hui row ki value deta hai (nahi to None)."""
    chosen = tree.selection()
    if not chosen:
        return None
    return tree.item(chosen[0], "values")[index]


def now_time():
    return datetime.now().strftime("%H:%M")


# ---------------- Tabs ----------------
notebook = ttk.Notebook(root)
dash_tab = ttk.Frame(notebook, padding=12)
member_tab = ttk.Frame(notebook, padding=12)
attend_tab = ttk.Frame(notebook, padding=12)
workout_tab = ttk.Frame(notebook, padding=12)
payment_tab = ttk.Frame(notebook, padding=12)
report_tab = ttk.Frame(notebook, padding=12)

notebook.add(dash_tab, text="Dashboard")
notebook.add(member_tab, text="Members")
notebook.add(attend_tab, text="Attendance")
notebook.add(workout_tab, text="Workouts")
notebook.add(payment_tab, text="Payments")
notebook.add(report_tab, text="Member Report")

# ==========================================================
# 9. DASHBOARD TAB
# ==========================================================
make_title(dash_tab, "GYM DASHBOARD")

# (key, caption, colour) - har tuple ek colourful card banata hai
card_info = (
    ("total", "Total Members", "#2563eb"),
    ("active", "Active Memberships", "#16a34a"),
    ("expired", "Expired Memberships", "#dc2626"),
    ("present_today", "Present Today", "#ea580c"),
    ("new_month", "New This Month", "#7c3aed"),
    ("workouts_today", "Workouts Today", "#0d9488"),
    ("total_revenue", "Total Revenue (Rs)", "#0891b2"),
    ("month_revenue", "This Month Revenue (Rs)", "#db2777"),
)

cards_frame = ttk.Frame(dash_tab)
cards_frame.pack(fill="x")
card_values = {}

for i in range(len(card_info)):
    key = card_info[i][0]
    caption = card_info[i][1]
    color = card_info[i][2]

    card = tk.Frame(cards_frame, bg=color, padx=16, pady=12)
    card.grid(row=i // 4, column=i % 4, padx=8, pady=8, sticky="nsew")
    cards_frame.columnconfigure(i % 4, weight=1)

    value_label = tk.Label(card, text="0", font=("Arial", 26, "bold"), bg=color, fg="white")
    value_label.pack(anchor="w")
    tk.Label(card, text=caption, font=("Arial", 10), bg=color, fg="white").pack(anchor="w")
    card_values[key] = value_label

# Neeche 4 white panels: 3 bar charts + expiring list
panels = ttk.Frame(dash_tab)
panels.pack(fill="both", expand=True, pady=8)


def make_panel(title, column):
    box = tk.Frame(panels, bg="white", padx=10, pady=8,
                   highlightbackground="#cbd5e1", highlightthickness=1)
    box.grid(row=0, column=column, padx=8, sticky="nsew")
    panels.columnconfigure(column, weight=1)
    tk.Label(box, text=title, font=("Arial", 11, "bold"), bg="white", fg=DARK).pack(anchor="w", pady=(0, 6))
    return box


def make_chart(title, column):
    box = make_panel(title, column)
    canvas = tk.Canvas(box, width=240, height=150, bg="white", highlightthickness=0)
    canvas.pack(fill="both", expand=True)
    return canvas


gender_canvas = make_chart("Members by Gender", 0)
group_canvas = make_chart("Members by Age Group", 1)
slot_canvas = make_chart("Members by Time Slot", 2)
expiring_box = make_panel("Expiring in 7 Days", 3)
expiring_label = tk.Label(expiring_box, text="", justify="left", anchor="nw",
                          font=("Arial", 10), bg="white", fg=TEXT)
expiring_label.pack(fill="both", expand=True)


def draw_bars(canvas, data):
    """Dictionary se horizontal bar chart banata hai."""
    canvas.delete("all")
    if len(data) == 0:
        canvas.create_text(8, 8, text="No data yet", anchor="nw", fill="#64748b")
        return

    biggest = max(data.values())
    y = 8
    number = 0
    for key in data:
        short_name = key.split(" ")[0]            # "Morning 06:00-09:00" -> "Morning"
        width = int(data[key] / biggest * 110)
        color = BAR_COLORS[number % len(BAR_COLORS)]
        canvas.create_text(4, y + 10, text=short_name, anchor="w", font=("Arial", 9), fill=TEXT)
        canvas.create_rectangle(80, y, 80 + width, y + 20, fill=color, outline="")
        canvas.create_text(80 + width + 6, y + 10, text=str(data[key]),
                           anchor="w", font=("Arial", 9, "bold"), fill=TEXT)
        y += 30
        number += 1


def refresh_dashboard():
    s = get_stats()
    for key in card_values:
        card_values[key].config(text=str(s[key]))

    draw_bars(gender_canvas, s["gender"])
    draw_bars(group_canvas, s["group"])
    draw_bars(slot_canvas, s["slot"])

    text = ""
    for item in s["expiring"]:
        # item ek tuple hai: (name, days_left)
        text += item[0] + " - " + str(item[1]) + " day(s) left\n"
    if text == "":
        text = "No plan is expiring soon."
    expiring_label.config(text=text)


# ==========================================================
# 10. MEMBERS TAB
# ==========================================================
make_title(member_tab, "MEMBER REGISTRATION")

m_form = ttk.Frame(member_tab)
m_form.pack()

make_label(m_form, "Full Name", 0, 0)
name_entry = make_entry(m_form, 0, 1, 24)
make_label(m_form, "Phone", 0, 2)
phone_entry = make_entry(m_form, 0, 3, 20)
make_label(m_form, "Age", 0, 4)
age_entry = make_entry(m_form, 0, 5, 10)

make_label(m_form, "Gender", 1, 0)
gender_combo = make_combo(m_form, GENDERS, 1, 1, 22)
make_label(m_form, "Plan", 1, 2)
plan_combo = make_combo(m_form, tuple(PLANS.keys()), 1, 3, 18)
make_label(m_form, "Start Date", 1, 4)
start_entry = make_entry(m_form, 1, 5, 14, date.today().isoformat())

make_label(m_form, "Time Slot", 2, 0)
slot_combo = make_combo(m_form, SLOTS, 2, 1, 22)
make_label(m_form, "Trainer Name", 2, 2)
trainer_entry = make_entry(m_form, 2, 3, 20)


def add_member():
    ok, msg = add_member_record(
        name_entry.get(), phone_entry.get(), age_entry.get(),
        gender_combo.get(), plan_combo.get(), start_entry.get(),
        slot_combo.get(), trainer_entry.get()
    )
    if ok:
        clear_member_form()
        refresh_all()
    show_result(ok, msg)


def clear_member_form():
    name_entry.delete(0, tk.END)
    phone_entry.delete(0, tk.END)
    age_entry.delete(0, tk.END)
    trainer_entry.delete(0, tk.END)
    start_entry.delete(0, tk.END)
    start_entry.insert(0, date.today().isoformat())


def renew_member():
    member_id = selected_value(member_tree)
    ok, msg = renew_member_record(member_id)
    if ok:
        refresh_all()
    show_result(ok, msg)


def delete_member():
    member_id = selected_value(member_tree)
    if member_id is None:
        messagebox.showwarning("Select Member", "Select a member first.")
        return
    if not messagebox.askyesno("Confirm", "Delete this member and all their records?"):
        return
    ok, msg = delete_member_record(member_id)
    att_member.set("")
    work_member.set("")
    pay_member.set("")
    report_member.set("")
    refresh_all()
    show_result(ok, msg)


m_buttons = ttk.Frame(member_tab)
m_buttons.pack(pady=6)
make_button(m_buttons, "Add Member", add_member, "Green").pack(side="left", padx=6)
make_button(m_buttons, "Renew Selected", renew_member, "Blue").pack(side="left", padx=6)
make_button(m_buttons, "Delete Selected", delete_member, "Red").pack(side="left", padx=6)
make_button(m_buttons, "Clear Form", clear_member_form, "Orange").pack(side="left", padx=6)

# Search + filter
m_search = ttk.Frame(member_tab)
m_search.pack(pady=4)
ttk.Label(m_search, text="Search (name / phone / ID):").pack(side="left", padx=4)
search_entry = ttk.Entry(m_search, width=25)
search_entry.pack(side="left", padx=4)
ttk.Label(m_search, text="Show:").pack(side="left", padx=4)
filter_combo = ttk.Combobox(
    m_search, values=("All", "Active", "Expired"), state="readonly", width=10
)
filter_combo.pack(side="left", padx=4)
filter_combo.set("All")

member_columns = (
    "ID", "Name", "Phone", "Age", "Group", "Gender",
    "Plan", "Expiry", "Slot", "Trainer", "Status", "Days Left",
)
member_widths = (40, 120, 100, 40, 55, 60, 70, 85, 150, 70, 65, 65)
member_frame, member_tree = make_table(member_tab, member_columns, member_widths, 11)
member_frame.pack(fill="both", expand=True, pady=6)


def refresh_members():
    clear_table(member_tree)
    word = search_entry.get().strip().lower()
    show = filter_combo.get()

    # Naye member upar dikhane ke liye ulta loop
    for i in range(len(members) - 1, -1, -1):
        m = members[i]
        status = get_status(m[7])

        if show != "All" and status != show:
            continue
        if word != "":
            haystack = (m[0] + " " + m[1] + " " + m[2]).lower()
            if word not in haystack:
                continue

        tag = ""
        if status == "Expired":
            tag = "expired"
        add_row(member_tree, (
            m[0], m[1], m[2], m[3], age_group(int(m[3])), m[4],
            m[5], m[7], m[8], m[9], status, days_left(m[7]),
        ), tag)


search_entry.bind("<KeyRelease>", lambda event: refresh_members())
filter_combo.bind("<<ComboboxSelected>>", lambda event: refresh_members())

# ==========================================================
# 11. ATTENDANCE TAB
# ==========================================================
make_title(attend_tab, "ATTENDANCE")

a_form = ttk.Frame(attend_tab)
a_form.pack()

make_label(a_form, "Member", 0, 0)
att_member = ttk.Combobox(a_form, width=30, state="readonly")
att_member.grid(row=0, column=1, padx=6, sticky="w")
make_label(a_form, "Date", 0, 2)
att_date = make_entry(a_form, 0, 3, 14, date.today().isoformat())
make_label(a_form, "Status", 1, 0)
att_status = make_combo(a_form, ("Present", "Absent"), 1, 1, 28)
make_label(a_form, "Check-in (HH:MM)", 1, 2)
att_time = make_entry(a_form, 1, 3, 14, now_time())


def save_attendance():
    member_id = get_member_id(att_member.get())
    status = att_status.get()
    if member_id is not None and status == "Present" and is_expired(member_id):
        if not messagebox.askyesno(
            "Membership Expired",
            "This member's plan has expired.\nMark present anyway?"
        ):
            return
    ok, msg = mark_attendance_record(
        member_id, att_date.get(), status, att_time.get()
    )
    if ok:
        att_time.delete(0, tk.END)
        att_time.insert(0, now_time())
        refresh_attendance()
        refresh_dashboard()
    show_result(ok, msg)


def delete_attendance():
    ok, msg = delete_attendance_record(selected_value(att_tree))
    if ok:
        refresh_attendance()
        refresh_dashboard()
    show_result(ok, msg)


a_buttons = ttk.Frame(attend_tab)
a_buttons.pack(pady=6)
make_button(a_buttons, "Save Attendance", save_attendance, "Green").pack(side="left", padx=6)
make_button(a_buttons, "Delete Selected", delete_attendance, "Red").pack(side="left", padx=6)

att_columns = ("ID", "Member", "Date", "Status", "Visit No.", "Check-in")
att_widths = (50, 200, 110, 90, 90, 90)
att_frame, att_tree = make_table(attend_tab, att_columns, att_widths, 14)
att_frame.pack(fill="both", expand=True, pady=6)


def refresh_attendance_members():
    att_member["values"] = member_options()


def refresh_attendance():
    clear_table(att_tree)
    for i in range(len(attendance) - 1, -1, -1):
        a = attendance[i]
        m = find_member(a[1])
        name = "(deleted)"
        if m is not None:
            name = m[1]
        add_row(att_tree, (a[0], name, a[2], a[3], a[4], a[5]))


# ==========================================================
# 12. WORKOUTS TAB
# ==========================================================
make_title(workout_tab, "WORKOUT TRACKING")

w_form = ttk.Frame(workout_tab)
w_form.pack()

make_label(w_form, "Member", 0, 0)
work_member = ttk.Combobox(w_form, width=28, state="readonly")
work_member.grid(row=0, column=1, padx=6, sticky="w")
make_label(w_form, "Date", 0, 2)
work_date = make_entry(w_form, 0, 3, 14, date.today().isoformat())
make_label(w_form, "Exercise", 0, 4)
exercise_combo = make_combo(w_form, EXERCISES, 0, 5, 14)

make_label(w_form, "Start (HH:MM)", 1, 0)
start_time_entry = make_entry(w_form, 1, 1, 12, "06:00")
make_label(w_form, "End (HH:MM)", 1, 2)
end_time_entry = make_entry(w_form, 1, 3, 14, "07:00")
make_label(w_form, "Sets", 1, 4)
sets_entry = make_entry(w_form, 1, 5, 10, "3")

make_label(w_form, "Reps", 2, 0)
reps_entry = make_entry(w_form, 2, 1, 12, "10")
make_label(w_form, "Notes", 2, 2)
notes_entry = make_entry(w_form, 2, 3, 40)


def save_workout():
    ok, msg = add_workout_record(
        get_member_id(work_member.get()), work_date.get(),
        start_time_entry.get(), end_time_entry.get(),
        exercise_combo.get(), sets_entry.get(), reps_entry.get(),
        notes_entry.get()
    )
    if ok:
        notes_entry.delete(0, tk.END)
        refresh_workouts()
        refresh_dashboard()
    show_result(ok, msg)


def delete_workout():
    ok, msg = delete_workout_record(selected_value(work_tree))
    if ok:
        refresh_workouts()
        refresh_dashboard()
    show_result(ok, msg)


w_buttons = ttk.Frame(workout_tab)
w_buttons.pack(pady=6)
make_button(w_buttons, "Save Workout", save_workout, "Green").pack(side="left", padx=6)
make_button(w_buttons, "Delete Selected", delete_workout, "Red").pack(side="left", padx=6)

work_columns = (
    "ID", "Member", "Date", "Session", "Start", "End",
    "Minutes", "Exercise", "Sets", "Reps", "Notes",
)
work_widths = (40, 130, 90, 60, 55, 55, 65, 90, 45, 45, 200)
work_frame, work_tree = make_table(workout_tab, work_columns, work_widths, 13)
work_frame.pack(fill="both", expand=True, pady=6)


def refresh_workout_members():
    work_member["values"] = member_options()


def refresh_workouts():
    clear_table(work_tree)
    for i in range(len(workouts) - 1, -1, -1):
        w = workouts[i]
        m = find_member(w[1])
        name = "(deleted)"
        if m is not None:
            name = m[1]
        add_row(work_tree, (
            w[0], name, w[2], w[3], w[4], w[5],
            w[6], w[7], w[8], w[9], w[10],
        ))


# ==========================================================
# 13. PAYMENTS TAB
# ==========================================================
make_title(payment_tab, "FEES & PAYMENTS")

p_form = ttk.Frame(payment_tab)
p_form.pack()

make_label(p_form, "Member", 0, 0)
pay_member = ttk.Combobox(p_form, width=28, state="readonly")
pay_member.grid(row=0, column=1, padx=6, sticky="w")
make_label(p_form, "Amount (Rs)", 0, 2)
amount_entry = make_entry(p_form, 0, 3, 14)
make_label(p_form, "Note", 0, 4)
pay_note_entry = make_entry(p_form, 0, 5, 28)

total_label = ttk.Label(payment_tab, font=("Arial", 13, "bold"))


def save_payment():
    ok, msg = add_payment_record(
        get_member_id(pay_member.get()), amount_entry.get(),
        pay_note_entry.get(), "Other"
    )
    if ok:
        amount_entry.delete(0, tk.END)
        pay_note_entry.delete(0, tk.END)
        refresh_payments()
        refresh_dashboard()
    show_result(ok, msg)


make_button(payment_tab, "Save Payment", save_payment, "Green").pack(pady=6)
total_label.pack()

pay_columns = ("ID", "Member", "Date", "Amount (Rs)", "Type", "Note")
pay_widths = (50, 180, 100, 100, 90, 300)
pay_frame, pay_tree = make_table(payment_tab, pay_columns, pay_widths, 14)
pay_frame.pack(fill="both", expand=True, pady=6)


def refresh_payment_members():
    pay_member["values"] = member_options()


def refresh_payments():
    clear_table(pay_tree)
    total = 0
    for i in range(len(payments) - 1, -1, -1):
        p = payments[i]
        m = find_member(p[1])
        name = "(deleted)"
        if m is not None:
            name = m[1]
        total += int(p[3])
        add_row(pay_tree, (p[0], name, p[2], p[3], p[5], p[4]))
    total_label.config(text="Total Collected: Rs " + str(total))


# ==========================================================
# 14. MEMBER REPORT TAB
# ==========================================================
make_title(report_tab, "MEMBER REPORT")

r_form = ttk.Frame(report_tab)
r_form.pack()
make_label(r_form, "Member", 0, 0)
report_member = ttk.Combobox(r_form, width=32, state="readonly")
report_member.grid(row=0, column=1, padx=6)

report_box = tk.Text(report_tab, height=24, font=("Consolas", 11), state="disabled",
                     bg="white", fg=TEXT, padx=12, pady=10)


def show_report():
    text = build_member_report(get_member_id(report_member.get()))
    report_box.config(state="normal")
    report_box.delete("1.0", tk.END)
    report_box.insert(tk.END, text)
    report_box.config(state="disabled")


make_button(r_form, "Show Report", show_report, "Blue").grid(row=0, column=2, padx=6)
report_box.pack(fill="both", expand=True, pady=10)


def refresh_report_members():
    report_member["values"] = member_options()


# ==========================================================
# 15. START THE APP
# ==========================================================

def refresh_all():
    refresh_members()
    refresh_attendance_members()
    refresh_workout_members()
    refresh_payment_members()
    refresh_report_members()
    refresh_attendance()
    refresh_workouts()
    refresh_payments()
    refresh_dashboard()


status_bar = tk.Label(root, textvariable=status_var, anchor="w", padx=10, pady=5,
                      bg=DARK, fg="#cbd5e1", font=("Arial", 9))
status_bar.pack(side="bottom", fill="x")

banner = tk.Frame(root, bg=DARK)
banner.pack(side="top", fill="x")
tk.Label(banner, text="GYM MANAGEMENT SYSTEM", font=("Arial", 20, "bold"),
         bg=DARK, fg="white").pack(side="left", padx=20, pady=10)
tk.Label(banner, text=date.today().strftime("%A, %d %B %Y"), font=("Arial", 11),
         bg=DARK, fg="#94a3b8").pack(side="right", padx=20)

notebook.pack(fill="both", expand=True)

# Tab badalne par data refresh hota hai
notebook.bind("<<NotebookTabChanged>>", lambda event: refresh_all())

refresh_all()
set_status("Data folder: " + BASE_DIR)

root.mainloop()