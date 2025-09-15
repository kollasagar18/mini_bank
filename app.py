from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from flask_migrate import Migrate
import os

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "change-this-in-prod")


app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/minibank")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
migrate = Migrate(app, db)

class Account(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    account_number = db.Column(db.BigInteger, unique=True, nullable=False)
    name = db.Column(db.String(150), nullable=False)
    age = db.Column(db.Integer, nullable=False)
    phone_number = db.Column(db.String(30))
    pin_hash = db.Column(db.String(200), nullable=False)
    balance = db.Column(db.Numeric(scale=2), default=0)

    def check_pin(self, pin):
        return check_password_hash(self.pin_hash, pin)


def next_account_number():
    last = Account.query.order_by(Account.account_number.desc()).first()
    if last:
        return last.account_number + 1
    return 10000000001


@app.route("/")
def index():
    return render_template("index.html")

@app.route("/create", methods=["GET", "POST"])
def create_account():
    if request.method == "POST":
        name = request.form["name"].strip()
        age = int(request.form["age"])
        phone = request.form.get("phone", "").strip()
        pin = request.form["pin"]
        acct_type = request.form.get("acct_type", "0")

        if age < 18:
            flash("Only users 18 or older can create an account.", "danger")
            return redirect(url_for("create_account"))

        # Basic validation
        if len(pin) < 4:
            flash("PIN must be at least 4 characters.", "danger")
            return redirect(url_for("create_account"))

        # create
        acct_num = next_account_number()
        acct = Account(
            account_number=acct_num,
            name=name,
            age=age,
            phone_number=phone,
            pin_hash=generate_password_hash(pin),
            balance=0
        )
        # If savings account requires initial deposit (example)
        if acct_type == "savings":
            acct.balance = 500

        db.session.add(acct)
        db.session.commit()
        flash(f"Account created. Your account number is {acct.account_number}", "success")
        return redirect(url_for("index"))
    return render_template("create_account.html")

@app.route("/deposit", methods=["GET", "POST"])
def deposit():
    if request.method == "POST":
        acc = request.form["account_number"]
        name = request.form["name"]
        pin = request.form["pin"]
        amount = float(request.form["amount"])
        acct = Account.query.filter_by(account_number=acc, name=name).first()
        if not acct or not acct.check_pin(pin):
            flash("Account not found or incorrect PIN.", "danger")
            return redirect(url_for("deposit"))
        acct.balance = acct.balance + amount
        db.session.commit()
        flash(f"Deposit successful. New balance ₹{acct.balance}", "success")
        return redirect(url_for("index"))
    return render_template("deposit.html")

@app.route("/withdraw", methods=["GET", "POST"])
def withdraw():
    if request.method == "POST":
        acc = request.form["account_number"]
        name = request.form["name"]
        pin = request.form["pin"]
        amount = float(request.form["amount"])
        acct = Account.query.filter_by(account_number=acc, name=name).first()
        if not acct or not acct.check_pin(pin):
            flash("Account not found or incorrect PIN.", "danger")
            return redirect(url_for("withdraw"))
        if amount > acct.balance:
            flash(f"Insufficient balance. Current ₹{acct.balance}", "danger")
            return redirect(url_for("withdraw"))
        acct.balance = acct.balance - amount
        db.session.commit()
        flash(f"Withdraw successful. New balance ₹{acct.balance}", "success")
        return redirect(url_for("index"))
    return render_template("withdraw.html")

@app.route("/balance", methods=["GET", "POST"])
def balance():
    if request.method == "POST":
        acc = request.form["account_number"]
        name = request.form["name"]
        pin = request.form["pin"]
        acct = Account.query.filter_by(account_number=acc, name=name).first()
        if not acct or not acct.check_pin(pin):
            flash("Account not found or incorrect PIN.", "danger")
            return redirect(url_for("balance"))
        return render_template("show_balance.html", acct=acct)
    return render_template("balance.html")

if __name__ == "__main__":
    app.run(debug=True, port=5000)
