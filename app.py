from flask import Flask, render_template, request, redirect, session
import pandas as pd
import psycopg2
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "secret123"

# ================= DATABASE =================
conn = psycopg2.connect(
    host="localhost",
    database="agroguide",
    user="postgres",
    password="0905"
)
cur = conn.cursor()


# ================= LANDING =================
@app.route("/")
def landing():
    return render_template("landing.html")


# ================= LOGIN PAGE =================
@app.route("/login")
def login():
    return render_template("login.html")


# ================= REGISTER PAGE =================
@app.route("/register")
def register():
    return render_template("register.html")


# ================= USER HOME =================
@app.route("/home")
def home():
    if "user" in session:
        return render_template("dashboard.html")
    return redirect("/login")


# ================= USER INPUT PAGE =================
@app.route("/input")
def input_page():
    if "user" in session:
        return render_template("Userinput.html")
    return redirect("/login")


# ================= REGISTER USER =================
@app.route("/register_user", methods=["POST"])
def register_user():
    fullname = request.form["fullname"]
    email = request.form["email"]
    username = request.form["username"]
    password = request.form["password"]
    city = request.form["city"]

    if username.lower() == "admin":
        return "Username 'admin' is not allowed!"

    hashed_password = generate_password_hash(password)

    try:
        cur.execute(
            """
            INSERT INTO users (fullname, email, username, password, city)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (fullname, email, username, hashed_password, city)
        )
        conn.commit()
        return redirect("/login")
    except Exception:
        conn.rollback()
        return "Username or Email already exists!"


# ================= LOGIN USER =================
@app.route("/login_user", methods=["POST"])
def login_user():
    username = request.form["username"]
    password = request.form["password"]

    if username.lower() == "admin":
        return "Use Admin Login!"

    cur.execute(
        "SELECT * FROM users WHERE username=%s OR email=%s",
        (username, username)
    )
    user = cur.fetchone()

    # users table expected:
    # id, fullname, email, username, password, city
    if user and check_password_hash(user[4], password):
        session["user"] = user[3]
        return redirect("/home")

    return "Invalid Username or Password"
\


# ================= CROP RECOMMEND =================
@app.route("/recommend", methods=["POST"])
def recommend():
    if "user" not in session:
        return redirect("/login")

    soil = request.form["soil_type"]
    season = request.form["season"]

    df = pd.read_csv("crop_data.csv")

    # lowercase matching
    df["soil_type"] = df["soil_type"].astype(str).str.lower()
    df["season"] = df["season"].astype(str).str.lower()

    # ✅ Filter only soil + season
    filtered = df[
        (df["soil_type"] == soil.lower()) &
        (df["season"] == season.lower())
    ]

    # ✅ Take top 3 rows
    result = filtered.head(3)

    # ✅ Convert to dictionary (for table)
    crops = result.to_dict(orient="records")

    return render_template("crop.html", crops=crops)


# ================= FERTILIZER PAGE =================
@app.route("/fertilizer")
def fertilizer():
    if "user" not in session:
        return redirect("/login")
    return render_template("fertilizer.html")


# ================= FERTILIZER RESULT =================
@app.route("/get_fertilizer", methods=["POST"])
def fertilizer_result():
    if "user" not in session:
        return redirect("/login")

    # Get form data
    crop = request.form["crop"]   # not used for filtering
    soil = request.form["soil_type"]
    season = request.form["season"]

    # Load CSV
    df = pd.read_csv("crop_data.csv")

    # Convert columns to lowercase (for matching)
    df["soil_type"] = df["soil_type"].astype(str).str.lower()
    df["season"] = df["season"].astype(str).str.lower()

    # Filter only soil + season
    filtered = df[
        (df["soil_type"] == soil.lower()) &
        (df["season"] == season.lower())
    ]

    # Get unique fertilizers
    fertilizers = filtered["fertilizer"].dropna().unique().tolist()

    # Remove duplicates + limit to 3
    fertilizers = list(dict.fromkeys(fertilizers))[:3]

    # If no result
    if not fertilizers:
        fertilizers = ["No suitable fertilizer found"]

    return render_template(
        "Fertilizer_result.html",
        crop=crop,
        soil=soil,
        season=season,
        fertilizers=fertilizers
    )


# ================= CROP GUIDE PAGE =================
@app.route("/crop_guide")
def crop_guide():
    if "user" not in session:
        return redirect("/login")

    guide_data = pd.read_csv("crop_guide.csv")
    crops = guide_data["crop"].unique()

    return render_template("crop_guide.html", crops=crops)


# ================= CROP GUIDE RESULT =================
@app.route("/crop_guide_result", methods=["POST"])
def crop_guide_result():
    if "user" not in session:
        return redirect("/login")

    crop_name = request.form["crop"]
    guide_data = pd.read_csv("crop_guide.csv")

    filtered = guide_data[
        guide_data["crop"].astype(str).str.lower() == crop_name.lower()
    ]

    if filtered.empty:
        return "Crop not found"

    result = filtered.iloc[0]

    return render_template(
        "crop_guide_result.html",
        crop=result["crop"],
        water=result["water_requirement"],
        fertilizer=result["fertilizer_timing"],
        harvest=result["harvest_time"]
    )


# ================= FEEDBACK PAGE =================
@app.route("/feedback")
def feedback():
    if "user" not in session:
        return redirect("/login")
    return render_template("feedback.html")


# ================= SUBMIT FEEDBACK =================
@app.route("/submit_feedback", methods=["POST"])
def submit_feedback():
    if "user" not in session:
        return redirect("/login")

    name = request.form["name"]
    message = request.form["message"]
    rating = request.form["rating"]

    cur.execute(
        "INSERT INTO feedback (name, message, rating) VALUES (%s, %s, %s)",
        (name, message, rating)
    )
    conn.commit()

    return render_template("feedback_success.html")


# ================= ABOUT =================
@app.route("/about")
def about():
    return render_template("about.html")


# ================= USER LOGOUT =================
@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect("/login")


# =========================================================
# ADMIN SECTION
# =========================================================

# ================= ADMIN LOGIN PAGE =================
@app.route("/admin_login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        cur.execute("SELECT * FROM admin WHERE username=%s", (username,))
        admin = cur.fetchone()

        # admin table expected:
        # id, username, password
        if admin and password == admin[2]:
            session["admin"] = admin[1]
            return redirect("/admin_dashboard")

        return "Invalid Admin Login"

    return render_template("admin_login.html")


# ================= ADMIN DASHBOARD =================
@app.route("/admin_dashboard")
def admin_dashboard():
    if "admin" not in session:
        return redirect("/admin_login")
    return render_template("admin_dashboard.html")


# ================= ADMIN VIEW USERS + SEARCH =================
@app.route("/admin_users", methods=["GET", "POST"])
def admin_users():
    if "admin" not in session:
        return redirect("/admin_login")

    search = ""

    if request.method == "POST":
        search = request.form["search"]

        cur.execute("""
            SELECT fullname, email, username, city
            FROM users
            WHERE
                fullname ILIKE %s OR
                email ILIKE %s OR
                username ILIKE %s OR
                city ILIKE %s
            ORDER BY fullname
        """, (f"%{search}%", f"%{search}%", f"%{search}%", f"%{search}%"))
    else:
        cur.execute("SELECT fullname, email, username, city FROM users ORDER BY fullname")

    users = cur.fetchall()
    return render_template("admin_users.html", data=users, search=search)


# ================= ADMIN DELETE USER =================
@app.route("/delete_user/<username>")
def delete_user(username):
    if "admin" not in session:
        return redirect("/admin_login")

    cur.execute("DELETE FROM users WHERE username=%s", (username,))
    conn.commit()

    return redirect("/admin_users")


# ================= ADMIN VIEW FEEDBACK =================
@app.route("/admin_feedback")
def admin_feedback():
    if "admin" not in session:
        return redirect("/admin_login")

    cur.execute("SELECT name, message, rating FROM feedback")
    feedback_data = cur.fetchall()

    return render_template("admin_feedback.html", data=feedback_data)


# ================= ADMIN VIEW CROP DATA =================
@app.route("/admin_crop_data")
def admin_crop_data():
    if "admin" not in session:
        return redirect("/admin_login")

    df = pd.read_csv("crop_data.csv")
    table_html = df.to_html(classes="table", index=False)

    return render_template("admin_crop_data.html", table_html=table_html)


# ================= ADMIN ADD CROP PAGE =================
@app.route("/admin_add_crop")
def admin_add_crop():
    if "admin" not in session:
        return redirect("/admin_login")

    return render_template("admin_add_crop.html")


# ================= SAVE NEW CROP DATA =================
@app.route("/save_crop_data", methods=["POST"])
def save_crop_data():
    if "admin" not in session:
        return redirect("/admin_login")

    soil_type = request.form["soil_type"]
    season = request.form["season"]
    rainfall = request.form["rainfall"]
    crop = request.form["crop"]
    fertilizer = request.form["fertilizer"]

    new_row = pd.DataFrame([{
        "soil_type": soil_type,
        "season": season,
        "rainfall": rainfall,
        "crop": crop,
        "fertilizer": fertilizer
    }])

    df = pd.read_csv("crop_data.csv")
    df = pd.concat([df, new_row], ignore_index=True)
    df.to_csv("crop_data.csv", index=False)

    return redirect("/admin_crop_data")


# ================= ADMIN VIEW CROP GUIDE DATA =================
@app.route("/admin_crop_guide_data")
def admin_crop_guide_data():
    if "admin" not in session:
        return redirect("/admin_login")

    df = pd.read_csv("crop_guide.csv")
    table_html = df.to_html(classes="table", index=False)

    return render_template("admin_crop_guide_data.html", table_html=table_html)


# ================= ADMIN ADD CROP GUIDE PAGE =================
@app.route("/admin_add_crop_guide")
def admin_add_crop_guide():
    if "admin" not in session:
        return redirect("/admin_login")

    return render_template("admin_add_crop_guide.html")


# ================= SAVE NEW CROP GUIDE DATA =================
@app.route("/save_crop_guide", methods=["POST"])
def save_crop_guide():
    if "admin" not in session:
        return redirect("/admin_login")

    crop = request.form["crop"]
    water = request.form["water_requirement"]
    fertilizer = request.form["fertilizer_timing"]
    harvest = request.form["harvest_time"]

    new_row = pd.DataFrame([{
        "crop": crop,
        "water_requirement": water,
        "fertilizer_timing": fertilizer,
        "harvest_time": harvest
    }])

    df = pd.read_csv("crop_guide.csv")
    df = pd.concat([df, new_row], ignore_index=True)
    df.to_csv("crop_guide.csv", index=False)

    return redirect("/admin_crop_guide_data")


# ================= ADMIN LOGOUT =================
@app.route("/admin_logout")
def admin_logout():
    session.pop("admin", None)
    return redirect("/admin_login")


# ================= RUN =================
if __name__ == "__main__":
    app.run(debug=True)