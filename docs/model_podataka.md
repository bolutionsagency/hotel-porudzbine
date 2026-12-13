# Model podataka

Model je izveden iz dijagrama tokova podataka u folderu `dijagrami/`. Entiteti su stvari i događaji
koji nastaju u procesima: ponuda koju vodi menadžer, sobe i njihovi QR kodovi, porudžbina gosta,
odluka recepcije o porudžbini i isporuka porudžbine. Uz njih je i zaposleni koji te događaje beleži.

## 1. Entiteti

| Entitet | Značenje | Nastaje u procesu |
|---|---|---|
| Kategorija | Grupa stavki ponude, na primer Hrana, Piće, Usluge u sobi, Prevoz | 1.1 Unos i izmena ponude |
| Stavka | Ono što gost može da poruči, sa cenom i oznakom da li je trenutno u ponudi | 1.1 Unos i izmena ponude |
| Soba | Soba hotela iz koje gost poručuje | 1.2 Unos i izmena soba |
| QR_kod | Token koji je izdat sobi i nalazi se na kraju linka u QR kodu. Soba kroz vreme može imati više kodova, ali važi samo jedan | 1.2 Unos i izmena soba |
| Porudzbina | Zahtev gosta poslat iz sobe | 2.2 Upis porudžbine |
| Status | Trenutno stanje porudžbine: Na čekanju, Prihvaćena, Odbijena, Isporučena | stalne vrednosti |
| Odluka | Odluka recepcije da prihvati porudžbinu uz vreme čekanja ili da je odbije uz razlog | 2.3 Obrada porudžbine na recepciji |
| Isporuka | Potvrda da je prihvaćena porudžbina predata gostu | 2.3 Obrada porudžbine na recepciji |
| Zaposleni | Menadžer ili recepcioner koji radi u sistemu i beleži odluke, isporuke i izdate QR kodove | spoljašnji objekti Recepcija i Menadžer |

Gost nije entitet, jer se ne registruje. Sistem ga prepoznaje po tokenu iz linka sobe, a porudžbina
pamti sobu i telefon i email ako ih gost upiše. Statistika nije entitet, jer se računa iz porudžbina.

## 2. Veze i kardinalnosti

| Veza | Kardinalnost | Značenje |
|---|---|---|
| Kategorija sadrži Stavka | 1 : 0..N | Kategorija ima nula ili više stavki, stavka pripada tačno jednoj kategoriji |
| Porudzbina obuhvata Stavka | 0..N : 1..N | Porudžbina ima bar jednu stavku, stavka može biti u više porudžbina. Veza ima atribute kolicina i cena |
| Soba šalje Porudzbina | 1 : 0..N | Iz sobe stiže nula ili više porudžbina, porudžbina je iz tačno jedne sobe |
| Status označava Porudzbina | 1 : 0..N | Porudžbina ima tačno jedan status |
| Soba ima QR_kod | 1 : 1..N | Soba ima bar jedan QR kod, a kod pripada tačno jednoj sobi |
| Zaposleni izdaje QR_kod | 1 : 0..N | Svaki QR kod je izdao tačno jedan zaposleni |
| Porudzbina dobija Odluka | 1 : 0..1 | Porudžbina dobija najviše jednu odluku, odluka se odnosi na tačno jednu porudžbinu |
| Zaposleni donosi Odluka | 1 : 0..N | Odluku donosi tačno jedan zaposleni |
| Porudzbina ima Isporuka | 1 : 0..1 | Porudžbina se isporučuje najviše jednom |
| Zaposleni potvrđuje Isporuka | 1 : 0..N | Isporuku potvrđuje tačno jedan zaposleni |

![ER dijagram](dijagrami/er_dijagram.png)

## 3. Relacioni model

Veza više prema više između porudžbine i stavke razrešena je tabelom Sadrzaj_porudzbine. Veze jedan
prema više i jedan prema nula ili jedan predstavljene su stranim ključem na strani "više", odnosno na
strani odluke i isporuke. Strelica na dijagramu ide od tabele sa stranim ključem ka tabeli na koju
ključ pokazuje.

