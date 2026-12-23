import secrets
from datetime import datetime, timedelta

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.engine import Engine

db = SQLAlchemy()

MENADZER = "Menadžer"
RECEPCIONER = "Recepcioner"

IKONE_KATEGORIJA = {
    "hrana": "Hrana",
    "pice": "Piće",
    "usluge": "Usluge",
    "prevoz": "Prevoz",
    "spa": "Opuštanje",
    "ostalo": "Ostalo",
}

# šifre iz tabele Status
NA_CEKANJU = 1
PRIHVACENA = 2
ODBIJENA = 3
ISPORUCENA = 4
OTKAZANA = 5


# SQLite proverava strane ključeve tek kad se ovo uključi
@event.listens_for(Engine, "connect")
def ukljuci_strane_kljuceve(veza, zapis):
    kursor = veza.cursor()
    kursor.execute("PRAGMA foreign_keys = ON")
    kursor.close()


def novi_token():
    return secrets.token_hex(4).upper()


class Zaposleni(db.Model):
    __tablename__ = "Zaposleni"
    __table_args__ = (
        db.CheckConstraint("uloga IN ('Menadžer', 'Recepcioner')", name="ck_zaposleni_uloga"),
    )

    sifra_zaposlenog = db.Column(db.Integer, primary_key=True)
    ime = db.Column(db.String(50), nullable=False)
    prezime = db.Column(db.String(50), nullable=False)
    korisnicko_ime = db.Column(db.String(30), nullable=False, unique=True)
    lozinka = db.Column(db.String(255), nullable=False)
    uloga = db.Column(db.String(20), nullable=False)
    aktivan = db.Column(db.Boolean, nullable=False, default=True)


class Kategorija(db.Model):
    __tablename__ = "Kategorija"

    sifra_kategorije = db.Column(db.Integer, primary_key=True)
    naziv = db.Column(db.String(50), nullable=False, unique=True)
    ikona = db.Column(db.String(20), nullable=False, default="ostalo")


class Stavka(db.Model):
    __tablename__ = "Stavka"
    __table_args__ = (
        db.CheckConstraint("cena >= 0", name="ck_stavka_cena"),
    )

    sifra_stavke = db.Column(db.Integer, primary_key=True)
    naziv = db.Column(db.String(100), nullable=False)
    opis = db.Column(db.String(300))
    cena = db.Column(db.Numeric(10, 2), nullable=False)
    slika = db.Column(db.String(200))
    aktivna = db.Column(db.Boolean, nullable=False, default=True)
    sifra_kategorije = db.Column(db.Integer, db.ForeignKey("Kategorija.sifra_kategorije"), nullable=False)

    kategorija = db.relationship("Kategorija", backref="stavke")


class Soba(db.Model):
    __tablename__ = "Soba"

    broj_sobe = db.Column(db.String(10), primary_key=True)
    sprat = db.Column(db.Integer, nullable=False)

    def aktivan_qr(self):
        for kod in self.qr_kodovi:
            if kod.aktivan:
                return kod
        return None


class QRKod(db.Model):
    __tablename__ = "QR_kod"
    __table_args__ = (
        # PR11: jedna soba ne može da ima dva aktivna koda
        db.Index("ix_jedan_aktivan_qr", "broj_sobe", unique=True, sqlite_where=db.text("aktivan = 1")),
    )

    sifra_qr = db.Column(db.Integer, primary_key=True)
    token = db.Column(db.String(20), nullable=False, unique=True)
    datum_izdavanja = db.Column(db.DateTime, nullable=False, default=datetime.now)
    aktivan = db.Column(db.Boolean, nullable=False, default=True)
    broj_sobe = db.Column(db.String(10), db.ForeignKey("Soba.broj_sobe"), nullable=False)
    sifra_zaposlenog = db.Column(db.Integer, db.ForeignKey("Zaposleni.sifra_zaposlenog"), nullable=False)

    soba = db.relationship("Soba", backref="qr_kodovi")
    zaposleni = db.relationship("Zaposleni", backref="qr_kodovi")


class Status(db.Model):
    __tablename__ = "Status"

    sifra_statusa = db.Column(db.Integer, primary_key=True, autoincrement=False)
    naziv = db.Column(db.String(20), nullable=False, unique=True)


