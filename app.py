import os
import secrets
from functools import wraps

import qrcode
import qrcode.image.svg
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify, abort
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from datetime import datetime, date, timedelta

from models import (db, Zaposleni, Kategorija, Stavka, Soba, QRKod, Status, Porudzbina, SadrzajPorudzbine, Odluka,
                    Isporuka, novi_token, MENADZER, RECEPCIONER, IKONE_KATEGORIJA, NA_CEKANJU, PRIHVACENA, ODBIJENA,
                    ISPORUCENA, OTKAZANA)

# folder instance je uvek pored app.py, iz kog god foldera da se aplikacija pokrene
FOLDER_APLIKACIJE = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, instance_path=os.path.join(FOLDER_APLIKACIJE, "instance"))
# ključ za sesiju se zadaje kroz promenljivu okruženja, a ovaj služi za lokalni rad
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "lokalni-kljuc-za-razvoj")
# baza je fajl hotel.db u folderu instance, a testovi zadaju svoju preko promenljive BAZA
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("BAZA", "sqlite:///hotel.db")
db.init_app(app)

# sat od kog se prijavljuju novi gosti
SAT_PRIJAVE = 15

# podaci hotela koje gost vidi u delu Info
HOTEL = {
    "naziv": "Hotel Lipa",
    "adresa": "Bulevar despota Stefana 12, Beograd",
    "telefon": "+381 11 123 4567",
    "wifi_mreza": "Lipa-Gost",
    "wifi_lozinka": "lipa2026",
    "prijava": f"od {SAT_PRIJAVE}:00",
    "odjava": "do 11:00",
    "dorucak": "07:00 do 10:30, restoran u prizemlju",
}

app.jinja_env.globals["hotel"] = HOTEL

FOLDER_SLIKE = os.path.join(FOLDER_APLIKACIJE, "static", "slike")
NAJVECA_SLIKA = 3 * 1024 * 1024
# zahtev veći od ovoga Flask odbija pre nego što stigne do rute
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024


@app.url_defaults
def verzija_statickog_fajla(endpoint, vrednosti):
    # telefon pamti stari stil i skriptu; uz adresu ide vreme izmene fajla, pa se posle izmene učita nova verzija
    if endpoint == "static" and "filename" in vrednosti:
        putanja = os.path.join(app.static_folder, vrednosti["filename"])
        if os.path.exists(putanja):
            vrednosti["v"] = int(os.path.getmtime(putanja))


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
    return redirect(request.referrer or url_for("ponuda"))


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


def soba_po_tokenu(token):
    # PR1 i PR9: važi samo aktivan kod, stari kod posle zamene više ne otvara ponudu
    kod = QRKod.query.filter_by(token=token, aktivan=True).first()
    return kod.soba if kod else None


def porudzbine_za_gosta(soba, sada):
    # PR14: u vreme prijave novih gostiju spisak kreće iznova, da novi gost ne vidi tuđe porudžbine
    reset = sada.replace(hour=SAT_PRIJAVE, minute=0, second=0, microsecond=0)
    if sada < reset:
        reset -= timedelta(days=1)
    porudzbine = (Porudzbina.query.filter(Porudzbina.broj_sobe == soba.broj_sobe,
                                          Porudzbina.datum_vreme >= reset - timedelta(days=1))
                  .order_by(Porudzbina.datum_vreme.desc()).all())
    # posle reseta ostaju prihvaćene a neisporučene i one poslate u poslednjih sat vremena
    return [p for p in porudzbine if p.datum_vreme >= reset or p.sifra_statusa == PRIHVACENA
            or p.datum_vreme >= sada - timedelta(hours=1)]