![Relacioni model](dijagrami/relacioni_model.png)

**Kategorija**(<u>sifra_kategorije</u>, naziv)

| Kolona | Tip | Ograničenje |
|---|---|---|
| sifra_kategorije | INT | primarni ključ, automatski broj |
| naziv | VARCHAR(50) | obavezno, ne ponavlja se |

**Stavka**(<u>sifra_stavke</u>, naziv, opis, cena, slika, aktivna, sifra_kategorije FK)

| Kolona | Tip | Ograničenje |
|---|---|---|
| sifra_stavke | INT | primarni ključ, automatski broj |
| naziv | VARCHAR(100) | obavezno |
| opis | VARCHAR(300) | nije obavezno |
| cena | DECIMAL(10,2) | obavezno, nije manja od 0 |
| slika | VARCHAR(200) | ime fajla sa slikom, nije obavezno |
| aktivna | BOOLEAN | obavezno, podrazumevano da |
| sifra_kategorije | INT | obavezno, strani ključ na Kategorija |

**Soba**(<u>broj_sobe</u>, sprat)

| Kolona | Tip | Ograničenje |
|---|---|---|
| broj_sobe | VARCHAR(10) | primarni ključ |
| sprat | INT | obavezno |

**QR_kod**(<u>sifra_qr</u>, token, datum_izdavanja, aktivan, broj_sobe FK, sifra_zaposlenog FK)

| Kolona | Tip | Ograničenje |
|---|---|---|
| sifra_qr | INT | primarni ključ, automatski broj |
| token | VARCHAR(20) | obavezno, ne ponavlja se, poslednji deo linka sobe |
| datum_izdavanja | DATETIME | obavezno |
| aktivan | BOOLEAN | obavezno; po sobi je aktivan tačno jedan kod |
| broj_sobe | VARCHAR(10) | obavezno, strani ključ na Soba |
| sifra_zaposlenog | INT | obavezno, strani ključ na Zaposleni |

**Status**(<u>sifra_statusa</u>, naziv)

| Kolona | Tip | Ograničenje |
|---|---|---|
| sifra_statusa | INT | primarni ključ |
| naziv | VARCHAR(20) | obavezno, ne ponavlja se |

Tabela ima četiri stalna reda: 1 Na čekanju, 2 Prihvaćena, 3 Odbijena, 4 Isporučena.

**Porudzbina**(<u>sifra_porudzbine</u>, datum_vreme, napomena, telefon, email, broj_sobe FK, sifra_statusa FK)

| Kolona | Tip | Ograničenje |
|---|---|---|
| sifra_porudzbine | INT | primarni ključ, automatski broj |
| datum_vreme | DATETIME | obavezno |
| napomena | VARCHAR(300) | nije obavezno |
| telefon | VARCHAR(30) | nije obavezno |
| email | VARCHAR(100) | nije obavezno |
| broj_sobe | VARCHAR(10) | obavezno, strani ključ na Soba |
| sifra_statusa | INT | obavezno, strani ključ na Status; nova porudžbina dobija 1 Na čekanju |

**Sadrzaj_porudzbine**(<u>sifra_porudzbine FK, sifra_stavke FK</u>, kolicina, cena)

| Kolona | Tip | Ograničenje |
|---|---|---|
| sifra_porudzbine | INT | deo primarnog ključa, strani ključ na Porudzbina |
| sifra_stavke | INT | deo primarnog ključa, strani ključ na Stavka |
| kolicina | INT | obavezno, od 1 do 20 |
| cena | DECIMAL(10,2) | obavezno, cena stavke u trenutku porudžbine |

**Odluka**(<u>sifra_odluke</u>, datum_vreme, prihvacena, vreme_cekanja, razlog_odbijanja, sifra_porudzbine FK, sifra_zaposlenog FK)

