# Evidencija provera

Provere su rađene nad probnim podacima iz `pocetni_podaci.py` (sobe 101 do 203, 15 stavki od kojih je
bicikl isključen, tri zaposlena, devet porudžbina). Svaka provera polazi od tog početnog stanja.
Većina provera postoji i kao automatski test u folderu `tests/`; kolona Test navodi koji. Provere sa
oznakom "ručno" rađene su u aplikaciji na http://localhost:5000.

Testovi se pokreću iz foldera projekta komandom `pytest`. Rade nad privremenom bazom, pa ne menjaju
`instance/hotel.db`. Poslednje pokretanje 23.12.2026: 43 testa, svi prolaze.

## Gost i porudžbina (procesi 2.1 i 2.2)

| Oznaka | Provera | Ulaz i koraci | Očekivani rezultat | Stvarni rezultat | Status | Test |
|---|---|---|---|---|---|---|
| G1 | Nevažeći link (PR1) | Otvoriti `/soba/NEPOSTOJI` | Nema ponude, poruka o nevažećem linku | Strana "Link nije važeći", kod 404 | prolazi | `test_nepostojeci_link_ne_otvara_ponudu` |
| G2 | Stari QR kod (PR9) | Otvoriti link sa neaktivnim kodom sobe 201 | Link ne važi | Strana "Link nije važeći", kod 404 | prolazi | `test_stari_qr_kod_vise_ne_vazi` |
| G3 | Isključena stavka (PR2) | Otvoriti ponudu sobe 101 | Bicikl se ne vidi, Espreso se vidi | Bicikl nije na strani | prolazi | `test_gost_ne_vidi_iskljucenu_stavku` |
| G4 | Prazna porudžbina (PR3) | Poslati porudžbinu bez ijedne stavke | Porudžbina se ne upisuje | "Izaberite bar jednu stavku.", broj porudžbina isti | prolazi | `test_porudzbina_mora_imati_stavku` |
| G5 | Granice količine | Espreso sa količinom 1, 20, 21, -1, "dva" | 1 i 20 prolaze, ostalo se odbija | 1 i 20 upisani; 21 i -1: "Količina ... mora biti od 1 do 20."; "dva": "Količina mora biti ceo broj." | prolazi | `test_granice_kolicine` |
| G6 | Stavka isključena posle otvaranja ponude | Poslati porudžbinu za bicikl | Odbija se | "Jedna od izabranih stavki više nije u ponudi." | prolazi | `test_iskljucena_stavka_ne_moze_da_se_poruci` |
| G7 | Status i cena nove porudžbine (PR4) | Poručiti 2 espresa, pa promeniti cenu espresa na 300 | Status Na čekanju, ukupno ostaje 440 din | Na čekanju, 440 din i posle promene cene | prolazi | `test_nova_porudzbina_je_na_cekanju_i_pamti_cenu` |
| G8 | Neispravan email | Porudžbina sa emailom "nije-email" | Odbija se, upisano ostaje u prozoru | "Email adresa nije ispravna.", prozor ostaje otvoren | prolazi | ručno |
| G9 | Gost vidi odluku | Recepcija odbije porudžbinu sobe 102 uz razlog | Gost u Moje porudžbine vidi razlog | Razlog se vidi uz status Odbijena | prolazi | ručno |
| G10 | Otkazivanje (PR13) | Gost iz sobe 101 poruči espreso pa ga otkaže; zatim pokuša da otkaže prihvaćenu porudžbinu | Porudžbina na čekanju postaje Otkazana i ostaje u istoriji, prihvaćena se ne menja | Prva je Otkazana i nema odluku; druga je i dalje Prihvaćena | prolazi | `test_gost_otkazuje_samo_porudzbinu_na_cekanju` |
| G11 | Otkazivanje tuđe porudžbine | Linkom druge sobe otkazati porudžbinu na čekanju | Odbija se | Kod 404, porudžbina ostaje | prolazi | `test_gost_ne_otkazuje_porudzbinu_druge_sobe` |
| G12 | Spisak gosta u 15 časova (PR14) | Porudžbina od 13:00, isporučena, na čekanju ili odbijena; spisak u 14:59, pa u 15:00 | U 14:59 se vidi, u 15:00 se ne vidi | U 14:59 je na spisku, u 15:00 nije | prolazi | `test_spisak_gosta_krece_iznova_u_15` |
| G13 | Izuzeci u 15 časova (PR14) | Prihvaćena porudžbina od 13:00; porudžbina na čekanju od 14:30 u 15:00, 15:30 i 15:31 | Prihvaćena ostaje; druga ostaje sat vremena od slanja | Prihvaćena je na spisku; druga je na spisku u 15:00 i 15:30, u 15:31 nije | prolazi | `test_posle_15_ostaju_prihvacena_i_skoro_poslata` |

