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
python app.py
```

Aplikacija se otvara na adresi http://127.0.0.1:5000/. Na Linuxu i macOS-u okruženje se aktivira sa
`source venv/bin/activate`.