class Porudzbina(db.Model):
    __tablename__ = "Porudzbina"

    sifra_porudzbine = db.Column(db.Integer, primary_key=True)
    datum_vreme = db.Column(db.DateTime, nullable=False, default=datetime.now)
    napomena = db.Column(db.String(300))
    telefon = db.Column(db.String(30))
    email = db.Column(db.String(100))
    broj_sobe = db.Column(db.String(10), db.ForeignKey("Soba.broj_sobe"), nullable=False)
    sifra_statusa = db.Column(db.Integer, db.ForeignKey("Status.sifra_statusa"), nullable=False,
                              default=NA_CEKANJU)

    soba = db.relationship("Soba", backref="porudzbine")
    status = db.relationship("Status", backref="porudzbine")

    def ukupno(self):
        return sum(red.kolicina * red.cena for red in self.sadrzaj)

    def ocekivano_vreme(self):
        return self.odluka.datum_vreme + timedelta(minutes=self.odluka.vreme_cekanja)


class SadrzajPorudzbine(db.Model):
    __tablename__ = "Sadrzaj_porudzbine"
    __table_args__ = (
        db.CheckConstraint("kolicina BETWEEN 1 AND 20", name="ck_sadrzaj_kolicina"),
        db.CheckConstraint("cena >= 0", name="ck_sadrzaj_cena"),
    )

    sifra_porudzbine = db.Column(db.Integer, db.ForeignKey("Porudzbina.sifra_porudzbine"), primary_key=True)
    sifra_stavke = db.Column(db.Integer, db.ForeignKey("Stavka.sifra_stavke"), primary_key=True)
    kolicina = db.Column(db.Integer, nullable=False)
    # cena u trenutku porudžbine, ne menja se kad se promeni cena stavke
    cena = db.Column(db.Numeric(10, 2), nullable=False)

    porudzbina = db.relationship("Porudzbina", backref="sadrzaj")
    # brisanje poručene stavke odbija baza preko stranog ključa (PR7)
    stavka = db.relationship("Stavka", backref=db.backref("sadrzaj", passive_deletes="all"))


class Odluka(db.Model):
    __tablename__ = "Odluka"
    __table_args__ = (
        db.CheckConstraint("vreme_cekanja IS NULL OR vreme_cekanja BETWEEN 1 AND 180",
                           name="ck_odluka_vreme_cekanja"),
        # PR5: prihvatanje ima vreme čekanja, odbijanje ima razlog
        db.CheckConstraint("(prihvacena = 1 AND vreme_cekanja IS NOT NULL) OR "
                           "(prihvacena = 0 AND razlog_odbijanja IS NOT NULL)",
                           name="ck_odluka_pr5"),
    )

    sifra_odluke = db.Column(db.Integer, primary_key=True)
    datum_vreme = db.Column(db.DateTime, nullable=False, default=datetime.now)
    prihvacena = db.Column(db.Boolean, nullable=False)
    vreme_cekanja = db.Column(db.Integer)
    razlog_odbijanja = db.Column(db.String(200))
    sifra_porudzbine = db.Column(db.Integer, db.ForeignKey("Porudzbina.sifra_porudzbine"),
                                 nullable=False, unique=True)
    sifra_zaposlenog = db.Column(db.Integer, db.ForeignKey("Zaposleni.sifra_zaposlenog"), nullable=False)

    porudzbina = db.relationship("Porudzbina", backref=db.backref("odluka", uselist=False))
    zaposleni = db.relationship("Zaposleni", backref="odluke")


class Isporuka(db.Model):
    __tablename__ = "Isporuka"

    sifra_isporuke = db.Column(db.Integer, primary_key=True)
    datum_vreme = db.Column(db.DateTime, nullable=False, default=datetime.now)
    sifra_porudzbine = db.Column(db.Integer, db.ForeignKey("Porudzbina.sifra_porudzbine"),
                                 nullable=False, unique=True)
    sifra_zaposlenog = db.Column(db.Integer, db.ForeignKey("Zaposleni.sifra_zaposlenog"), nullable=False)

    porudzbina = db.relationship("Porudzbina", backref=db.backref("isporuka", uselist=False))
    zaposleni = db.relationship("Zaposleni", backref="isporuke")
