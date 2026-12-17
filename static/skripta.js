function prikaziLozinku(dugme) {
    const polje = dugme.parentElement.querySelector("input");
    const prikazana = polje.type === "password";
    polje.type = prikazana ? "text" : "password";
    dugme.classList.toggle("ukljuceno", prikazana);
    dugme.setAttribute("aria-pressed", prikazana);
    dugme.setAttribute("aria-label", prikazana ? "Sakrij lozinku" : "Prikaži lozinku");
    dugme.title = prikazana ? "Sakrij lozinku" : "Prikaži lozinku";
    polje.focus();
}

function otvoriProzor(izvor) {
    const prozor = document.getElementById(izvor.dataset.prozor);
    const forma = prozor.querySelector("form");
    forma.action = izvor.dataset.akcija;
    prozor.querySelector("h2").textContent = izvor.dataset.naslov;
    forma.querySelectorAll('input:not([type="radio"]):not([type="hidden"]), textarea').forEach(function (polje) {
        polje.value = "";
    });
    // data-polje-naziv="..." upisuje se u polje forme koje se zove naziv
    Object.keys(izvor.dataset).forEach(function (kljuc) {
        if (kljuc.startsWith("polje")) {
            const ime = kljuc.charAt(5).toLowerCase() + kljuc.slice(6);
            forma.elements[ime].value = izvor.dataset[kljuc];
        }
    });
    prozor.querySelectorAll("[data-izmena], [data-novo]").forEach(function (element) {
        element.textContent = izvor.dataset.izmena ? element.dataset.izmena : element.dataset.novo;
    });
    const zona = prozor.querySelector(".zona-slike");
    if (zona) {
        postaviSliku(zona, izvor.dataset.slika || "");
        forma.ukloni_sliku.value = "";
    }
    prozor.querySelectorAll(".greska-linija").forEach(function (greska) {
        greska.remove();
    });
    prozor.showModal();
    forma.querySelector("input:not([type=\"hidden\"])").focus();
}

function promeniPrekidac(dogadjaj) {
    dogadjaj.preventDefault();
    const forma = dogadjaj.target;
    const dugme = forma.querySelector(".prekidac");
    fetch(forma.action, { method: "POST", headers: { "X-Requested-With": "fetch" } })
        .then(function (odgovor) {
            if (!odgovor.ok) {
                throw new Error();
            }
            return odgovor.json();
        })
        .then(function (podaci) {
            dugme.setAttribute("aria-checked", podaci.ukljuceno);
            forma.querySelector(".prekidac-tekst").textContent =
                podaci.ukljuceno ? forma.dataset.ukljuceno : forma.dataset.iskljuceno;
            forma.closest("tr").classList.toggle("neaktivan", !podaci.ukljuceno);
        })
        .catch(function () {
            forma.submit();
        });
}

document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll(".forma-prekidac").forEach(function (forma) {
        forma.addEventListener("submit", promeniPrekidac);
    });
    document.querySelectorAll(".zona-slike").forEach(pripremiZonuSlike);
    const porudzbina = document.getElementById("forma-porudzbina");
    if (porudzbina) {
        pripremiPorudzbinu(porudzbina);
    }
    document.querySelectorAll("dialog.prozor").forEach(function (prozor) {
        prozor.addEventListener("click", function (dogadjaj) {
            if (dogadjaj.target === prozor) {
                prozor.close();
            }
        });
        if (prozor.hasAttribute("data-otvori")) {
            prozor.showModal();
        }
    });
});

function postaviSliku(zona, adresa) {
    zona.querySelector(".slika-prikaz").src = adresa;
    zona.classList.toggle("ima-sliku", Boolean(adresa));
}

function pripremiZonuSlike(zona) {
    const polje = zona.querySelector('input[type="file"]');
    const ukloni = zona.querySelector('input[name="ukloni_sliku"]');

    function prikaziFajl(fajl) {
        postaviSliku(zona, URL.createObjectURL(fajl));
        ukloni.value = "";
    }

    zona.addEventListener("click", function (dogadjaj) {
        if (!dogadjaj.target.closest(".ukloni-sliku")) {
            polje.click();
        }
    });
    polje.addEventListener("change", function () {
        if (polje.files.length > 0) {
            prikaziFajl(polje.files[0]);
        }
    });
    zona.addEventListener("dragover", function (dogadjaj) {
        dogadjaj.preventDefault();
        zona.classList.add("prevlacenje");
    });
    zona.addEventListener("dragleave", function () {
        zona.classList.remove("prevlacenje");
    });
    zona.addEventListener("drop", function (dogadjaj) {
        dogadjaj.preventDefault();
        zona.classList.remove("prevlacenje");
        const fajl = dogadjaj.dataTransfer.files[0];
        if (fajl) {
            const prenos = new DataTransfer();
            prenos.items.add(fajl);
            polje.files = prenos.files;
            prikaziFajl(fajl);
        }
    });
    zona.querySelector(".ukloni-sliku").addEventListener("click", function () {
        polje.value = "";
        ukloni.value = "da";
        postaviSliku(zona, "");
    });
}

function uDinarima(iznos) {
    return iznos.toLocaleString("sr-RS", { maximumFractionDigits: 2 }) + " din";
}

function pripremiPorudzbinu(forma) {
    const redovi = forma.querySelectorAll(".kolicina");

    function osvezi() {
        let broj = 0;
        let ukupno = 0;
        const pregled = forma.querySelector(".pregled-porudzbine");
        pregled.innerHTML = "";
        redovi.forEach(function (red) {
            const kolicina = parseInt(red.querySelector("input").value, 10) || 0;
            red.classList.toggle("izabrano", kolicina > 0);
            if (kolicina > 0) {
                const cena = parseFloat(red.dataset.cena);
                broj += kolicina;
                ukupno += kolicina * cena;
                const stavka = document.createElement("li");
                stavka.innerHTML = "<span></span><span></span>";
                stavka.children[0].textContent = kolicina + " × " + red.dataset.naziv;
                stavka.children[1].textContent = uDinarima(kolicina * cena);
                pregled.appendChild(stavka);
            }
        });
        forma.querySelector(".gost-traka").classList.toggle("vidljiva", broj > 0);
        forma.querySelector(".traka-broj").textContent = broj;
        forma.querySelector(".traka-ukupno").textContent = uDinarima(ukupno);
        forma.querySelector(".pregled-ukupno").textContent = uDinarima(ukupno);
    }

    redovi.forEach(function (red) {
        const polje = red.querySelector("input");
        red.querySelectorAll(".kolicina-dugme").forEach(function (dugme) {
            dugme.addEventListener("click", function () {
                const nova = (parseInt(polje.value, 10) || 0) + parseInt(dugme.dataset.korak, 10);
                polje.value = Math.min(20, Math.max(0, nova));
                osvezi();
            });
        });
        polje.addEventListener("input", osvezi);
    });
    osvezi();
}
