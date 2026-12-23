import os
import shutil
from datetime import datetime, timedelta

from werkzeug.security import generate_password_hash

from app import app, FOLDER_SLIKE
from models import (db, Status, Zaposleni, Kategorija, Stavka, Soba, QRKod, Porudzbina, SadrzajPorudzbine,
                    Odluka, Isporuka, novi_token, MENADZER, RECEPCIONER,
                    NA_CEKANJU, PRIHVACENA, ODBIJENA, ISPORUCENA, OTKAZANA)


def porudzbina(soba, pre, stavke, napomena=None, telefon=None):
    p = Porudzbina(soba=soba, datum_vreme=datetime.now() - pre, napomena=napomena, telefon=telefon,
                   sifra_statusa=NA_CEKANJU)
    for stavka, kolicina, cena in stavke:
        p.sadrzaj.append(SadrzajPorudzbine(stavka=stavka, kolicina=kolicina, cena=cena))
    db.session.add(p)
    return p


def prihvati(p, zaposleni, minuta, posle=2):
    p.odluka = Odluka(prihvacena=True, vreme_cekanja=minuta, zaposleni=zaposleni,
                      datum_vreme=p.datum_vreme + timedelta(minutes=posle))
    p.sifra_statusa = PRIHVACENA


def odbij(p, zaposleni, razlog, posle=3):
    p.odluka = Odluka(prihvacena=False, razlog_odbijanja=razlog, zaposleni=zaposleni,
                      datum_vreme=p.datum_vreme + timedelta(minutes=posle))
    p.sifra_statusa = ODBIJENA


def isporuci(p, zaposleni, posle):
    p.isporuka = Isporuka(zaposleni=zaposleni, datum_vreme=p.datum_vreme + timedelta(minutes=posle))
    p.sifra_statusa = ISPORUCENA


def prenesi_probne_slike():
    # probne fotografije stavki i naslovne strane su u repozitorijumu, a aplikacija ih čita iz static/slike
    izvor = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "pocetne_slike")
    os.makedirs(FOLDER_SLIKE, exist_ok=True)
    for ime in os.listdir(izvor):
        if not os.path.exists(os.path.join(FOLDER_SLIKE, ime)):
            shutil.copy(os.path.join(izvor, ime), FOLDER_SLIKE)


