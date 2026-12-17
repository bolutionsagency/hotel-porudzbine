import os
import secrets
from functools import wraps

import qrcode
import qrcode.image.svg
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from models import (db, Zaposleni, Kategorija, Stavka, Soba, QRKod, novi_token, MENADZER, RECEPCIONER,
                    IKONE_KATEGORIJA)

# folder instance je uvek pored app.py, iz kog god foldera da se aplikacija pokrene
FOLDER_APLIKACIJE = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, instance_path=os.path.join(FOLDER_APLIKACIJE, "instance"))
# ključ za sesiju se zadaje kroz promenljivu okruženja, a ovaj služi za lokalni rad
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "lokalni-kljuc-za-razvoj")
# baza je fajl hotel.db u folderu instance
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///hotel.db"
db.init_app(app)

FOLDER_SLIKE = os.path.join(FOLDER_APLIKACIJE, "static", "slike")
NAJVECA_SLIKA = 3 * 1024 * 1024
# zahtev veći od ovoga Flask odbija pre nego što stigne do rute
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024


def vrsta_slike(fajl):
    pocetak = fajl.read(12)
    fajl.seek(0)
    if pocetak.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if pocetak.startswith(b"\x89PNG"):
        return "png"
    if pocetak[:4] == b"RIFF" and pocetak[8:12] == b"WEBP":
        return "webp"
    return None


def velicina_fajla(fajl):
    fajl.seek(0, os.SEEK_END)
    velicina = fajl.tell()
    fajl.seek(0)
    return velicina


def obrisi_sliku(ime):
    if ime:
        putanja = os.path.join(FOLDER_SLIKE, ime)
        if os.path.exists(putanja):
            os.remove(putanja)


@app.errorhandler(413)
def prevelik_zahtev(greska):
    flash("Slika je prevelika. Najveća dozvoljena veličina je 3 MB.", "greska")
    return redirect(request.referrer or url_for("kategorije"))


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


@app.template_filter("broj")
def za_polje(iznos):
    return f"{float(iznos):g}".replace(".", ",")


@app.template_filter("dinari")
def u_dinarima(iznos):
    if iznos == int(iznos):
        tekst = f"{int(iznos):,}".replace(",", ".")
    else:
        tekst = f"{iznos:,.2f}".replace(",", " ").replace(".", ",").replace(" ", ".")
    return f"{tekst} din"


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


def jedinstveni_token():
    token = novi_token()
    while QRKod.query.filter_by(token=token).first():
        token = novi_token()
    return token


def link_sobe(token):
    return f"{request.host_url}soba/{token}"


def qr_kao_svg(tekst):
    slika = qrcode.make(tekst, image_factory=qrcode.image.svg.SvgPathImage, box_size=12, border=2)
    return slika.to_string(encoding="unicode")


def prikazi_sobe(otvoren=None, greske=None, podaci=None):
    sobe = Soba.query.order_by(Soba.sprat, Soba.broj_sobe).all()
    qr = {}
    for soba in sobe:
        kod = soba.aktivan_qr()
        if kod:
            qr[soba.broj_sobe] = {"token": kod.token, "link": link_sobe(kod.token), "svg": qr_kao_svg(link_sobe(kod.token))}
    return render_template("sobe.html", sobe=sobe, qr=qr, otvoren=otvoren, greske=greske or [], podaci=podaci or {})


def procitaj_sprat(greske):
    tekst = request.form.get("sprat", "").strip()
    try:
        sprat = int(tekst)
    except ValueError:
        greske.append("Sprat mora biti ceo broj.")
        return None
    if sprat < -3 or sprat > 100:
        greske.append("Sprat mora biti između -3 i 100.")
        return None
    return sprat


@app.route("/sobe")
@prijava_obavezna
@samo_menadzer
def sobe():
    return prikazi_sobe()