## Recepcija (proces 2.3)

| Oznaka | Provera | Ulaz i koraci | Očekivani rezultat | Stvarni rezultat | Status | Test |
|---|---|---|---|---|---|---|
| R1 | Pristup bez prijave | Otvoriti `/porudzbine` bez prijave | Preusmerenje na prijavu | Preusmerenje na `/prijava` | prolazi | `test_bez_prijave_nema_recepcije` |
| R2 | Granice vremena čekanja (PR5) | Prihvatiti uz 0, 1, 180, 181 i prazno | 1 i 180 prolaze, ostalo se odbija | "Vreme čekanja mora biti od 1 do 180 minuta." za 0, 181 i prazno | prolazi | `test_granice_vremena_cekanja` |
| R3 | Ko je doneo odluku (PR10) | recepcija1 prihvati porudžbinu uz 15 min | Odluka pamti 15 min i zaposlenog | 15 min, recepcija1 | prolazi | `test_prihvatanje_pamti_ko_je_odlucio` |
| R4 | Ponovljeno prihvatanje (PR4) | Dva puta prihvatiti istu porudžbinu | Druga odluka se odbija | "Porudžbina iz sobe ... je već obrađena.", ostaje 15 min | prolazi | `test_ista_porudzbina_ne_moze_dva_puta_da_se_prihvati` |
| R5 | Odbijanje bez razloga (PR5) | Odbiti uz razlog od samih razmaka, pa uz pravi razlog | Prvo se odbija, drugo prolazi | Ostaje Na čekanju, pa Odbijena sa razlogom | prolazi | `test_odbijanje_trazi_razlog` |
| R6 | Isporuka neprihvaćene i ponovljena isporuka (PR6) | Isporučiti porudžbinu na čekanju, pa prihvaćenu, pa ponovo | Samo prihvaćena se isporučuje, jednom | Na čekanju ostaje; prihvaćena postaje Isporučena; treći put "nije prihvaćena ili je već isporučena" | prolazi | `test_isporucuje_se_samo_prihvacena` |
| R7 | Ispravka greške vraćanjem korak nazad | Odbiti porudžbinu pa je vratiti; prihvatiti, isporučiti pa vratiti; vratiti još dva puta | Odbijena se vraća na čekanje bez odluke, isporučena među prihvaćene bez isporuke, porudžbina na čekanju se ne vraća dalje | Na čekanju bez odluke; Prihvaćena bez isporuke; poslednji put "je već na čekanju." | prolazi | `test_greska_se_ispravlja_vracanjem_korak_nazad` |
| R8 | Promena vremena čekanja (PR5) | Promeniti vreme porudžbini na čekanju, pa prihvaćenoj uz 181 i 45 min | Menja se samo vreme prihvaćene, u granicama 1 do 180 | Na čekanju bez odluke; 181 odbijeno, ostaje 15; zatim 45 | prolazi | `test_promena_vremena_samo_za_prihvacenu` |
| R9 | Obaveštenje o novoj porudžbini | Recepcija pročita broj novih, gost poruči espreso iz sobe 101 | Broj novih poraste za jedan | Broj porastao za jedan | prolazi | `test_broj_novih_raste_kad_gost_poruci` |
| R10 | Otkazana porudžbina na recepciji (PR13) | Gost otkaže porudžbinu; recepcija je prihvati, odbije, isporuči i vrati; otvori istoriju | Nijedna radnja ne prolazi, porudžbina se vidi u istoriji | Sve četiri radnje odbijene, status ostaje Otkazana i vidi se u istoriji | prolazi | `test_otkazana_porudzbina_ostaje_u_istoriji_i_ne_menja_se` |

## Ponuda, sobe i zaposleni (procesi 1.1 i 1.2)

