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
    const forma = prozor.querySelector("form.forma-prozor");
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
    if (!prozor.open) {
        prozor.showModal();
    }
    const prvoPolje = forma.querySelector("input:not([type=\"hidden\"]), textarea");
    if (prvoPolje) {
        prvoPolje.focus();
    }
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
    const kolone = document.querySelector("[data-osvezavanje]");
    if (kolone) {
        // nove porudžbine stižu same; strana se ne osvežava dok je otvoren neki prozor
        setInterval(function () {
            if (!document.querySelector("dialog[open]")) {
                location.reload();
            }
        }, kolone.dataset.osvezavanje * 1000);
    }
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
        if (prozor.dataset.zatvoriPosle) {
            setTimeout(function () {
                prozor.close();
            }, prozor.dataset.zatvoriPosle * 1000);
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
    const kartice = forma.querySelectorAll(".stavka-kartica");

    function kolicinaPolje(kartica) {
        return kartica.querySelector('input[type="hidden"]');
    }

    function postavi(kartica, kolicina) {
        kolicinaPolje(kartica).value = Math.min(20, Math.max(0, kolicina));
        osvezi();
    }

    function napraviRed(kartica, kolicina) {
        const cena = parseFloat(kartica.dataset.cena);
        const red = document.createElement("li");
        red.innerHTML = '<div><strong></strong><span></span></div>' +
            '<div class="koracnik vidljiv"><button type="button">−</button><span class="koracnik-broj"></span>' +
            '<button type="button">+</button></div><button type="button" class="ukloni">Ukloni</button>';
        red.querySelector("strong").textContent = kartica.dataset.naziv;
        red.querySelector("span").textContent = uDinarima(cena) + " × " + kolicina + " = " + uDinarima(cena * kolicina);
        red.querySelector(".koracnik-broj").textContent = kolicina;
        const dugmad = red.querySelectorAll("button");
        dugmad[0].addEventListener("click", function () { postavi(kartica, kolicina - 1); });
        dugmad[1].addEventListener("click", function () { postavi(kartica, kolicina + 1); });
        dugmad[2].addEventListener("click", function () { postavi(kartica, 0); });
        return red;
    }

    function osvezi() {
        let broj = 0;
        let ukupno = 0;
        const pregled = forma.querySelector(".pregled-porudzbine");
        pregled.innerHTML = "";
        kartice.forEach(function (kartica) {
            const kolicina = parseInt(kolicinaPolje(kartica).value, 10) || 0;
            kartica.classList.toggle("izabrana", kolicina > 0);
            kartica.querySelector(".koracnik-broj").textContent = kolicina;
            if (kolicina > 0) {
                broj += kolicina;
                ukupno += kolicina * parseFloat(kartica.dataset.cena);
                pregled.appendChild(napraviRed(kartica, kolicina));
            }
        });
        const tekstBroja = broj === 1 ? "1 stavka" : broj + (broj % 10 >= 2 && broj % 10 <= 4 && (broj < 12 || broj > 14) ? " stavke" : " stavki");
        forma.querySelector(".gost-traka").classList.toggle("vidljiva", broj > 0);
        forma.querySelector(".traka-broj").textContent = tekstBroja;
        forma.querySelector(".traka-ukupno").textContent = uDinarima(ukupno);
        forma.querySelectorAll(".pregled-ukupno").forEach(function (polje) {
            polje.textContent = uDinarima(ukupno);
        });
        forma.querySelector(".podnaslov-porudzbine").textContent = forma.dataset.soba + " · " + tekstBroja;
        forma.querySelector(".prazna-korpa").hidden = broj > 0;
        forma.querySelector(".dugme-poruci").disabled = broj === 0;
    }

    kartice.forEach(function (kartica) {
        const polje = kolicinaPolje(kartica);
        kartica.querySelector(".dugme-dodaj").addEventListener("click", function () {
            postavi(kartica, 1);
        });
        kartica.querySelectorAll(".koracnik button").forEach(function (dugme) {
            dugme.addEventListener("click", function () {
                postavi(kartica, (parseInt(polje.value, 10) || 0) + parseInt(dugme.dataset.korak, 10));
            });
        });
    });
    osvezi();
}
