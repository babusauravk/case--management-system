from flask import Flask, render_template, request, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

app = Flask(__name__)
app.secret_key = "supersecretkey"  # required for session management

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///cases.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
migrate = Migrate(app, db)

# ----------------------
# MODELS
# ----------------------
class Client(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    cases = db.relationship('Case', backref='client', lazy=True)

class Judge(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    specialization = db.Column(db.String(100))
    cases = db.relationship('Case', backref='judge', lazy=True)

class Case(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(100))
    priority = db.Column(db.String(50))
    status = db.Column(db.String(50), default="Pending")
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'), nullable=False)
    judge_id = db.Column(db.Integer, db.ForeignKey('judge.id'))

# ----------------------
# AUTHENTICATION ROUTES
# ----------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        role = request.form["role"]

        # Admin login (hardcoded email for now)
        if role == "admin" and email == "admin@system.com":
            session["role"] = "admin"
            return redirect(url_for("admin_dashboard"))

        # Judge login
        if role == "judge":
            judge = Judge.query.filter_by(email=email).first()
            if judge:
                session["role"] = "judge"
                session["judge_id"] = judge.id
                return redirect(url_for("judge_dashboard"))

        # Client login (auto-register if not exists)
        if role == "client":
            client = Client.query.filter_by(email=email).first()
            if not client:
                client = Client(name="Client", email=email)
                db.session.add(client)
                db.session.commit()
            session["role"] = "client"
            session["client_id"] = client.id
            return redirect(url_for("client_dashboard"))

        return "Invalid login", 401

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# ----------------------
# CLIENT DASHBOARD
# ----------------------
@app.route("/client", methods=["GET", "POST"])
def client_dashboard():
    if "role" not in session or session["role"] != "client":
        return redirect(url_for("login"))

    if request.method == "POST":
        title = request.form["title"]
        description = request.form["description"]
        priority = request.form["priority"]

        # Always link case to logged-in client
        client_id = session["client_id"]

        new_case = Case(
            title=title,
            description=description,
            priority=priority,
            client_id=client_id
        )
        db.session.add(new_case)
        db.session.commit()

        return redirect(url_for("client_dashboard"))

    # Show only this client’s cases
    cases = Case.query.filter_by(client_id=session["client_id"]).all()
    return render_template("client_dashboard.html", cases=cases)


# ----------------------
# JUDGE DASHBOARD
# ----------------------
@app.route("/judge")
def judge_dashboard():
    if "role" not in session or session["role"] != "judge":
        return redirect(url_for("login"))

    judge_id = session["judge_id"]
    cases = Case.query.filter_by(judge_id=judge_id).all()
    return render_template("judge_dashboard.html", cases=cases)

@app.route("/judge/update/<int:case_id>", methods=["POST"])
def update_case_status(case_id):
    if "role" not in session or session["role"] != "judge":
        return redirect(url_for("login"))

    new_status = request.form.get("status")
    case = Case.query.get(case_id)
    if case and new_status:
        case.status = new_status
        db.session.commit()
    return redirect(url_for("judge_dashboard"))

# ----------------------
# ADMIN DASHBOARD
# ----------------------
@app.route("/admin")
def admin_dashboard():
    if "role" not in session or session["role"] != "admin":
        return redirect(url_for("login"))

    cases = Case.query.all()
    judges = Judge.query.all()
    return render_template("admin_dashboard.html", cases=cases, judges=judges)

@app.route("/admin/add_judge", methods=["POST"])
def add_judge():
    if "role" not in session or session["role"] != "admin":
        return redirect(url_for("login"))

    name = request.form["name"]
    email = request.form["email"]
    specialization = request.form["specialization"]

    new_judge = Judge(name=name, email=email, specialization=specialization)
    db.session.add(new_judge)
    db.session.commit()

    return redirect(url_for("admin_dashboard"))

@app.route("/admin/assign/<int:case_id>", methods=["POST"])
def assign_case(case_id):
    if "role" not in session or session["role"] != "admin":
        return redirect(url_for("login"))

    judge_id = request.form.get("judge_id")
    case = Case.query.get(case_id)
    if case and judge_id:
        case.judge_id = int(judge_id)
        db.session.commit()
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/category/<int:case_id>", methods=["POST"])
def update_category(case_id):
    if "role" not in session or session["role"] != "admin":
        return redirect(url_for("login"))

    category = request.form.get("category")
    case = Case.query.get(case_id)
    if case and category:
        case.category = category
        db.session.commit()
    return redirect(url_for("admin_dashboard"))

@app.route("/")
def home():
    return render_template("index.html")






# ----------------------
# RUN APP
# ----------------------
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