def prikazi_ponudu(soba, token, prozor=None):
    ponuda = []
    for kategorija in Kategorija.query.order_by(Kategorija.naziv).all():
        # PR2: gost vidi samo stavke koje su u ponudi
        stavke = [s for s in kategorija.stavke if s.aktivna]
        if stavke:
            ponuda.append((kategorija, sorted(stavke, key=lambda s: s.naziv)))
    porudzbine = porudzbine_za_gosta(soba, datetime.now())
    aktivnih = sum(1 for p in porudzbine if p.sifra_statusa in (NA_CEKANJU, PRIHVACENA))
    # naslovna slika hotela je fajl static/slike/naslovna.jpg; dok ga nema, prikazuje se samo podloga u bojama
    naslovna = None
    if os.path.exists(os.path.join(FOLDER_SLIKE, "naslovna.jpg")):
        naslovna = url_for("static", filename="slike/naslovna.jpg")
    return render_template("gost.html", soba=soba, token=token, ponuda=ponuda, porudzbine=porudzbine,
                           aktivnih=aktivnih, prozor=prozor, naslovna=naslovna)


@app.route("/soba/<token>")
def gost(token):
    soba = soba_po_tokenu(token)
    if soba is None:
        return render_template("gost_nevazeci.html"), 404
    return prikazi_ponudu(soba, token)


@app.route("/soba/<token>/porudzbina", methods=["POST"])
def posalji_porudzbinu(token):
    soba = soba_po_tokenu(token)
    if soba is None:
        return render_template("gost_nevazeci.html"), 404

    greske = []
    izabrane = []
    for kljuc, vrednost in request.form.items():
        if not kljuc.startswith("kolicina_") or not vrednost.strip():
            continue
        try:
            kolicina = int(vrednost)
            stavka = db.session.get(Stavka, int(kljuc.removeprefix("kolicina_")))
        except ValueError:
            greske.append("Količina mora biti ceo broj.")
            continue
        if kolicina == 0:
            continue
        if stavka is None or not stavka.aktivna:
            greske.append("Jedna od izabranih stavki više nije u ponudi.")
        elif kolicina < 1 or kolicina > 20:
            greske.append(f"Količina za „{stavka.naziv}“ mora biti od 1 do 20.")
        else:
            izabrane.append((stavka, kolicina))
    # PR3
    if not greske and not izabrane:
        greske.append("Izaberite bar jednu stavku.")

    napomena = request.form.get("napomena", "").strip()
    telefon = request.form.get("telefon", "").strip()
    email = request.form.get("email", "").strip()
    if len(napomena) > 300:
        greske.append("Napomena može imati najviše 300 znakova.")
    if len(telefon) > 30:
        greske.append("Telefon može imati najviše 30 znakova.")
    if email and ("@" not in email or len(email) > 100):
        greske.append("Email adresa nije ispravna.")

    if greske:
        return prikazi_ponudu(soba, token, {"podaci": request.form, "greske": greske})

    # PR4: nova porudžbina je na čekanju, a cena se pamti onakva kakva je sada
    porudzbina = Porudzbina(soba=soba, sifra_statusa=NA_CEKANJU, napomena=napomena or None,
                            telefon=telefon or None, email=email or None)
    for stavka, kolicina in izabrane:
        porudzbina.sadrzaj.append(SadrzajPorudzbine(stavka=stavka, kolicina=kolicina, cena=stavka.cena))
    db.session.add(porudzbina)
    db.session.commit()
    flash("Porudžbina je primljena.", "potvrda")
    return redirect(url_for("gost", token=token))


@app.route("/soba/<token>/porudzbine/<int:sifra>/otkazi", methods=["POST"])
def otkazi_porudzbinu(token, sifra):
    soba = soba_po_tokenu(token)
    if soba is None:
        return render_template("gost_nevazeci.html"), 404
    porudzbina = db.get_or_404(Porudzbina, sifra)
    if porudzbina.broj_sobe != soba.broj_sobe:
        abort(404)
    # PR13: gost otkazuje samo dok recepcija nije odlučila; porudžbina ostaje u istoriji kao otkazana
    if porudzbina.sifra_statusa == OTKAZANA:
        flash("Porudžbina je već otkazana.", "greska")
    elif porudzbina.sifra_statusa != NA_CEKANJU:
        flash("Porudžbina je već obrađena i ne može da se otkaže. Pozovite recepciju.", "greska")
    else:
        porudzbina.sifra_statusa = OTKAZANA
        db.session.commit()
        flash("Porudžbina je otkazana.", "uspeh")
    return redirect(url_for("gost", token=token, _anchor="porudzbine"))