| Oznaka | Provera | Ulaz i koraci | Očekivani rezultat | Stvarni rezultat | Status | Test |
|---|---|---|---|---|---|---|
| M1 | Pogrešna lozinka | Prijava menadzer / pogresna | Prijava se odbija | "Korisničko ime ili lozinka nisu tačni." | prolazi | `test_pogresna_lozinka` |
| M2 | Uloge (PR8) | recepcija1 otvori `/ponuda` | Pristup se odbija | "Ovu stranicu može da otvori samo menadžer." | prolazi | `test_recepcioner_ne_vodi_ponudu` |
| M3 | Brisanje poručene stavke (PR7) | Obrisati Espreso | Ne briše se, nudi se isključivanje | "Stavka „Espreso“ je već poručivana i ne može da se obriše. Možete da je isključite iz ponude." | prolazi | `test_porucena_stavka_se_ne_brise` |
| M4 | Brisanje neporučene stavke | Obrisati Transfer do autobuske stanice | Briše se | Obrisana | prolazi | `test_neporucena_stavka_se_brise` |
| M5 | Kategorija sa stavkama | Obrisati kategoriju Hrana | Ne briše se | "Kategorija „Hrana“ ima stavke i ne može da se obriše." | prolazi | `test_kategorija_sa_stavkama_se_ne_brise` |
| M6 | Neispravna cena | Nova stavka sa cenom "abc", "-5" i praznom | Ništa se ne upisuje | Greške u prozoru, broj stavki isti | prolazi | `test_cena_mora_biti_broj_i_ne_negativna` |
| M7 | Slika stavke | Fajl teksta preimenovan u .png; slika od 4 MB | Oba se odbijaju | "Slika mora biti u formatu JPG, PNG ili WEBP."; "Slika je prevelika. Najveća dozvoljena veličina je 3 MB." | prolazi | ručno |
| M8 | Soba sa porudžbinama | Obrisati sobu 101 | Ne briše se | "Iz sobe 101 je već poručivano i ne može da se obriše." | prolazi | `test_soba_sa_porudzbinama_se_ne_brise` |
| M9 | Duplikat sobe | Nova soba 101 | Odbija se | "Soba 101 već postoji." | prolazi | ručno |
| M10 | Novi QR kod (PR9, PR11) | Izdati novi kod sobi 102 | Tačno jedan aktivan kod, stari link ne radi | Jedan aktivan, stari link vraća 404 | prolazi | `test_novi_qr_kod_ostavlja_tacno_jedan_aktivan` |
| M11 | Zauzeto korisničko ime | Novi zaposleni sa korisničkim imenom recepcija1 | Odbija se | "Korisničko ime „recepcija1“ je zauzeto." | prolazi | `test_zauzeto_korisnicko_ime` |
| M12 | Zaposleni sa odlukama (PR12) | Obrisati recepcija1, pa ga deaktivirati i prijaviti se kao on | Ne briše se; deaktiviran ne može da se prijavi | Ostaje u bazi; "Ovaj nalog je deaktiviran. Obratite se menadžeru." | prolazi | `test_zaposleni_sa_odlukama_se_ne_brise_a_deaktiviran_ne_moze_da_se_prijavi` |
| M13 | Pretraga sa kvačicama | Pretraga "čaša", "ČAŠA", "palačinke" | Pronalazi Čaša crnog vina i Palačinke | Pronalazi (posle ispravke, vidi ispod) | prolazi | `test_pretraga_ne_razlikuje_velika_i_mala_slova_sa_kvacicama` |

## Statistika (proces 3)

| Oznaka | Provera | Ulaz i koraci | Očekivani rezultat | Stvarni rezultat | Status | Test |
|---|---|---|---|---|---|---|
| S1 | Šta se računa | Statistika za poslednjih 30 dana | Samo prihvaćene i isporučene: 5 porudžbina | 5 porudžbina, 8.470 din | prolazi | `test_statistika_racuna_samo_prihvacene_i_isporucene` |
| S2 | Neispravan period | Od 20.12.2026. do 01.12.2026. | Poruka, prikazuje se poslednjih 30 dana | "Izaberite ispravan period: datum od ne sme biti posle datuma do." | prolazi | `test_statistika_racuna_samo_prihvacene_i_isporucene` |
| S3 | Prazan period | Januar 2020. | Poruka da nema porudžbina | "U izabranom periodu nema porudžbina." | prolazi | ručno |

## Greške pronađene proverama

| Oznaka | Šta je pronađeno | Ispravka |
|---|---|---|
| I1 | Kad se aplikacija pokrene iz drugog foldera, pravila je novu, praznu bazu u tom folderu i prijava je javljala grešku "no such table". | `instance_path` je vezan za folder u kome je `app.py` (commit "Ispravlja putanju do baze kad se aplikacija pokreće iz drugog foldera"). |
| I2 | Pretraga "čaša" nije nalazila "Čaša crnog vina", jer SQLite ne razlikuje velika i mala slova samo za slova bez kvačica. | Pretraga po nazivu se radi u Pythonu, posle upita (commit "Ispravlja pretragu ponude za nazive sa slovima č, ć, š, ž i đ"). Ponovljena provera M13 prolazi. |
