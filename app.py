import os
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import check_password_hash, generate_password_hash

from models import db, Zaposleni, Kategorija, MENADZER, RECEPCIONER, IKONE_KATEGORIJA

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
            return redirect(url_for("prijava"))
        zaposleni = db.session.get(Zaposleni, session["sifra_zaposlenog"])
        # PR12: deaktiviran zaposleni gubi pristup i ako je već bio prijavljen
        if zaposleni is None or not zaposleni.aktivan:
            session.clear()
            flash("Vaš nalog više nije aktivan. Obratite se menadžeru.", "greska")
            return redirect(url_for("prijava"))
        # uloga se čita iz baze, jer je menadžer u međuvremenu može promeniti
        session["uloga"] = zaposleni.uloga
        return funkcija(*args, **kwargs)
    return provera


# PR8: zaposlene, ponudu, sobe i statistiku vodi menadžer
def samo_menadzer(funkcija):
    @wraps(funkcija)
    def provera(*args, **kwargs):
        if session.get("uloga") != MENADZER:
            flash("Ovu stranicu može da otvori samo menadžer.", "greska")
            return redirect(url_for("pocetna"))
        return funkcija(*args, **kwargs)
    return provera


@app.template_filter("stavki")
def broj_stavki(broj):
    if broj % 10 == 1 and broj % 100 != 11:
        return f"{broj} stavka"
    if broj % 10 in (2, 3, 4) and broj % 100 not in (12, 13, 14):
        return f"{broj} stavke"
    return f"{broj} stavki"


@app.route("/")
@prijava_obavezna
def pocetna():
    return render_template("pocetna.html")


@app.route("/prijava", methods=["GET", "POST"])
def prijava():
    if request.method == "GET":
        if "sifra_zaposlenog" in session:
            return redirect(url_for("pocetna"))
        return render_template("prijava.html", korisnicko_ime="", neispravno=[])

    korisnicko_ime = request.form.get("korisnicko_ime", "").strip()
    lozinka = request.form.get("lozinka", "")

    greska = None
    neispravno = []
    if not korisnicko_ime and not lozinka:
        greska = "Unesite korisničko ime i lozinku."
        neispravno = ["korisnicko_ime", "lozinka"]
    elif not korisnicko_ime:
        greska = "Unesite korisničko ime."
        neispravno = ["korisnicko_ime"]
    elif not lozinka:
        greska = "Unesite lozinku."
        neispravno = ["lozinka"]
    else:
        zaposleni = Zaposleni.query.filter_by(korisnicko_ime=korisnicko_ime).first()
        if zaposleni is None or not check_password_hash(zaposleni.lozinka, lozinka):
            greska = "Korisničko ime ili lozinka nisu tačni."
            neispravno = ["korisnicko_ime", "lozinka"]
        elif not zaposleni.aktivan:
            greska = "Ovaj nalog je deaktiviran. Obratite se menadžeru."

    if greska:
        return render_template("prijava.html", korisnicko_ime=korisnicko_ime, greska=greska,
                               neispravno=neispravno)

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


@app.route("/zaposleni")
@prijava_obavezna
@samo_menadzer
def zaposleni():
    lista = Zaposleni.query.order_by(Zaposleni.prezime, Zaposleni.ime).all()
    return render_template("zaposleni.html", zaposleni=lista)


@app.route("/zaposleni/novi", methods=["GET", "POST"])
@app.route("/zaposleni/<int:sifra>/izmena", methods=["GET", "POST"])
@prijava_obavezna
@samo_menadzer
def zaposleni_forma(sifra=None):
    z = None
    if sifra is not None:
        z = db.get_or_404(Zaposleni, sifra)

    if request.method == "GET":
        podaci = z if z else {"uloga": RECEPCIONER}
        return render_template("zaposleni_forma.html", z=z, podaci=podaci)

    ime = request.form.get("ime", "").strip()
    prezime = request.form.get("prezime", "").strip()
    korisnicko_ime = request.form.get("korisnicko_ime", "").strip()
    lozinka = request.form.get("lozinka", "")
    uloga = request.form.get("uloga", "")

    greske = []
    if not ime or not prezime:
        greske.append("Ime i prezime su obavezni.")
    elif len(ime) > 50 or len(prezime) > 50:
        greske.append("Ime i prezime mogu imati najviše 50 znakova.")
    if not korisnicko_ime:
        greske.append("Korisničko ime je obavezno.")
    elif len(korisnicko_ime) > 30 or " " in korisnicko_ime:
        greske.append("Korisničko ime može imati najviše 30 znakova i ne sme imati razmak.")
    else:
        isti = Zaposleni.query.filter_by(korisnicko_ime=korisnicko_ime).first()
        if isti is not None and isti is not z:
            greske.append(f"Korisničko ime „{korisnicko_ime}“ je zauzeto.")
    # pri izmeni prazna lozinka znači da se lozinka ne menja
    if (z is None or lozinka) and len(lozinka) < 6:
        greske.append("Lozinka mora imati bar 6 znakova.")
    if uloga not in (MENADZER, RECEPCIONER):
        greske.append("Izaberite ulogu.")
    elif z is not None and z.sifra_zaposlenog == session["sifra_zaposlenog"] and uloga != z.uloga:
        greske.append("Ne možete sami sebi da promenite ulogu.")

    if greske:
        for greska in greske:
            flash(greska, "greska")
        return render_template("zaposleni_forma.html", z=z, podaci=request.form)

    if z is None:
        z = Zaposleni()
        db.session.add(z)
    z.ime = ime
    z.prezime = prezime
    z.korisnicko_ime = korisnicko_ime
    z.uloga = uloga
    if lozinka:
        z.lozinka = generate_password_hash(lozinka)
    db.session.commit()
    flash(f"Zaposleni {ime} {prezime} je sačuvan.", "uspeh")
    return redirect(url_for("zaposleni"))


