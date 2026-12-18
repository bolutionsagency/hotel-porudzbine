import pytest

from conftest import poruke
from models import db, Soba, Stavka, Porudzbina, QRKod, NA_CEKANJU


def token_sobe(broj):
    return db.session.get(Soba, broj).aktivan_qr().token


def sifra_stavke(naziv):
    return Stavka.query.filter_by(naziv=naziv).first().sifra_stavke


def test_nepostojeci_link_ne_otvara_ponudu(klijent):
    odgovor = klijent.get("/soba/NEPOSTOJI")
    assert odgovor.status_code == 404
    assert "Link nije važeći" in odgovor.get_data(as_text=True)


def test_stari_qr_kod_vise_ne_vazi(klijent):
    stari = QRKod.query.filter_by(broj_sobe="201", aktivan=False).first().token
    assert klijent.get(f"/soba/{stari}").status_code == 404


def test_gost_ne_vidi_iskljucenu_stavku(klijent):
    html = klijent.get(f"/soba/{token_sobe('101')}").get_data(as_text=True)
    assert "Espreso" in html
    assert "Iznajmljivanje bicikla" not in html


def test_porudzbina_mora_imati_stavku(klijent):
    pre = Porudzbina.query.count()
    odgovor = klijent.post(f"/soba/{token_sobe('101')}/porudzbina", data={"napomena": "x"})
    assert "Izaberite bar jednu stavku." in poruke(odgovor)
    assert Porudzbina.query.count() == pre


@pytest.mark.parametrize("kolicina, prolazi", [("1", True), ("20", True), ("21", False), ("-1", False), ("dva", False)])
def test_granice_kolicine(klijent, kolicina, prolazi):
    pre = Porudzbina.query.count()
    klijent.post(f"/soba/{token_sobe('101')}/porudzbina", data={f"kolicina_{sifra_stavke('Espreso')}": kolicina})
    assert (Porudzbina.query.count() == pre + 1) == prolazi


def test_iskljucena_stavka_ne_moze_da_se_poruci(klijent):
    odgovor = klijent.post(f"/soba/{token_sobe('101')}/porudzbina",
                           data={f"kolicina_{sifra_stavke('Iznajmljivanje bicikla')}": "1"})
    assert "Jedna od izabranih stavki više nije u ponudi." in poruke(odgovor)


def test_nova_porudzbina_je_na_cekanju_i_pamti_cenu(klijent):
    espreso = sifra_stavke("Espreso")
    klijent.post(f"/soba/{token_sobe('101')}/porudzbina", data={f"kolicina_{espreso}": "2"})
    porudzbina = Porudzbina.query.order_by(Porudzbina.sifra_porudzbine.desc()).first()
    assert porudzbina.sifra_statusa == NA_CEKANJU
    assert porudzbina.ukupno() == 440

    db.session.get(Stavka, espreso).cena = 300
    db.session.commit()
    assert porudzbina.ukupno() == 440