| Kolona | Tip | Ograničenje |
|---|---|---|
| sifra_odluke | INT | primarni ključ, automatski broj |
| datum_vreme | DATETIME | obavezno |
| prihvacena | BOOLEAN | obavezno |
| vreme_cekanja | INT | u minutima, od 1 do 180, obavezno kad je porudžbina prihvaćena |
| razlog_odbijanja | VARCHAR(200) | obavezno kad je porudžbina odbijena |
| sifra_porudzbine | INT | obavezno, ne ponavlja se, strani ključ na Porudzbina |
| sifra_zaposlenog | INT | obavezno, strani ključ na Zaposleni |

**Isporuka**(<u>sifra_isporuke</u>, datum_vreme, sifra_porudzbine FK, sifra_zaposlenog FK)

| Kolona | Tip | Ograničenje |
|---|---|---|
| sifra_isporuke | INT | primarni ključ, automatski broj |
| datum_vreme | DATETIME | obavezno |
| sifra_porudzbine | INT | obavezno, ne ponavlja se, strani ključ na Porudzbina |
| sifra_zaposlenog | INT | obavezno, strani ključ na Zaposleni |

**Zaposleni**(<u>sifra_zaposlenog</u>, ime, prezime, korisnicko_ime, lozinka, uloga, aktivan)

| Kolona | Tip | Ograničenje |
|---|---|---|
| sifra_zaposlenog | INT | primarni ključ, automatski broj |
| ime | VARCHAR(50) | obavezno |
| prezime | VARCHAR(50) | obavezno |
| korisnicko_ime | VARCHAR(30) | obavezno, ne ponavlja se |
| lozinka | VARCHAR(255) | obavezno, čuva se heš lozinke |
| uloga | VARCHAR(20) | obavezno, Menadžer ili Recepcioner |
| aktivan | BOOLEAN | obavezno, podrazumevano da |

## 4. Ograničenja integriteta

Strani ključ mora da pokazuje na postojeći zapis. Zato ne mogu da se obrišu kategorija koja ima
stavke, stavka koja je u nekoj porudžbini, soba koja ima porudžbine i zaposleni koji je izdao QR kod,
doneo odluku ili potvrdio isporuku.

Jedinstvene vrednosti su naziv kategorije, token, naziv statusa, korisničko ime i sifra_porudzbine u
tabelama Odluka i Isporuka. Poslednje znači da jedna porudžbina ima najviše jednu odluku i najviše
jednu isporuku.

Provere vrednosti: cena nije manja od 0, količina je od 1 do 20, vreme čekanja je od 1 do 180 minuta,
uloga je Menadžer ili Recepcioner.

Pravila koja zavise od stanja porudžbine proverava aplikacija pre upisa u bazu: odluka se donosi samo
za porudžbinu Na čekanju, a isporuka se beleži samo za prihvaćenu porudžbinu.

## 5. Poslovna pravila

PR1 do PR9 su iz opisa problema. PR10 do PR12 su dodata uz ovu verziju modela.

- PR1 Aplikacija može da se koristi samo preko važećeg linka sobe iz QR koda. Ako link nije važeći, gost dobija poruku i ne može da poruči.
- PR2 Gost vidi i može da poruči samo stavke koje su trenutno u ponudi.
- PR3 Porudžbina mora da ima bar jednu stavku.
- PR4 Nova porudžbina je na čekanju dok je recepcija ne prihvati ili odbije.
- PR5 Kad prihvati porudžbinu, recepcija upiše koliko će gost čekati. Kad je odbije, upiše razlog.
- PR6 Kao isporučena može da se označi samo prihvaćena porudžbina.
- PR7 Stavka koja je već poručivana ne briše se, nego se isključi iz ponude.
- PR8 Ponudu, sobe, zaposlene i statistiku vodi menadžer, a recepcija obrađuje porudžbine.
- PR9 Ako se QR kod zloupotrebi, menadžer sobi izda novi kod, a stari prestaje da važi.
- PR10 Uz odluku i isporuku pamti se koji zaposleni ih je zabeležio i kada.
- PR11 Soba u svakom trenutku ima tačno jedan aktivan QR kod.
- PR12 Zaposleni koji je izdao QR kod, doneo odluku ili potvrdio isporuku ne briše se, nego se deaktivira i više ne može da se prijavi.

