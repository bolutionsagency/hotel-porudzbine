# Model podataka

ER dijagram je u fajlu `dijagrami/er_dijagram.png`, a relacioni model u `dijagrami/relacioni_model.png`.
Oba dijagrama mogu da se otvore i menjaju u draw.io iz fajla `dijagrami/model_podataka.drawio`.

## 1. Entiteti i veze

Entiteti su Kategorija, Stavka, Soba, QR_kod, Porudzbina, Status, Odluka, Isporuka i Zaposleni.
Odluka i Isporuka su događaji iz procesa 2.3, kad recepcija prihvati ili odbije porudžbinu i kad
potvrdi da je porudžbina isporučena. QR_kod je kod koji menadžer izdaje sobi u procesu 1.2. Zaposleni
je recepcioner ili menadžer koji te događaje beleži.

Kategorija sadrži Stavku, veza jedan prema više. Kategorija ima nula ili više stavki, a stavka
pripada tačno jednoj kategoriji.

Porudzbina obuhvata Stavku, veza više prema više. Porudžbina ima bar jednu stavku, a stavka može biti
u više porudžbina. Veza ima atribute kolicina i cena i razrešena je tabelom Sadrzaj_porudzbine.

Soba šalje Porudzbinu, veza jedan prema više. Porudžbina je iz tačno jedne sobe.

Status označava Porudzbinu, veza jedan prema više. Porudžbina ima tačno jedan status.

Soba ima QR_kod, veza jedan prema više. Soba kroz vreme može da dobije više kodova, ali je aktivan samo
jedan. Kad menadžer izda novi kod, stari ostaje zapisan kao neaktivan.

Porudzbina dobija Odluku, veza jedan prema nula ili jedan. Porudžbina koja čeka nema odluku, a
porudžbina ne može da ima dve odluke. Isto važi za Isporuku.

Zaposleni izdaje QR_kod, donosi Odluku i potvrđuje Isporuku. Sve tri veze su jedan prema više.

Gost nije entitet, jer se ne registruje. Sistem ga prepoznaje po tokenu iz linka sobe. Statistika se
ne čuva, nego se računa iz porudžbina.

## 2. Relacioni model

Primarni ključ je podvučen, a strani ključ je označen sa FK.

Kategorija(<u>sifra_kategorije</u>, naziv, ikona)
- sifra_kategorije INT, primarni ključ, automatski broj
- naziv VARCHAR(50), obavezno, ne ponavlja se
- ikona VARCHAR(20), obavezno, jedna od ikona koje aplikacija nudi (hrana, pice, usluge, prevoz, spa, ostalo)

Stavka(<u>sifra_stavke</u>, naziv, opis, cena, slika, aktivna, sifra_kategorije FK)
- sifra_stavke INT, primarni ključ, automatski broj
- naziv VARCHAR(100), obavezno
- opis VARCHAR(300), nije obavezno
- cena DECIMAL(10,2), obavezno, nije manja od 0
- slika VARCHAR(200), ime fajla sa slikom, nije obavezno
- aktivna BOOLEAN, podrazumevano da
- sifra_kategorije INT, obavezno, strani ključ na Kategorija

Soba(<u>broj_sobe</u>, sprat)
- broj_sobe VARCHAR(10), primarni ključ
- sprat INT, obavezno

QR_kod(<u>sifra_qr</u>, token, datum_izdavanja, aktivan, broj_sobe FK, sifra_zaposlenog FK)
- sifra_qr INT, primarni ključ, automatski broj
- token VARCHAR(20), obavezno, ne ponavlja se, poslednji deo linka sobe
- datum_izdavanja DATETIME, obavezno
- aktivan BOOLEAN, obavezno
- broj_sobe VARCHAR(10), obavezno, strani ključ na Soba
- sifra_zaposlenog INT, obavezno, strani ključ na Zaposleni

Status(<u>sifra_statusa</u>, naziv)
- sifra_statusa INT, primarni ključ
- naziv VARCHAR(20), obavezno, ne ponavlja se

Tabela ima pet stalnih redova: 1 Na čekanju, 2 Prihvaćena, 3 Odbijena, 4 Isporučena, 5 Otkazana.

Porudzbina(<u>sifra_porudzbine</u>, datum_vreme, napomena, telefon, email, broj_sobe FK, sifra_statusa FK)
- sifra_porudzbine INT, primarni ključ, automatski broj
- datum_vreme DATETIME, obavezno
- napomena VARCHAR(300), telefon VARCHAR(30), email VARCHAR(100), nisu obavezni
- broj_sobe VARCHAR(10), obavezno, strani ključ na Soba
- sifra_statusa INT, obavezno, strani ključ na Status, nova porudžbina dobija 1 Na čekanju

Sadrzaj_porudzbine(<u>sifra_porudzbine FK, sifra_stavke FK</u>, kolicina, cena)
- sifra_porudzbine INT, deo primarnog ključa, strani ključ na Porudzbina
- sifra_stavke INT, deo primarnog ključa, strani ključ na Stavka
- kolicina INT, obavezno, od 1 do 20
- cena DECIMAL(10,2), obavezno, cena stavke u trenutku porudžbine

