# Porudžbine gostiju hotela

Veb aplikacija za porudžbine gostiju u hotelu, rađena za predmet Razvoj softvera na Ekonomskom
fakultetu u Beogradu.

Autor: Andrija Aleksić, 926/21

Gost skenira QR kod u sobi, pregleda ponudu hotela (hrana, piće, usluge u sobi, prevoz) i šalje
porudžbinu. Recepcija porudžbinu prihvata uz vreme čekanja ili je odbija uz razlog, a zatim potvrđuje
isporuku. Menadžer vodi ponudu, sobe i zaposlene i prati statistiku porudžbina.

## Funkcionalnosti

- **Gost** (bez prijave, preko QR koda sobe): ponuda po kategorijama, korpa, slanje porudžbine, praćenje
  statusa, otkazivanje dok je porudžbina na čekanju, ponovno poručivanje i podaci o hotelu.
- **Recepcija**: nove i prihvaćene porudžbine, prihvatanje uz vreme čekanja, odbijanje uz razlog, potvrda
  isporuke, vraćanje porudžbine korak nazad, istorija sa filterom i zvučno obaveštenje o novoj porudžbini.
- **Menadžer**: kategorije i stavke ponude sa slikama, sobe i QR kodovi, zaposleni i statistika za izabrani
  period. Menadžer može da obrađuje i porudžbine.

## Obim

Realizovani su svi procesi sa dijagrama tokova podataka:

| Proces | Ekran | Tabele |
|---|---|---|
| 1.1 Unos i izmena ponude | Ponuda | Kategorija, Stavka |
| 1.2 Unos i izmena soba | Sobe | Soba, QR_kod |
| 2.1 Provera linka i prikaz ponude | Ponuda gosta, `/soba/<token>` | QR_kod, Soba, Kategorija, Stavka |
| 2.2 Upis porudžbine | Korpa gosta | Porudzbina, Sadrzaj_porudzbine |
| 2.3 Obrada porudžbine na recepciji | Porudžbine | Porudzbina, Status, Odluka, Isporuka |
| 3 Statistika porudžbina | Statistika | Porudzbina, Sadrzaj_porudzbine, Odluka, Stavka |

Rezervacija smeštaja, prijava i odjava gosta, naplata i priprema u kuhinji su van granica sistema. Hotel za
to već koristi drugi program, u kome se iznos porudžbine dodaje na račun sobe.

U odnosu na prvi model podataka dodate su tabele Zaposleni, Odluka, Isporuka i QR_kod. Svaki zaposleni ima
svoj nalog, pa se zna ko je prihvatio, odbio ili isporučio porudžbinu.

## Tehnologije

| Tehnologija | Uloga |
|---|---|
| Python i Flask | rute, provera unosa i poslovna pravila |
| SQLite i Flask-SQLAlchemy | baza podataka i modeli |
| Jinja2, HTML, CSS | stranice i forme |
| JavaScript | korpa, prozori i osvežavanje porudžbina bez ponovnog učitavanja strane |
| qrcode | izrada QR kodova soba |
| pytest | automatski testovi |

## Modeli

Dijagrami tokova podataka, ER dijagram i relacioni model nalaze se u folderu `docs/`. Opis modela
podataka je u [docs/model_podataka.md](docs/model_podataka.md).

## Pokretanje

Potreban je Python 3.12. U folderu projekta:

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python pocetni_podaci.py
python app.py
```

Aplikacija se otvara na adresi http://127.0.0.1:5000/. Na Linuxu i macOS-u okruženje se aktivira sa
`source venv/bin/activate`.

Link za gosta se dobija na strani Sobe, u prozoru sobe. Za probu sa telefona aplikacija se pokreće ovako:

```
flask --app app run --host=0.0.0.0
```

Računar i telefon treba da budu na istoj mreži. Strana Sobe se tada otvara preko IP adrese računara, na primer
`http://192.168.1.90:5000/sobe`, jer QR kod sadrži adresu sa koje je strana otvorena.

## Testovi

Testovi se pokreću iz foldera projekta, u aktiviranom okruženju, komandom `pytest`. Rade nad privremenom
bazom. Evidencija provera je u [docs/provere.md](docs/provere.md).

## Baza podataka

Koristi se SQLite baza `instance/hotel.db`. Tabele su opisane u `models.py` i odgovaraju relacionom
modelu iz `docs/`. Skripta `pocetni_podaci.py` briše postojeće tabele, pravi ih ponovo i upisuje
probne podatke: četiri statusa, tri zaposlena, četiri kategorije sa 15 stavki, šest soba sa QR kodovima
i devet porudžbina u različitim statusima. Skripta može da se pokrene ponovo kad god bazu treba vratiti
na početno stanje.

Probne fotografije stavki i naslovne strane nalaze se u `static/pocetne_slike/`. Preuzete su sa
Unsplash-a i koriste se po besplatnoj Unsplash licenci. Skripta ih kopira u `static/slike/`, gde aplikacija
čuva i slike koje menadžer postavi.

## Probni nalozi

| Korisničko ime | Lozinka | Uloga |
|---|---|---|
| menadzer | menadzer123 | Menadžer |
| recepcija1 | recepcija123 | Recepcioner |
| recepcija2 | recepcija123 | Recepcioner |

Ključ za sesiju se čita iz promenljive okruženja `SECRET_KEY`. Ako ona nije zadata, koristi se lokalni
ključ iz `app.py`.

## Poznata ograničenja

- Gost vidi sve porudžbine iz svoje sobe od tog dana. Kad se gost promeni, menadžer izdaje sobi novi QR kod
  da stari link prestane da važi.
- Otkazana porudžbina se briše i ne ulazi u istoriju.
- Kad se odluka vrati na čekanje, prethodna odluka se ne čuva.
- Zvučno obaveštenje pregledač može da blokira dok se na strani ne klikne bar jednom.