def napuni_bazu():
    db.drop_all()
    db.create_all()
    prenesi_probne_slike()

    db.session.add_all([
        Status(sifra_statusa=NA_CEKANJU, naziv="Na čekanju"),
        Status(sifra_statusa=PRIHVACENA, naziv="Prihvaćena"),
        Status(sifra_statusa=ODBIJENA, naziv="Odbijena"),
        Status(sifra_statusa=ISPORUCENA, naziv="Isporučena"),
        Status(sifra_statusa=OTKAZANA, naziv="Otkazana"),
    ])

    menadzer = Zaposleni(ime="Milica", prezime="Jovanović", korisnicko_ime="menadzer",
                         lozinka=generate_password_hash("menadzer123"), uloga=MENADZER)
    stefan = Zaposleni(ime="Stefan", prezime="Petrović", korisnicko_ime="recepcija1",
                       lozinka=generate_password_hash("recepcija123"), uloga=RECEPCIONER)
    jelena = Zaposleni(ime="Jelena", prezime="Marković", korisnicko_ime="recepcija2",
                       lozinka=generate_password_hash("recepcija123"), uloga=RECEPCIONER)
    db.session.add_all([menadzer, stefan, jelena])

    hrana = Kategorija(naziv="Hrana", ikona="hrana")
    pice = Kategorija(naziv="Piće", ikona="pice")
    usluge = Kategorija(naziv="Usluge u sobi", ikona="usluge")
    prevoz = Kategorija(naziv="Prevoz", ikona="prevoz")

    dorucak = Stavka(naziv="Doručak u sobi", opis="Omlet, sir, šunka, hleb, puter i džem", cena=950,
                     kategorija=hrana, slika="dorucak.jpg")
    pljeskavica = Stavka(naziv="Pljeskavica sa pomfritom", opis="Pljeskavica 250 g, pomfrit i salata", cena=1100,
                         kategorija=hrana, slika="pljeskavica.jpg")
    salata = Stavka(naziv="Cezar salata", opis="Piletina, zelena salata, parmezan i krutoni", cena=890,
                    kategorija=hrana, slika="cezar-salata.jpg")
    palacinke = Stavka(naziv="Palačinke sa eurokremom", opis="Dve palačinke", cena=450, kategorija=hrana,
                       slika="palacinke.jpg")
    espreso = Stavka(naziv="Espreso", cena=220, kategorija=pice, slika="espreso.jpg")
    sok = Stavka(naziv="Ceđeni sok od pomorandže", opis="0,3 l", cena=350, kategorija=pice,
                 slika="sok-od-pomorandze.jpg")
    voda = Stavka(naziv="Mineralna voda", opis="0,75 l", cena=280, kategorija=pice, slika="mineralna-voda.jpg")
    vino = Stavka(naziv="Čaša crnog vina", opis="0,2 l", cena=450, kategorija=pice, slika="crno-vino.jpg")
    peskiri = Stavka(naziv="Dodatni peškiri", opis="Komplet od dva peškira", cena=0, kategorija=usluge,
                     slika="peskiri.jpg")
    jastuk = Stavka(naziv="Dodatni jastuk i ćebe", cena=0, kategorija=usluge, slika="jastuk-i-cebe.jpg")
    peglanje = Stavka(naziv="Peglanje košulje", opis="Cena po komadu", cena=400, kategorija=usluge,
                      slika="peglanje.jpg")
    ciscenje = Stavka(naziv="Vanredno čišćenje sobe", cena=1500, kategorija=usluge, slika="ciscenje-sobe.jpg")
    taksi = Stavka(naziv="Taksi do aerodroma", opis="Fiksna cena, do četiri putnika", cena=2900,
                   kategorija=prevoz, slika="taksi.jpg")
    transfer = Stavka(naziv="Transfer do autobuske stanice", cena=1200, kategorija=prevoz, slika="transfer.jpg")
    bicikl = Stavka(naziv="Iznajmljivanje bicikla", opis="Pola dana", cena=1000, aktivna=False,
                    kategorija=prevoz, slika="bicikl.jpg")
    db.session.add_all([dorucak, pljeskavica, salata, palacinke, espreso, sok, voda, vino,
                        peskiri, jastuk, peglanje, ciscenje, taksi, transfer, bicikl])

    sobe = {}
    for broj in ["101", "102", "103", "201", "202", "203"]:
        sobe[broj] = Soba(broj_sobe=broj, sprat=int(broj[0]))
        db.session.add(QRKod(token=novi_token(), soba=sobe[broj], zaposleni=menadzer,
                             datum_izdavanja=datetime.now() - timedelta(days=30)))
    db.session.flush()

    # soba 201 je dobila novi kod posle zloupotrebe, stari ostaje zapisan kao neaktivan (PR9)
    sobe["201"].aktivan_qr().aktivan = False
    db.session.flush()
    db.session.add(QRKod(token=novi_token(), soba=sobe["201"], zaposleni=menadzer,
                         datum_izdavanja=datetime.now() - timedelta(days=4)))

    # sok je ranije koštao 320 dinara, porudžbina pamti cenu iz tog trenutka
    p = porudzbina(sobe["101"], timedelta(days=3, hours=2), [(dorucak, 2, 950), (sok, 2, 320)])
    prihvati(p, stefan, 20)
    isporuci(p, stefan, 21)

    p = porudzbina(sobe["102"], timedelta(days=2, hours=5), [(pljeskavica, 1, 1100), (vino, 2, 450)])
    prihvati(p, jelena, 30)
    isporuci(p, jelena, 35)

    p = porudzbina(sobe["201"], timedelta(days=2), [(taksi, 1, 2900)])
    odbij(p, stefan, "Nema slobodnog vozila u traženo vreme. Možemo da ponudimo transfer.")

    p = porudzbina(sobe["103"], timedelta(days=1, hours=3), [(peskiri, 2, 0), (peglanje, 3, 400)])
    prihvati(p, stefan, 15)
    isporuci(p, stefan, 18)

    p = porudzbina(sobe["202"], timedelta(days=1), [(salata, 1, 890), (voda, 1, 280), (espreso, 2, 220)])
    prihvati(p, jelena, 40)
    isporuci(p, jelena, 44)

    p = porudzbina(sobe["101"], timedelta(minutes=60), [(palacinke, 2, 450), (espreso, 1, 220)])
    prihvati(p, jelena, 25)

    p = porudzbina(sobe["201"], timedelta(minutes=40), [(ciscenje, 1, 1500)])
    odbij(p, stefan, "Sobarice su trenutno zauzete, čišćenje je moguće posle 16 časova.")

    porudzbina(sobe["203"], timedelta(minutes=20), [(pljeskavica, 2, 1100), (voda, 2, 280)],
               napomena="Jednu pljeskavicu bez luka.", telefon="064 123 4567")
    porudzbina(sobe["102"], timedelta(minutes=5), [(jastuk, 1, 0)])

    db.session.commit()


if __name__ == "__main__":
    with app.app_context():
        napuni_bazu()
        print("Baza je napravljena i popunjena početnim podacima.")
        for soba in Soba.query.order_by(Soba.broj_sobe).all():
            print(f"Soba {soba.broj_sobe}: token {soba.aktivan_qr().token}")
