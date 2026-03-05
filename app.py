from flask import Flask, render_template, request, redirect, session,url_for
import mysql.connector
from groq import Groq

app = Flask(__name__)
app.secret_key = "secretkey"

# ================== GROQ AI ==================
client = Groq(api_key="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")

def ask_ai(prompt):
    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[{"role":"user","content":prompt}]
    )
    return response.choices[0].message.content

# ================== MYSQL ==================
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="Deekshamale@123",
    database="wedding_decor"
)
cursor = db.cursor()

# ================== LOGIN ==================
@app.route("/", methods=["GET","POST"])
def login():
    if request.method=="POST":
        user = request.form["username"]
        pwd = request.form["password"]

        cursor.execute("SELECT * FROM users WHERE username=%s AND password=%s",(user,pwd))
        data = cursor.fetchone()

        if data:
            session["user"]=user
            session["role"]=data[3].lower()
            return redirect("/dashboard")
        else:
            return "invalid usernamr or password"

    return render_template("login.html")

# ================== DASHBOARD ==================
@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/")
    return render_template("dashboard.html", user=session["user"], role=session["role"])

# ================== MATERIALS ==================
@app.route("/materials", methods=["GET","POST"])
def materials():

    if request.method == "POST":

        event_type = request.form["event_type"]
        name = request.form["name"]
        qty = request.form["quantity"]
        price = request.form["price"]

        # insert into database
        cursor.execute("""
            INSERT INTO materials(event_type,name,quantity,price)
            VALUES (%s,%s,%s,%s)
        """,(event_type,name,qty,price))

        db.commit()

        # redirect to AI estimation page
        return redirect("/estimate")

    cursor.execute("SELECT * FROM materials")
    data = cursor.fetchall()

    return render_template("materials.html", materials=data)

# ================== AI ESTIMATION ==================
@app.route("/estimate", methods=["POST"])
def estimate():

    event_type = request.form.get("event")

    # LOW COST EVENT FACTOR
    event_factor = {
        "Wedding": 1.1,
        "Reception": 1.05,
        "Engagement": 1.0,
        "Birthday": 0.95
    }

    factor = event_factor.get(event_type, 1)

    # user inputs
    flowers = float(request.form.get("flowers", 0))
    lights = float(request.form.get("lights", 0))
    fabric = float(request.form.get("fabric", 0))
    clothes = float(request.form.get("clothes", 0))

    # prices
    flower_price = 200
    light_price = 120
    fabric_price = 40
    cloth_price = 30

    # BASE MATERIAL COST
    material_cost = (
        (flowers * factor * flower_price) +
        (lights * factor * light_price) +
        (fabric * factor * fabric_price) +
        (clothes * factor * cloth_price)
    )

    # AI OPTIMIZATION
    optimization_factor = 0.75
    optimized_cost = material_cost * optimization_factor

    labour = optimized_cost * 0.08
    delivery = optimized_cost * 0.03
    profit = optimized_cost * 0.10

    final_total = optimized_cost + labour + delivery + profit

    # ✅ INSERT INTO DATABASE
    cursor.execute("""
        INSERT INTO estimates (event, material, labour, total)
        VALUES (%s, %s, %s, %s)
    """, (event_type, round(optimized_cost,2), round(labour,2), round(final_total,2)))

    # ✅ VERY IMPORTANT
    db.commit()

    return render_template(
        "estimate.html",
        material_cost=round(optimized_cost, 2),
        labour=round(labour, 2),
        delivery=round(delivery, 2),
        profit=round(profit, 2),
        final_total=round(final_total, 2)
    )
# ================== REPORTS ==================
@app.route("/reports")
def reports():

    # TOTAL EVENTS
    cursor.execute("SELECT COUNT(*) FROM estimates")
    total_events = cursor.fetchone()[0]

    # TOTAL MATERIAL COST
    cursor.execute("SELECT SUM(material) FROM estimates")
    total_material = cursor.fetchone()[0] or 0

    # TOTAL REVENUE (final total)
    cursor.execute("SELECT SUM(total) FROM estimates")
    total_revenue = cursor.fetchone()[0] or 0

    # TOTAL PROFIT
    cursor.execute("SELECT SUM(total - material) FROM estimates")
    total_profit = cursor.fetchone()[0] or 0

    # EVENT TABLE DATA
    cursor.execute("SELECT * FROM estimates ORDER BY id DESC")
    reports = cursor.fetchall()

    return render_template(
        "reports.html",
        total_events=total_events,
        total_material=total_material,
        total_revenue=total_revenue,
        total_profit=total_profit,
        reports=reports
    )
# ================== LOGOUT ==================
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__=="__main__":
    app.run(debug=True)