@app.route("/zaposleni/<int:sifra>/brisanje", methods=["POST"])
@prijava_obavezna
@samo_menadzer
def obrisi_zaposlenog(sifra):
    z = db.get_or_404(Zaposleni, sifra)
    if z.sifra_zaposlenog == session["sifra_zaposlenog"]:
        flash("Ne možete da obrišete sami sebe.", "greska")
    elif z.qr_kodovi or z.odluke or z.isporuke:
        # PR12
        flash(f"{z.ime} {z.prezime} ima zabeležene radnje i ne može da se obriše, može samo da se deaktivira.",
              "greska")
    else:
        db.session.delete(z)
        db.session.commit()
        flash(f"Zaposleni {z.ime} {z.prezime} je obrisan.", "uspeh")
    return redirect(url_for("zaposleni"))


@app.route("/zaposleni/<int:sifra>/aktivnost", methods=["POST"])
@prijava_obavezna
@samo_menadzer
def promeni_aktivnost_zaposlenog(sifra):
    z = db.get_or_404(Zaposleni, sifra)
    if z.sifra_zaposlenog == session["sifra_zaposlenog"]:
        flash("Ne možete sami sebe da deaktivirate.", "greska")
        return redirect(url_for("zaposleni"))
    z.aktivan = not z.aktivan
    db.session.commit()
    if z.aktivan:
        flash(f"{z.ime} {z.prezime} je ponovo aktivan.", "uspeh")
    else:
        flash(f"{z.ime} {z.prezime} je deaktiviran i više ne može da se prijavi.", "uspeh")
    return redirect(url_for("zaposleni"))


@app.route("/kategorije")
@prijava_obavezna
@samo_menadzer
def kategorije():
    lista = Kategorija.query.order_by(Kategorija.naziv).all()
    return render_template("kategorije.html", kategorije=lista)


@app.route("/kategorije/nova", methods=["GET", "POST"])
@app.route("/kategorije/<int:sifra>/izmena", methods=["GET", "POST"])
@prijava_obavezna
@samo_menadzer
def kategorija_forma(sifra=None):
    kategorija = None
    if sifra is not None:
        kategorija = db.get_or_404(Kategorija, sifra)

    if request.method == "GET":
        naziv = kategorija.naziv if kategorija else ""
        ikona = kategorija.ikona if kategorija else "ostalo"
        return render_template("kategorija_forma.html", kategorija=kategorija, naziv=naziv, izabrana_ikona=ikona,
                               ikone=IKONE_KATEGORIJA)

    naziv = request.form.get("naziv", "").strip()
    ikona = request.form.get("ikona", "")
    greska = None
    if not naziv:
        greska = "Unesite naziv kategorije."
    elif len(naziv) > 50:
        greska = "Naziv kategorije može imati najviše 50 znakova."
    else:
        ista = Kategorija.query.filter_by(naziv=naziv).first()
        if ista is not None and ista is not kategorija:
            greska = f"Kategorija „{naziv}“ već postoji."
    if not greska and ikona not in IKONE_KATEGORIJA:
        greska = "Izaberite ikonu."

    if greska:
        flash(greska, "greska")
        return render_template("kategorija_forma.html", kategorija=kategorija, naziv=naziv, izabrana_ikona=ikona,
                               ikone=IKONE_KATEGORIJA)

    if kategorija is None:
        kategorija = Kategorija()
        db.session.add(kategorija)
    kategorija.naziv = naziv
    kategorija.ikona = ikona
    db.session.commit()
    flash(f"Kategorija „{naziv}“ je sačuvana.", "uspeh")
    return redirect(url_for("kategorije"))


@app.route("/kategorije/<int:sifra>/brisanje", methods=["POST"])
@prijava_obavezna
@samo_menadzer
def obrisi_kategoriju(sifra):
    kategorija = db.get_or_404(Kategorija, sifra)
    if kategorija.stavke:
        flash(f"Kategorija „{kategorija.naziv}“ ima stavke i ne može da se obriše.", "greska")
        return redirect(url_for("kategorije"))
    db.session.delete(kategorija)
    db.session.commit()
    flash(f"Kategorija „{kategorija.naziv}“ je obrisana.", "uspeh")
    return redirect(url_for("kategorije"))


if __name__ == "__main__":
    app.run(debug=True)
