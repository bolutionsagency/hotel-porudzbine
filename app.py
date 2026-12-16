import os

from flask import Flask, render_template

from models import db

# folder instance je uvek pored app.py, iz kog god foldera da se aplikacija pokrene
FOLDER_APLIKACIJE = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, instance_path=os.path.join(FOLDER_APLIKACIJE, "instance"))
# baza je fajl hotel.db u folderu instance
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///hotel.db"
db.init_app(app)


@app.route("/")
def pocetna():
    return render_template("pocetna.html")


if __name__ == "__main__":
    app.run(debug=True)
