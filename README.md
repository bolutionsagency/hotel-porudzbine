# Porudžbine gostiju hotela

Veb aplikacija za porudžbine gostiju u hotelu, rađena za predmet Razvoj softvera na Ekonomskom
fakultetu u Beogradu.

Gost skenira QR kod u sobi, pregleda ponudu hotela (hrana, piće, usluge u sobi, prevoz) i šalje
porudžbinu. Recepcija porudžbinu prihvata uz vreme čekanja ili je odbija uz razlog, a zatim potvrđuje
isporuku. Menadžer vodi ponudu, sobe i zaposlene i prati statistiku porudžbina.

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