@app.route("/")
@prijava_obavezna
def pocetna():
    return redirect(url_for("porudzbine"))


@app.context_processor
def broj_novih_porudzbina():
    if "sifra_zaposlenog" not in session:
        return {}
    return {"broj_novih": Porudzbina.query.filter_by(sifra_statusa=NA_CEKANJU).count()}


@app.template_filter("pre")
def pre_koliko(vreme):
    minuta = int((datetime.now() - vreme).total_seconds() // 60)
    if minuta < 1:
        return "upravo"
    if minuta < 60:
        return f"pre {minuta} min"
    return vreme.strftime("%d.%m. %H:%M")


@app.route("/porudzbine")
@prijava_obavezna
def porudzbine():
    prikaz = request.args.get("prikaz", "nove")
    nove = Porudzbina.query.filter_by(sifra_statusa=NA_CEKANJU).order_by(Porudzbina.datum_vreme).all()
    prihvacene = Porudzbina.query.filter_by(sifra_statusa=PRIHVACENA).order_by(Porudzbina.datum_vreme).all()

    istorija = []
    status = request.args.get("status", type=int)
    soba = request.args.get("soba", "").strip()
    if prikaz == "istorija":
        upit = Porudzbina.query
        if status:
            upit = upit.filter_by(sifra_statusa=status)
        if soba:
            upit = upit.filter_by(broj_sobe=soba)
        istorija = upit.order_by(Porudzbina.datum_vreme.desc()).all()
    return render_template("porudzbine.html", prikaz=prikaz, nove=nove, prihvacene=prihvacene,
                           istorija=istorija, status=status, soba=soba, statusi=Status.query.all())


@app.route("/porudzbine/broj-novih")
@prijava_obavezna
def koliko_novih():
    # strana zaposlenog ovo proverava na svakih nekoliko sekundi i zvoni kad broj poraste
    return jsonify(broj=Porudzbina.query.filter_by(sifra_statusa=NA_CEKANJU).count())


def odgovor_akcije(poruka, uspeh=True):
    # skripta šalje formu bez osvežavanja strane i dobija samo poruku
    if request.headers.get("X-Requested-With") == "fetch":
        return jsonify(uspeh=uspeh, poruka=poruka)
    flash(poruka, "uspeh" if uspeh else "greska")
    return redirect(request.referrer or url_for("porudzbine"))


def procitaj_vreme_cekanja():
    vreme_cekanja = request.form.get("vreme_cekanja", type=int)
    # PR5: prihvatanje uz vreme čekanja
    if vreme_cekanja is None or vreme_cekanja < 1 or vreme_cekanja > 180:
        return None
    return vreme_cekanja


@app.route("/porudzbine/<int:sifra>/prihvati", methods=["POST"])
@prijava_obavezna
def prihvati_porudzbinu(sifra):
    porudzbina = db.get_or_404(Porudzbina, sifra)
    vreme_cekanja = procitaj_vreme_cekanja()
    # PR4: odluka se donosi samo za porudžbinu na čekanju
    if porudzbina.sifra_statusa != NA_CEKANJU:
        return odgovor_akcije(f"Porudžbina iz sobe {porudzbina.broj_sobe} je već obrađena.", False)
    if vreme_cekanja is None:
        return odgovor_akcije("Vreme čekanja mora biti od 1 do 180 minuta.", False)
    # PR10: pamti se ko je i kada doneo odluku
    porudzbina.odluka = Odluka(prihvacena=True, vreme_cekanja=vreme_cekanja,
                               sifra_zaposlenog=session["sifra_zaposlenog"])
    porudzbina.sifra_statusa = PRIHVACENA
    db.session.commit()
    return odgovor_akcije(f"Porudžbina iz sobe {porudzbina.broj_sobe} je prihvaćena, spremno za {vreme_cekanja} min.")


@app.route("/porudzbine/<int:sifra>/vreme", methods=["POST"])
@prijava_obavezna
def promeni_vreme_cekanja(sifra):
    porudzbina = db.get_or_404(Porudzbina, sifra)
    vreme_cekanja = procitaj_vreme_cekanja()
    if porudzbina.sifra_statusa != PRIHVACENA:
        return odgovor_akcije("Vreme može da se promeni samo prihvaćenoj porudžbini.", False)
    if vreme_cekanja is None:
        return odgovor_akcije("Vreme čekanja mora biti od 1 do 180 minuta.", False)
    # novo vreme se računa od ovog trenutka
    porudzbina.odluka.vreme_cekanja = vreme_cekanja
    porudzbina.odluka.datum_vreme = datetime.now()
    porudzbina.odluka.sifra_zaposlenog = session["sifra_zaposlenog"]
    db.session.commit()
    return odgovor_akcije(f"Porudžbina iz sobe {porudzbina.broj_sobe} će biti spremna za {vreme_cekanja} min.")


@app.route("/porudzbine/<int:sifra>/odbij", methods=["POST"])
@prijava_obavezna
def odbij_porudzbinu(sifra):
    porudzbina = db.get_or_404(Porudzbina, sifra)
    razlog = request.form.get("razlog", "").strip()
    if porudzbina.sifra_statusa != NA_CEKANJU:
        return odgovor_akcije(f"Porudžbina iz sobe {porudzbina.broj_sobe} je već obrađena.", False)
    # PR5: odbijanje uz razlog, koji gost vidi
    if not razlog or len(razlog) > 200:
        return odgovor_akcije("Upišite razlog odbijanja, najviše 200 znakova.", False)
    porudzbina.odluka = Odluka(prihvacena=False, razlog_odbijanja=razlog,
                               sifra_zaposlenog=session["sifra_zaposlenog"])
    porudzbina.sifra_statusa = ODBIJENA
    db.session.commit()
    return odgovor_akcije(f"Porudžbina iz sobe {porudzbina.broj_sobe} je odbijena.")


@app.route("/porudzbine/<int:sifra>/isporuci", methods=["POST"])
@prijava_obavezna
def isporuci_porudzbinu(sifra):
    porudzbina = db.get_or_404(Porudzbina, sifra)
    # PR6: isporučuje se samo prihvaćena porudžbina
    if porudzbina.sifra_statusa != PRIHVACENA:
        return odgovor_akcije(f"Porudžbina iz sobe {porudzbina.broj_sobe} nije prihvaćena ili je već isporučena.",
                              False)
    porudzbina.isporuka = Isporuka(sifra_zaposlenog=session["sifra_zaposlenog"])
    porudzbina.sifra_statusa = ISPORUCENA
    db.session.commit()
    return odgovor_akcije(f"Porudžbina iz sobe {porudzbina.broj_sobe} je isporučena.")


@app.route("/porudzbine/<int:sifra>/vrati", methods=["POST"])
@prijava_obavezna
def vrati_porudzbinu(sifra):
    porudzbina = db.get_or_404(Porudzbina, sifra)
    # greška se ispravlja korak unazad: isporučena postaje prihvaćena, a odluka se poništava
    if porudzbina.sifra_statusa == ISPORUCENA:
        db.session.delete(porudzbina.isporuka)
        porudzbina.sifra_statusa = PRIHVACENA
        poruka = f"Porudžbina iz sobe {porudzbina.broj_sobe} je vraćena među prihvaćene."
    elif porudzbina.sifra_statusa in (PRIHVACENA, ODBIJENA):
        db.session.delete(porudzbina.odluka)
        porudzbina.sifra_statusa = NA_CEKANJU
        poruka = f"Porudžbina iz sobe {porudzbina.broj_sobe} je vraćena na čekanje."
    elif porudzbina.sifra_statusa == OTKAZANA:
        return odgovor_akcije("Gost je otkazao ovu porudžbinu i ona ne može da se vrati.", False)
    else:
        return odgovor_akcije(f"Porudžbina iz sobe {porudzbina.broj_sobe} je već na čekanju.", False)
    db.session.commit()
    return odgovor_akcije(poruka)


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
    return prikazi_zaposlene()


def prikazi_zaposlene(prozor=None):
    lista = Zaposleni.query.order_by(Zaposleni.prezime, Zaposleni.ime).all()
    return render_template("zaposleni.html", zaposleni=lista, prozor=prozor)


@app.route("/zaposleni/novi", methods=["POST"])
@app.route("/zaposleni/<int:sifra>/izmena", methods=["POST"])
@prijava_obavezna
@samo_menadzer
def zaposleni_forma(sifra=None):
    z = None
    if sifra is not None:
        z = db.get_or_404(Zaposleni, sifra)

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
        naslov = f"{z.ime} {z.prezime}" if z else "Novi zaposleni"
        return prikazi_zaposlene({"akcija": request.path, "naslov": naslov, "izmena": z is not None,
                                  "podaci": request.form, "greske": greske})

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
    if request.headers.get("X-Requested-With") == "fetch":
        return jsonify(ukljuceno=z.aktivan)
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
        # ponuda se prikazuje ponovo, sa otvorenim prozorom i upisanim podacima
        prozor = {"akcija": request.path, "stavka": stavka, "podaci": request.form, "greske": greske}
        return prikazi_ponudu_menadzeru(prozor_stavke=prozor)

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
    return redirect(url_for("ponuda"))


@app.route("/stavke/<int:sifra>/aktivnost", methods=["POST"])
@prijava_obavezna
@samo_menadzer
def promeni_aktivnost_stavke(sifra):
    stavka = db.get_or_404(Stavka, sifra)
    stavka.aktivna = not stavka.aktivna
    db.session.commit()
    # prekidač šalje zahtev iz skripte i dobija samo novo stanje, bez ponovnog učitavanja strane
    if request.headers.get("X-Requested-With") == "fetch":
        return jsonify(ukljuceno=stavka.aktivna)
    return redirect(url_for("ponuda"))


@app.route("/stavke/<int:sifra>/brisanje", methods=["POST"])
@prijava_obavezna
@samo_menadzer
def obrisi_stavku(sifra):
    stavka = db.get_or_404(Stavka, sifra)
    # PR7
    if stavka.sadrzaj:
        flash(f"Stavka „{stavka.naziv}“ je već poručivana i ne može da se obriše. Možete da je isključite iz ponude.",
              "greska")
    else:
        obrisi_sliku(stavka.slika)
        db.session.delete(stavka)
        db.session.commit()
        flash(f"Stavka „{stavka.naziv}“ je obrisana.", "uspeh")
    return redirect(url_for("ponuda"))


@app.route("/ponuda")
@prijava_obavezna
@samo_menadzer
def ponuda():
    return prikazi_ponudu_menadzeru()


def prikazi_ponudu_menadzeru(prozor_stavke=None, prozor_kategorije=None):
    pretraga = request.args.get("pretraga", "").strip()
    sifra_kategorije = request.args.get("kategorija", type=int)
    stanje = request.args.get("stanje", "")
    upit = Stavka.query
    if sifra_kategorije:
        upit = upit.filter_by(sifra_kategorije=sifra_kategorije)
    # brojevi pored filtera stanja važe za izabranu kategoriju
    broj_svih = upit.count()
    broj_aktivnih = upit.filter_by(aktivna=True).count()
    if stanje == "aktivne":
        upit = upit.filter_by(aktivna=True)
    elif stanje == "iskljucene":
        upit = upit.filter_by(aktivna=False)
    stavke = upit.order_by(Stavka.naziv).all()
    # SQLite ne razlikuje velika i mala slova samo za slova bez kvačica, pa se pretraga radi u Pythonu
    if pretraga:
        stavke = [s for s in stavke if pretraga.lower() in s.naziv.lower()]
    kategorije = Kategorija.query.order_by(Kategorija.naziv).all()
    return render_template("ponuda.html", stavke=stavke, kategorije=kategorije, ikone=IKONE_KATEGORIJA,
                           pretraga=pretraga, sifra_kategorije=sifra_kategorije, stanje=stanje,
                           ukupno_stavki=Stavka.query.count(), broj_svih=broj_svih, broj_aktivnih=broj_aktivnih,
                           prozor=prozor_stavke,
                           prozor_kategorije=prozor_kategorije)


@app.route("/kategorije/nova", methods=["POST"])
@app.route("/kategorije/<int:sifra>/izmena", methods=["POST"])
@prijava_obavezna
@samo_menadzer
def kategorija_forma(sifra=None):
    kategorija = None
    if sifra is not None:
        kategorija = db.get_or_404(Kategorija, sifra)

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
        return prikazi_ponudu_menadzeru(prozor_kategorije={"akcija": request.path, "kategorija": kategorija,
                                                           "podaci": request.form, "greske": [greska]})

    if kategorija is None:
        kategorija = Kategorija()
        db.session.add(kategorija)
    kategorija.naziv = naziv
    kategorija.ikona = ikona
    db.session.commit()
    flash(f"Kategorija „{naziv}“ je sačuvana.", "uspeh")
    return redirect(url_for("ponuda", kategorija=kategorija.sifra_kategorije))


@app.route("/kategorije/<int:sifra>/brisanje", methods=["POST"])
@prijava_obavezna
@samo_menadzer
def obrisi_kategoriju(sifra):
    kategorija = db.get_or_404(Kategorija, sifra)
    if kategorija.stavke:
        flash(f"Kategorija „{kategorija.naziv}“ ima stavke i ne može da se obriše.", "greska")
        return redirect(url_for("ponuda", kategorija=sifra))
    db.session.delete(kategorija)
    db.session.commit()
    flash(f"Kategorija „{kategorija.naziv}“ je obrisana.", "uspeh")
    return redirect(url_for("ponuda"))


def procitaj_datum(tekst):
    try:
        return datetime.strptime(tekst, "%Y-%m-%d").date()
    except ValueError:
        return None


# boje grafikona, proverene da se razlikuju i kod slabijeg raspoznavanja boja
BOJE_GRAFIKONA = ["#0094a6", "#e07a2f", "#3e6fd8", "#b8870f", "#8a5cd6", "#d4507f"]
BOJE_STATUSA = {NA_CEKANJU: "#d19a00", PRIHVACENA: "#1b5e66", ODBIJENA: "#b42318", ISPORUCENA: "#1f7a4d",
                OTKAZANA: "#8a979a"}


def krug(delovi):
    # delovi su parovi (naziv, vrednost, boja); vraća udele i CSS za kružni grafikon
    ukupno = float(sum(vrednost for _, vrednost, _ in delovi))
    rezultat = []
    boje = []
    pocetak = 0
    for naziv, vrednost, boja in delovi:
        udeo = float(vrednost) / ukupno * 100 if ukupno else 0
        # tanak beli razmak između delova kruga
        razmak = 0.5 if len(delovi) > 1 and udeo > 1 else 0
        boje.append(f"{boja} {pocetak:.2f}% {pocetak + udeo - razmak:.2f}%")
        if razmak:
            boje.append(f"#fff {pocetak + udeo - razmak:.2f}% {pocetak + udeo:.2f}%")
        rezultat.append({"naziv": naziv, "vrednost": vrednost, "udeo": udeo, "boja": boja})
        pocetak += udeo
    return {"delovi": rezultat, "pozadina": "conic-gradient(" + ", ".join(boje) + ")" if boje else ""}


@app.route("/statistika")
@prijava_obavezna
@samo_menadzer
def statistika():
    danas = date.today()
    od = procitaj_datum(request.args.get("od", ""))
    do = procitaj_datum(request.args.get("do", ""))
    if request.args and (od is None or do is None or od > do):
        flash("Izaberite ispravan period: datum od ne sme biti posle datuma do.", "greska")
        od, do = None, None
    if od is None:
        od, do = danas - timedelta(days=29), danas
    periodi = [("Danas", danas, danas), ("7 dana", danas - timedelta(days=6), danas),
               ("30 dana", danas - timedelta(days=29), danas), ("Ovaj mesec", danas.replace(day=1), danas),
               ("90 dana", danas - timedelta(days=89), danas)]

    sve = Porudzbina.query.filter(
        Porudzbina.datum_vreme >= datetime.combine(od, datetime.min.time()),
        Porudzbina.datum_vreme < datetime.combine(do + timedelta(days=1), datetime.min.time()),
    ).all()
    # proces 3: prihod i promet računaju se samo od prihvaćenih i isporučenih porudžbina
    porudzbine = [p for p in sve if p.sifra_statusa in (PRIHVACENA, ISPORUCENA)]

    dani = [od + timedelta(days=i) for i in range((do - od).days + 1)]
    po_danima = {dan: {"broj": 0, "iznos": 0} for dan in dani}
    po_satima = [0] * 24
    po_stavkama = {}
    po_kategorijama = {}
    po_sobama = {}
    prihod = 0
    for p in porudzbine:
        iznos = p.ukupno()
        prihod += iznos
        po_danima[p.datum_vreme.date()]["broj"] += 1
        po_danima[p.datum_vreme.date()]["iznos"] += iznos
        po_satima[p.datum_vreme.hour] += 1
        soba = po_sobama.setdefault(p.broj_sobe, {"broj": 0, "iznos": 0})
        soba["broj"] += 1
        soba["iznos"] += iznos
        for red in p.sadrzaj:
            stavka = po_stavkama.setdefault(red.stavka.naziv, {"kolicina": 0, "prihod": 0})
            stavka["kolicina"] += red.kolicina
            stavka["prihod"] += red.kolicina * red.cena
            naziv_kategorije = red.stavka.kategorija.naziv
            po_kategorijama[naziv_kategorije] = po_kategorijama.get(naziv_kategorije, 0) + red.kolicina * red.cena

    kategorije = sorted(po_kategorijama.items(), key=lambda par: par[1], reverse=True)
    # posle šeste kategorije ostale se sabiraju u jedan deo, da boje ostanu razlučive
    if len(kategorije) > 6:
        kategorije = kategorije[:5] + [("Ostalo", sum(iznos for _, iznos in kategorije[5:]))]
    krug_kategorija = krug([(naziv, iznos, BOJE_GRAFIKONA[i]) for i, (naziv, iznos) in enumerate(kategorije)])

    statusi = Status.query.order_by(Status.sifra_statusa).all()
    krug_statusa = krug([(s.naziv, sum(1 for p in sve if p.sifra_statusa == s.sifra_statusa),
                          BOJE_STATUSA[s.sifra_statusa]) for s in statusi])

    odlucene = [p for p in sve if p.odluka]
    odbijene = sum(1 for p in odlucene if not p.odluka.prihvacena)
    cekanja = [p.odluka.vreme_cekanja for p in odlucene if p.odluka.prihvacena]

    stavke = sorted(po_stavkama.items(), key=lambda par: par[1]["kolicina"], reverse=True)[:8]
    sobe = sorted(po_sobama.items(), key=lambda par: par[1]["iznos"], reverse=True)
    return render_template("statistika.html", od=od, do=do, periodi=periodi, broj=len(porudzbine), prihod=prihod,
                           prosek=prihod / len(porudzbine) if porudzbine else 0,
                           odbijeno=odbijene / len(odlucene) * 100 if odlucene else 0,
                           cekanje=sum(cekanja) / len(cekanja) if cekanja else 0,
                           po_danima=po_danima, po_satima=po_satima, stavke=stavke, sobe=sobe,
                           krug_kategorija=krug_kategorija, krug_statusa=krug_statusa, ukupno_svih=len(sve))


if __name__ == "__main__":
    app.run(debug=True)