Odluka(<u>sifra_odluke</u>, datum_vreme, prihvacena, vreme_cekanja, razlog_odbijanja, sifra_porudzbine FK, sifra_zaposlenog FK)
- sifra_odluke INT, primarni ključ, automatski broj
- datum_vreme DATETIME, obavezno
- prihvacena BOOLEAN, obavezno
- vreme_cekanja INT, u minutima od 1 do 180, obavezno kad je porudžbina prihvaćena
- razlog_odbijanja VARCHAR(200), obavezno kad je porudžbina odbijena
- sifra_porudzbine INT, obavezno, ne ponavlja se, strani ključ na Porudzbina
- sifra_zaposlenog INT, obavezno, strani ključ na Zaposleni

Isporuka(<u>sifra_isporuke</u>, datum_vreme, sifra_porudzbine FK, sifra_zaposlenog FK)
- sifra_isporuke INT, primarni ključ, automatski broj
- datum_vreme DATETIME, obavezno
- sifra_porudzbine INT, obavezno, ne ponavlja se, strani ključ na Porudzbina
- sifra_zaposlenog INT, obavezno, strani ključ na Zaposleni

Zaposleni(<u>sifra_zaposlenog</u>, ime, prezime, korisnicko_ime, lozinka, uloga, aktivan)
- sifra_zaposlenog INT, primarni ključ, automatski broj
- ime VARCHAR(50), prezime VARCHAR(50), obavezno
- korisnicko_ime VARCHAR(30), obavezno, ne ponavlja se
- lozinka VARCHAR(255), obavezno, čuva se heš lozinke
- uloga VARCHAR(20), Menadžer ili Recepcioner
- aktivan BOOLEAN, podrazumevano da

## 3. Ograničenja i poslovna pravila

Strani ključ mora da pokazuje na postojeći zapis. Zato ne mogu da se obrišu kategorija koja ima
stavke, stavka koja je bila poručena, soba koja ima porudžbine i zaposleni koji je nešto zabeležio.

Poslovna pravila iz opisa problema:

- PR1 Aplikacija može da se koristi samo preko važećeg linka sobe iz QR koda. Ako link nije važeći, gost
  dobija poruku i ne može da koristi aplikaciju.
- PR2 Gost vidi i može da poruči samo stavke koje su trenutno u ponudi.
- PR3 Porudžbina mora da ima bar jednu stavku.
- PR4 Nova porudžbina je na čekanju dok je recepcija ne prihvati ili odbije.
- PR5 Kad prihvati porudžbinu, recepcija upiše koliko će gost čekati. Kad je odbije, upiše razlog.
- PR6 Kao isporučena može da se označi samo prihvaćena porudžbina.
- PR7 Stavka koja je već poručivana ne briše se, nego se isključi iz ponude.
- PR8 Ponudu, sobe i statistiku vodi menadžer, a recepcija obrađuje porudžbine.
- PR9 Ako se QR kod zloupotrebi, menadžer sobi da novi link, a stari prestaje da važi.

Uz ovaj model dodato je još pet:

- PR10 Uz odluku i isporuku pamti se koji zaposleni ih je zabeležio i kada.
- PR11 Soba u svakom trenutku ima tačno jedan aktivan QR kod.
- PR12 Zaposleni koji je nešto zabeležio ne briše se, nego se deaktivira i više ne može da se prijavi.
- PR13 Gost može da otkaže porudžbinu samo dok je na čekanju. Otkazana porudžbina ostaje u istoriji i ne
  ulazi u prihod.
- PR14 Spisak porudžbina koji vidi gost kreće iznova svakog dana u 15 časova, kad se prijavljuju novi gosti.
  Ostaju samo porudžbine koje su prihvaćene a nisu isporučene i one poslate u poslednjih sat vremena.
  Recepcija i dalje vidi sve porudžbine.

Da se odluka donosi samo za porudžbinu na čekanju, a isporuka beleži samo za prihvaćenu porudžbinu,
proverava aplikacija pre upisa u bazu.

## 4. Normalizacija

Sve vrednosti su atomske, a stavke porudžbine su u posebnoj tabeli, pa je model u prvoj normalnoj
formi. Jedini složeni ključ je u tabeli Sadrzaj_porudzbine, a kolicina i cena zavise od celog ključa,
pa je model i u drugoj normalnoj formi. Nazivi kategorija i statusa, tokeni i podaci o zaposlenima
čuvaju se samo u svojim tabelama, pa nema zavisnosti između kolona koje nisu ključ.

Cena u tabeli Sadrzaj_porudzbine je cena u trenutku porudžbine. Kad hotel promeni cenu, stare
porudžbine i statistika ostaju tačni.

Status se delom vidi i iz tabela Odluka i Isporuka, ali ga čuvamo u porudžbini jer recepcija po njemu
filtrira spisak, a otkazivanje nema svoju tabelu. Status se menja zajedno sa upisom odluke ili isporuke.

## 5. Veza sa procesima

Proces 1.1 radi sa tabelama Kategorija i Stavka, a proces 1.2 sa tabelama Soba i QR_kod. Proces 2.1
traži aktivan QR kod po tokenu i čita ponudu. Proces 2.2 upisuje Porudzbinu i Sadrzaj_porudzbine.
Proces 2.3 upisuje Odluku i Isporuku i menja status porudžbine. Proces 3 čita porudžbine, njihov
sadržaj i stavke.

## 6. Razlika u odnosu na prvu verziju

Prva verzija imala je samo tabele koje odgovaraju skladištima podataka. Odluka i isporuka bile su
kolone u porudžbini, pa se nije videlo ko je i kada odlučio, a token je bio kolona u sobi. Sada su
Odluka, Isporuka, QR_kod i Zaposleni posebni entiteti. Recepcija više nema jedan zajednički nalog,
nego svaki zaposleni ima svoj.
