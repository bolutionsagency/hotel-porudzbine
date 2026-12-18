import os
import re
import sys
import tempfile

import pytest

FOLDER_PROJEKTA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, FOLDER_PROJEKTA)
# testovi rade nad privremenom bazom, a ne nad instance/hotel.db
os.environ["BAZA"] = "sqlite:///" + os.path.join(tempfile.mkdtemp(), "test.db")

from app import app
from pocetni_podaci import napuni_bazu


@pytest.fixture
def klijent():
    app.config["TESTING"] = True
    with app.app_context():
        napuni_bazu()
        yield app.test_client()


def prijavi(klijent, korisnicko_ime, lozinka):
    return klijent.post("/prijava", data={"korisnicko_ime": korisnicko_ime, "lozinka": lozinka},
                        follow_redirects=True)


def prijavi_menadzera(klijent):
    return prijavi(klijent, "menadzer", "menadzer123")


def prijavi_recepciju(klijent):
    return prijavi(klijent, "recepcija1", "recepcija123")


def poruke(odgovor):
    html = odgovor.get_data(as_text=True)
    delovi = re.findall(r'class="(?:poruka [a-z]+|greska-linija)"[^>]*>(.*?)</p>', html, re.S)
    return [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", deo)).strip() for deo in delovi]
