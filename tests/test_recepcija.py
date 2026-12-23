import pytest

from conftest import poruke, prijavi_recepciju
from models import db, Porudzbina, NA_CEKANJU, PRIHVACENA, ODBIJENA, ISPORUCENA, OTKAZANA


def nova_porudzbina():
    return Porudzbina.query.filter_by(sifra_statusa=NA_CEKANJU).first()


def test_bez_prijave_nema_recepcije(klijent):
    odgovor = klijent.get("/porudzbine")
    assert odgovor.status_code == 302
    assert "/prijava" in odgovor.headers["Location"]


@pytest.mark.parametrize("minuta, prolazi", [("0", False), ("1", True), ("180", True), ("181", False), ("", False)])
def test_granice_vremena_cekanja(klijent, minuta, prolazi):
    prijavi_recepciju(klijent)
    porudzbina = nova_porudzbina()
    klijent.post(f"/porudzbine/{porudzbina.sifra_porudzbine}/prihvati", data={"vreme_cekanja": minuta})
    db.session.refresh(porudzbina)
    assert (porudzbina.sifra_statusa == PRIHVACENA) == prolazi


def test_prihvatanje_pamti_ko_je_odlucio(klijent):
    prijavi_recepciju(klijent)
    porudzbina = nova_porudzbina()
    klijent.post(f"/porudzbine/{porudzbina.sifra_porudzbine}/prihvati", data={"vreme_cekanja": "15"})
    db.session.refresh(porudzbina)
    assert porudzbina.odluka.vreme_cekanja == 15
    assert porudzbina.odluka.zaposleni.korisnicko_ime == "recepcija1"


def test_ista_porudzbina_ne_moze_dva_puta_da_se_prihvati(klijent):
    prijavi_recepciju(klijent)
    sifra = nova_porudzbina().sifra_porudzbine
    klijent.post(f"/porudzbine/{sifra}/prihvati", data={"vreme_cekanja": "15"})
    odgovor = klijent.post(f"/porudzbine/{sifra}/prihvati", data={"vreme_cekanja": "30"}, follow_redirects=True)
    assert any("već obrađena" in poruka for poruka in poruke(odgovor))
    assert db.session.get(Porudzbina, sifra).odluka.vreme_cekanja == 15


def test_odbijanje_trazi_razlog(klijent):
    prijavi_recepciju(klijent)
    porudzbina = nova_porudzbina()
    klijent.post(f"/porudzbine/{porudzbina.sifra_porudzbine}/odbij", data={"razlog": "  "})
    db.session.refresh(porudzbina)
    assert porudzbina.sifra_statusa == NA_CEKANJU
    klijent.post(f"/porudzbine/{porudzbina.sifra_porudzbine}/odbij", data={"razlog": "Kuhinja je zatvorena."})
    db.session.refresh(porudzbina)
    assert porudzbina.sifra_statusa == ODBIJENA
    assert porudzbina.odluka.razlog_odbijanja == "Kuhinja je zatvorena."


def test_isporucuje_se_samo_prihvacena(klijent):
    prijavi_recepciju(klijent)
    porudzbina = nova_porudzbina()
    sifra = porudzbina.sifra_porudzbine
    klijent.post(f"/porudzbine/{sifra}/isporuci")
    db.session.refresh(porudzbina)
    assert porudzbina.sifra_statusa == NA_CEKANJU

    klijent.post(f"/porudzbine/{sifra}/prihvati", data={"vreme_cekanja": "10"})
    klijent.post(f"/porudzbine/{sifra}/isporuci")
    db.session.refresh(porudzbina)
    assert porudzbina.sifra_statusa == ISPORUCENA
    assert porudzbina.isporuka.zaposleni.korisnicko_ime == "recepcija1"

    odgovor = klijent.post(f"/porudzbine/{sifra}/isporuci", follow_redirects=True)
    assert any("nije prihvaćena ili je već isporučena" in poruka for poruka in poruke(odgovor))