@app.route("/sobe/nova", methods=["POST"])
@prijava_obavezna
@samo_menadzer
def nova_soba():
    broj = request.form.get("broj_sobe", "").strip()
    greske = []
    if not broj:
        greske.append("Unesite broj sobe.")
    elif len(broj) > 10 or not broj.isalnum():
        greske.append("Broj sobe može imati najviše 10 slova i cifara, bez razmaka.")
    elif db.session.get(Soba, broj):
        greske.append(f"Soba {broj} već postoji.")
    sprat = procitaj_sprat(greske)
    if greske:
        return prikazi_sobe("nova", greske, request.form)

    soba = Soba(broj_sobe=broj, sprat=sprat)
    db.session.add(soba)
    db.session.add(QRKod(token=jedinstveni_token(), soba=soba, sifra_zaposlenog=session["sifra_zaposlenog"]))
    db.session.commit()
    flash(f"Soba {broj} je dodata i dobila je QR kod.", "uspeh")
    return redirect(url_for("sobe"))


@app.route("/sobe/<broj>/izmena", methods=["POST"])
@prijava_obavezna
@samo_menadzer
def izmeni_sobu(broj):
    soba = db.get_or_404(Soba, broj)
    greske = []
    sprat = procitaj_sprat(greske)
    if greske:
        return prikazi_sobe(broj, greske, request.form)
    soba.sprat = sprat
    db.session.commit()
    flash(f"Soba {broj} je sačuvana.", "uspeh")
    return redirect(url_for("sobe"))


@app.route("/sobe/<broj>/novi-kod", methods=["POST"])
@prijava_obavezna
@samo_menadzer
def novi_qr_kod(broj):
    soba = db.get_or_404(Soba, broj)
    # PR9 i PR11: stari kod prestaje da važi, a soba dobija novi
    stari = soba.aktivan_qr()
    if stari:
        stari.aktivan = False
        db.session.flush()
    db.session.add(QRKod(token=jedinstveni_token(), soba=soba, sifra_zaposlenog=session["sifra_zaposlenog"]))
    db.session.commit()
    flash(f"Soba {broj} ima novi QR kod. Stari link više ne radi.", "uspeh")
    return redirect(url_for("sobe"))


@app.route("/sobe/<broj>/brisanje", methods=["POST"])
@prijava_obavezna
@samo_menadzer
def obrisi_sobu(broj):
    soba = db.get_or_404(Soba, broj)
    if soba.porudzbine:
        flash(f"Iz sobe {broj} je već poručivano i ne može da se obriše.", "greska")
        return redirect(url_for("sobe"))
    for kod in soba.qr_kodovi:
        db.session.delete(kod)
    db.session.delete(soba)
    db.session.commit()
    flash(f"Soba {broj} je obrisana.", "uspeh")
    return redirect(url_for("sobe"))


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


