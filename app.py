import os
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import check_password_hash

from models import db, Zaposleni

# folder instance je uvek pored app.py, iz kog god foldera da se aplikacija pokrene
FOLDER_APLIKACIJE = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, instance_path=os.path.join(FOLDER_APLIKACIJE, "instance"))
# ključ za sesiju se zadaje kroz promenljivu okruženja, a ovaj služi za lokalni rad
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "lokalni-kljuc-za-razvoj")
# baza je fajl hotel.db u folderu instance
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///hotel.db"
db.init_app(app)


def prijava_obavezna(funkcija):
    @wraps(funkcija)
    def provera(*args, **kwargs):
        if "sifra_zaposlenog" not in session:
            flash("Prvo se prijavite.", "greska")
            return redirect(url_for("prijava"))
        return funkcija(*args, **kwargs)
    return provera


@app.route("/")
@prijava_obavezna
def pocetna():
    return render_template("pocetna.html")


@app.route("/prijava", methods=["GET", "POST"])
def prijava():
    if request.method == "GET":
        if "sifra_zaposlenog" in session:
            return redirect(url_for("pocetna"))
        return render_template("prijava.html", korisnicko_ime="")

    korisnicko_ime = request.form.get("korisnicko_ime", "").strip()
    lozinka = request.form.get("lozinka", "")
    if not korisnicko_ime or not lozinka:
        flash("Unesite korisničko ime i lozinku.", "greska")
        return render_template("prijava.html", korisnicko_ime=korisnicko_ime)

    zaposleni = Zaposleni.query.filter_by(korisnicko_ime=korisnicko_ime).first()
    if zaposleni is None or not check_password_hash(zaposleni.lozinka, lozinka):
        flash("Pogrešno korisničko ime ili lozinka.", "greska")
        return render_template("prijava.html", korisnicko_ime=korisnicko_ime)

    session.clear()
    session["sifra_zaposlenog"] = zaposleni.sifra_zaposlenog
    session["uloga"] = zaposleni.uloga
    session["ime"] = f"{zaposleni.ime} {zaposleni.prezime}"
    return redirect(url_for("pocetna"))


@app.route("/odjava")
def odjava():
    session.clear()
    flash("Odjavili ste se.", "uspeh")
    return redirect(url_for("prijava"))


if __name__ == "__main__":
    app.run(debug=True)