## 6. Normalizacija

Prva normalna forma: sve vrednosti su atomske. Porudžbina nema listu stavki u jednoj koloni, nego
svaka stavka porudžbine ima svoj red u tabeli Sadrzaj_porudzbine.

Druga normalna forma: jedina tabela sa složenim ključem je Sadrzaj_porudzbine. Kolone kolicina i cena
zavise od cele porudžbine i cele stavke zajedno.

Treća normalna forma: nema kolona koje zavise od drugih kolona koje nisu ključ. Naziv kategorije se
čuva samo u tabeli Kategorija, naziv statusa samo u tabeli Status, token samo u tabeli QR_kod, a ime
zaposlenog samo u tabeli Zaposleni.

Cena u tabeli Sadrzaj_porudzbine nije ponavljanje cene iz tabele Stavka. To je cena u trenutku
porudžbine, pa stare porudžbine i statistika ostaju tačni kad hotel promeni cenu.

Status porudžbine može da se izvede iz tabela Odluka i Isporuka, ali se čuva u porudžbini jer po njemu
recepcija filtrira i sortira spisak. Aplikacija menja status u istoj transakciji u kojoj upisuje odluku
ili isporuku, pa status i ti zapisi ne mogu da se razlikuju.

## 7. Usklađenost sa procesima

| Proces | Čita | Upisuje |
|---|---|---|
| 1.1 Unos i izmena ponude | Kategorija, Stavka | Kategorija, Stavka |
| 1.2 Unos i izmena soba | Soba, QR_kod | Soba, QR_kod |
| 2.1 Provera linka i prikaz ponude | QR_kod, Soba, Kategorija, Stavka | |
| 2.2 Upis porudžbine | Stavka | Porudzbina, Sadrzaj_porudzbine |
| 2.3 Obrada porudžbine na recepciji | Porudzbina, Sadrzaj_porudzbine, Status | Odluka, Isporuka, Porudzbina (status) |
| 3 Statistika porudžbina | Porudzbina, Sadrzaj_porudzbine, Stavka, Odluka | |

Skladište Stavke ponude čine tabele Kategorija i Stavka, skladište Sobe tabele Soba i QR_kod, a
skladište Porudžbine tabele Porudzbina, Sadrzaj_porudzbine, Status, Odluka i Isporuka.

## 8. Izmene u odnosu na prvu verziju modela

Prva verzija modela imala je šest tabela koje su odgovarale skladištima podataka. Odluka recepcije i
isporuka bile su samo kolone i status u tabeli Porudzbina, pa se nije videlo ko je i kada odlučio ili
potvrdio isporuku. U ovoj verziji:

- Odluka i Isporuka su posebni entiteti, jer su to događaji u procesu 2.3 i na dijagramu tokova
  podataka imaju svoje tokove, Odluka o porudžbini i Potvrda isporuke. Kolone vreme_cekanja i
  razlog_odbijanja prešle su iz tabele Porudzbina u tabelu Odluka.
- Zaposleni je entitet, jer recepcija i menadžer pokreću procese i odgovorni su za odluke i isporuke.
  Recepcija više ne koristi jedan zajednički nalog, nego svaki zaposleni ima svoj.
- QR_kod je odvojen od sobe. Promena tokena iz PR9 je događaj u procesu 1.2, pa se svaki izdati kod
  čuva sa datumom i zaposlenim koji ga je izdao, a stari kod ostaje zabeležen kao neaktivan.
- Soba je dobila atribut sprat, koji osoblju treba pri isporuci.
