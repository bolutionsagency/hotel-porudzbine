from flask import Flask, render_template

from models import db

app = Flask(__name__)
# baza je fajl hotel.db u folderu instance
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///hotel.db"
db.init_app(app)


@app.route("/")
def pocetna():
    return render_template("pocetna.html")


if __name__ == "__main__":
    app.run(debug=True)