@app.route("/stavke/nova", methods=["POST"])
@app.route("/stavke/<int:sifra>/izmena", methods=["POST"])
@prijava_obavezna
@samo_menadzer
def stavka_forma(sifra=None):
    stavka = None
    if sifra is not None:
        stavka = db.get_or_404(Stavka, sifra)

    naziv = request.form.get("naziv", "").strip()
    opis = request.form.get("opis", "").strip()
    cena_tekst = request.form.get("cena", "").strip().replace(",", ".")
    kategorija = db.session.get(Kategorija, request.form.get("sifra_kategorije", type=int) or 0)

    greske = []
    if not naziv:
        greske.append("Unesite naziv stavke.")
    elif len(naziv) > 100:
        greske.append("Naziv može imati najviše 100 znakova.")
    if len(opis) > 300:
        greske.append("Opis može imati najviše 300 znakova.")
    cena = None
    if not cena_tekst:
        greske.append("Unesite cenu.")
    else:
        try:
            cena = round(float(cena_tekst), 2)
        except ValueError:
            greske.append("Cena mora biti broj, na primer 450 ili 450,50.")
        else:
            if cena < 0 or cena > 1000000:
                greske.append("Cena mora biti između 0 i 1.000.000 dinara.")
    if kategorija is None:
        greske.append("Izaberite kategoriju.")
    slika = request.files.get("slika")
    nastavak = None
    if slika and slika.filename:
        nastavak = vrsta_slike(slika)
        if nastavak is None:
            greske.append("Slika mora biti u formatu JPG, PNG ili WEBP.")
        elif velicina_fajla(slika) > NAJVECA_SLIKA:
            greske.append("Slika je prevelika. Najveća dozvoljena veličina je 3 MB.")

    if greske:
        # stranica kategorije se prikazuje ponovo, sa otvorenim prozorom i upisanim podacima
        povratak = stavka.kategorija if stavka else kategorija
        if povratak is None:
            flash("Izaberite kategoriju.", "greska")
            return redirect(url_for("kategorije"))
        prozor = {"akcija": request.path, "stavka": stavka, "podaci": request.form, "greske": greske}
        return prikazi_kategoriju(povratak, prozor)

    if stavka is None:
        stavka = Stavka()
        db.session.add(stavka)
    stavka.naziv = naziv
    stavka.opis = opis or None
    stavka.cena = cena
    stavka.kategorija = kategorija
    if nastavak:
        # nasumičan dodatak u imenu, da nova slika ne prepiše postojeću sa istim imenom
        ime_bez_nastavka = os.path.splitext(secure_filename(slika.filename))[0] or "slika"
        novo_ime = f"{secrets.token_hex(4)}_{ime_bez_nastavka}.{nastavak}"
        os.makedirs(FOLDER_SLIKE, exist_ok=True)
        slika.save(os.path.join(FOLDER_SLIKE, novo_ime))
        obrisi_sliku(stavka.slika)
        stavka.slika = novo_ime
    elif request.form.get("ukloni_sliku") == "da":
        obrisi_sliku(stavka.slika)
        stavka.slika = None
    db.session.commit()
    flash(f"Stavka „{naziv}“ je sačuvana.", "uspeh")
    return redirect(url_for("kategorija", sifra=kategorija.sifra_kategorije))


@app.route("/stavke/<int:sifra>/aktivnost", methods=["POST"])
@prijava_obavezna
@samo_menadzer
def promeni_aktivnost_stavke(sifra):
    stavka = db.get_or_404(Stavka, sifra)
    stavka.aktivna = not stavka.aktivna
    db.session.commit()
    # prekidač šalje zahtev iz skripte i dobija samo novo stanje, bez ponovnog učitavanja strane
    if request.headers.get("X-Requested-With") == "fetch":
        return jsonify(aktivna=stavka.aktivna)
    return redirect(url_for("kategorija", sifra=stavka.sifra_kategorije))


@app.route("/stavke/<int:sifra>/brisanje", methods=["POST"])
@prijava_obavezna
@samo_menadzer
def obrisi_stavku(sifra):
    stavka = db.get_or_404(Stavka, sifra)
    sifra_kategorije = stavka.sifra_kategorije
    # PR7
    if stavka.sadrzaj:
        flash(f"Stavka „{stavka.naziv}“ je već poručivana i ne može da se obriše. Možete da je isključite iz ponude.",
              "greska")
    else:
        obrisi_sliku(stavka.slika)
        db.session.delete(stavka)
        db.session.commit()
        flash(f"Stavka „{stavka.naziv}“ je obrisana.", "uspeh")
    return redirect(url_for("kategorija", sifra=sifra_kategorije))


@app.route("/kategorije")
@prijava_obavezna
@samo_menadzer
def kategorije():
    lista = Kategorija.query.order_by(Kategorija.naziv).all()
    return render_template("kategorije.html", kategorije=lista)


@app.route("/kategorije/<int:sifra>")
@prijava_obavezna
@samo_menadzer
def kategorija(sifra):
    return prikazi_kategoriju(db.get_or_404(Kategorija, sifra))


def prikazi_kategoriju(kategorija, prozor=None):
    pretraga = request.args.get("pretraga", "").strip()
    upit = Stavka.query.filter_by(sifra_kategorije=kategorija.sifra_kategorije)
    if pretraga:
        upit = upit.filter(Stavka.naziv.ilike(f"%{pretraga}%"))
    lista = upit.order_by(Stavka.naziv).all()
    kategorije = Kategorija.query.order_by(Kategorija.naziv).all()
    return render_template("kategorija.html", kategorija=kategorija, stavke=lista, pretraga=pretraga,
                           kategorije=kategorije, prozor=prozor)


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
