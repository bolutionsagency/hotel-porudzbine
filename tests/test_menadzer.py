from conftest import poruke, prijavi, prijavi_menadzera, prijavi_recepciju
from models import db, Kategorija, Soba, Stavka, Zaposleni


def test_pogresna_lozinka(klijent):
    odgovor = prijavi(klijent, "menadzer", "pogresna")
    assert "Korisničko ime ili lozinka nisu tačni." in poruke(odgovor)


def test_recepcioner_ne_vodi_ponudu(klijent):
    prijavi_recepciju(klijent)
    odgovor = klijent.get("/ponuda", follow_redirects=True)
    assert "Ovu stranicu može da otvori samo menadžer." in poruke(odgovor)


def test_porucena_stavka_se_ne_brise(klijent):
    prijavi_menadzera(klijent)
    espreso = Stavka.query.filter_by(naziv="Espreso").first().sifra_stavke
    klijent.post(f"/stavke/{espreso}/brisanje")
    assert db.session.get(Stavka, espreso) is not None


def test_neporucena_stavka_se_brise(klijent):
    prijavi_menadzera(klijent)
    transfer = Stavka.query.filter_by(naziv="Transfer do autobuske stanice").first().sifra_stavke
    klijent.post(f"/stavke/{transfer}/brisanje")
    assert db.session.get(Stavka, transfer) is None


def test_kategorija_sa_stavkama_se_ne_brise(klijent):
    prijavi_menadzera(klijent)
    klijent.post("/kategorije/1/brisanje")
    assert db.session.get(Kategorija, 1) is not None


def test_cena_mora_biti_broj_i_ne_negativna(klijent):
    prijavi_menadzera(klijent)
    pre = Stavka.query.count()
    for cena in ["abc", "-5", ""]:
        klijent.post("/stavke/nova", data={"naziv": "Kafa", "cena": cena, "sifra_kategorije": "2"})
    assert Stavka.query.count() == pre


def test_soba_sa_porudzbinama_se_ne_brise(klijent):
    prijavi_menadzera(klijent)
    klijent.post("/sobe/101/brisanje")
    assert db.session.get(Soba, "101") is not None


def test_novi_qr_kod_ostavlja_tacno_jedan_aktivan(klijent):
    prijavi_menadzera(klijent)
    stari = db.session.get(Soba, "102").aktivan_qr().token
    klijent.post("/sobe/102/novi-kod")
    soba = db.session.get(Soba, "102")
    assert sum(1 for kod in soba.qr_kodovi if kod.aktivan) == 1
    assert soba.aktivan_qr().token != stari
    assert klijent.get(f"/soba/{stari}").status_code == 404


def test_zauzeto_korisnicko_ime(klijent):
    prijavi_menadzera(klijent)
    odgovor = klijent.post("/zaposleni/novi", data={"ime": "Ana", "prezime": "Ilić", "korisnicko_ime": "recepcija1",
                                                    "lozinka": "ana12345", "uloga": "Recepcioner"})
    assert "Korisničko ime „recepcija1“ je zauzeto." in poruke(odgovor)


def test_zaposleni_sa_odlukama_se_ne_brise_a_deaktiviran_ne_moze_da_se_prijavi(klijent):
    prijavi_menadzera(klijent)
    stefan = Zaposleni.query.filter_by(korisnicko_ime="recepcija1").first().sifra_zaposlenog
    klijent.post(f"/zaposleni/{stefan}/brisanje")
    assert db.session.get(Zaposleni, stefan) is not None
    klijent.post(f"/zaposleni/{stefan}/aktivnost")
    klijent.get("/odjava")
    odgovor = prijavi_recepciju(klijent)
    assert "Ovaj nalog je deaktiviran. Obratite se menadžeru." in poruke(odgovor)


def test_statistika_racuna_samo_prihvacene_i_isporucene(klijent):
    prijavi_menadzera(klijent)
    html = klijent.get("/statistika").get_data(as_text=True)
    assert "<span>Porudžbine</span><strong>5</strong>" in html
    odgovor = klijent.get("/statistika?od=2026-12-20&do=2026-12-01", follow_redirects=True)
    assert any("datum od ne sme biti posle datuma do" in poruka for poruka in poruke(odgovor))


def test_pretraga_ne_razlikuje_velika_i_mala_slova_sa_kvacicama(klijent):
    prijavi_menadzera(klijent)
    for tekst in ["čaša", "ČAŠA", "palačinke"]:
        html = klijent.get(f"/ponuda?pretraga={tekst}").get_data(as_text=True)
        assert "Čaša crnog vina" in html or "Palačinke sa eurokremom" in html