def test_greska_se_ispravlja_vracanjem_korak_nazad(klijent):
    prijavi_recepciju(klijent)
    porudzbina = nova_porudzbina()
    sifra = porudzbina.sifra_porudzbine
    klijent.post(f"/porudzbine/{sifra}/odbij", data={"razlog": "Greškom odbijeno."})
    klijent.post(f"/porudzbine/{sifra}/vrati")
    db.session.refresh(porudzbina)
    assert porudzbina.sifra_statusa == NA_CEKANJU
    assert porudzbina.odluka is None

    klijent.post(f"/porudzbine/{sifra}/prihvati", data={"vreme_cekanja": "20"})
    klijent.post(f"/porudzbine/{sifra}/isporuci")
    klijent.post(f"/porudzbine/{sifra}/vrati")
    db.session.refresh(porudzbina)
    assert porudzbina.sifra_statusa == PRIHVACENA
    assert porudzbina.isporuka is None

    odgovor = klijent.post(f"/porudzbine/{sifra}/vrati", headers={"X-Requested-With": "fetch"})
    assert odgovor.get_json()["uspeh"]
    odgovor = klijent.post(f"/porudzbine/{sifra}/vrati", headers={"X-Requested-With": "fetch"})
    assert odgovor.get_json() == {"uspeh": False, "poruka": f"Porudžbina iz sobe {porudzbina.broj_sobe} je već na čekanju."}


def test_promena_vremena_samo_za_prihvacenu(klijent):
    prijavi_recepciju(klijent)
    porudzbina = nova_porudzbina()
    sifra = porudzbina.sifra_porudzbine
    klijent.post(f"/porudzbine/{sifra}/vreme", data={"vreme_cekanja": "30"})
    db.session.refresh(porudzbina)
    assert porudzbina.odluka is None

    klijent.post(f"/porudzbine/{sifra}/prihvati", data={"vreme_cekanja": "15"})
    klijent.post(f"/porudzbine/{sifra}/vreme", data={"vreme_cekanja": "181"})
    db.session.refresh(porudzbina)
    assert porudzbina.odluka.vreme_cekanja == 15
    klijent.post(f"/porudzbine/{sifra}/vreme", data={"vreme_cekanja": "45"})
    db.session.refresh(porudzbina)
    assert porudzbina.odluka.vreme_cekanja == 45


def test_broj_novih_raste_kad_gost_poruci(klijent):
    prijavi_recepciju(klijent)
    pre = klijent.get("/porudzbine/broj-novih").get_json()["broj"]
    with klijent.application.app_context():
        from models import QRKod, Stavka
        token = QRKod.query.filter_by(broj_sobe="101", aktivan=True).first().token
        espreso = Stavka.query.filter_by(naziv="Espreso").first().sifra_stavke
    klijent.post(f"/soba/{token}/porudzbina", data={f"kolicina_{espreso}": "1"})
    assert klijent.get("/porudzbine/broj-novih").get_json()["broj"] == pre + 1


def test_otkazana_porudzbina_ostaje_u_istoriji_i_ne_menja_se(klijent):
    prijavi_recepciju(klijent)
    p = nova_porudzbina()
    sifra = p.sifra_porudzbine
    klijent.post(f"/soba/{p.soba.aktivan_qr().token}/porudzbine/{sifra}/otkazi")
    for radnja in ["prihvati", "odbij", "isporuci", "vrati"]:
        odgovor = klijent.post(f"/porudzbine/{sifra}/{radnja}", data={"vreme_cekanja": "15", "razlog": "Nema."},
                               headers={"X-Requested-With": "fetch"})
        assert not odgovor.get_json()["uspeh"]
    db.session.refresh(p)
    assert p.sifra_statusa == OTKAZANA
    html = klijent.get("/porudzbine?prikaz=istorija&status=5").get_data(as_text=True)
    assert "Gost je otkazao porudžbinu." in html
