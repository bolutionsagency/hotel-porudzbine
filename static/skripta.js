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
    prozor.querySelector(".prozor-zaglavlje h2").textContent = izvor.dataset.naslov;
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
    // brisanje se nudi samo kad se otvara nešto što već postoji
    prozor.querySelectorAll(".forma-brisanje").forEach(function (brisanje) {
        brisanje.hidden = !izvor.dataset.brisanje;
        brisanje.action = izvor.dataset.brisanje || "";
    });
    if (!prozor.open) {
        prozor.showModal();
    }
    const prvoPolje = forma.querySelector("input:not([type=\"hidden\"]), textarea");
    if (prvoPolje) {
        prvoPolje.focus();
    }
}

function promeniPrekidac(forma) {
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
            forma.closest(".moze-neaktivan").classList.toggle("neaktivan", !podaci.ukljuceno);
        })
        .catch(function () {
            forma.submit();
        });
}

function ikonaPoruke(uspeh) {
    return document.getElementById(uspeh ? "ikona-uspeh" : "ikona-greska").content.cloneNode(true);
}

function prikaziObavestenje(poruka, uspeh) {
    const red = document.createElement("p");
    red.className = "poruka " + (uspeh ? "uspeh" : "greska");
    red.setAttribute("role", "status");
    red.append(ikonaPoruke(uspeh), poruka);
    red.addEventListener("click", function () {
        red.remove();
    });
    document.querySelector(".obavestenja").appendChild(red);
    setTimeout(function () {
        red.remove();
    }, 9000);
}

function prikaziGreskuUProzoru(forma, poruka) {
    forma.querySelectorAll(".greska-linija").forEach(function (greska) {
        greska.remove();
    });
    const red = document.createElement("p");
    red.className = "greska-linija";
    red.setAttribute("role", "alert");
    red.append(ikonaPoruke(false), poruka);
    forma.prepend(red);
}

// strana se ponovo učita u pozadini i zamene se samo delovi koji su se promenili
function osveziStranu() {
    return fetch(location.href)
        .then(function (odgovor) {
            return odgovor.text();
        })
        .then(function (html) {
            const nova = new DOMParser().parseFromString(html, "text/html");
            ["#tabla", ".meni nav", "#moje-porudzbine", "#oznaka-porudzbina"].forEach(function (izbor) {
                const staro = document.querySelector(izbor);
                const novo = nova.querySelector(izbor);
                if (staro && novo && staro.innerHTML !== novo.innerHTML) {
                    staro.replaceWith(novo);
                }
            });
        });
}

function posaljiBezOsvezavanja(forma) {
    const prozor = forma.closest("dialog");
    fetch(forma.action, { method: "POST", body: new FormData(forma), headers: { "X-Requested-With": "fetch" } })
        .then(function (odgovor) {
            if (!odgovor.ok) {
                throw new Error();
            }
            return odgovor.json();
        })
        .then(function (odgovor) {
            if (!odgovor.uspeh && prozor) {
                prikaziGreskuUProzoru(forma, odgovor.poruka);
                return;
            }
            document.querySelectorAll("dialog[open]").forEach(function (otvoren) {
                otvoren.close();
            });
            prikaziObavestenje(odgovor.poruka, odgovor.uspeh);
            osveziStranu();
        })
        .catch(function () {
            forma.submit();
        });
}

function izaberiVreme(dugme, minuta) {
    const forma = dugme.closest("form");
    forma.elements.vreme_cekanja.value = minuta;
    forma.requestSubmit();
}

function otvoriDetalje(red) {
    const prozor = document.getElementById("prozor-detalji");
    const sablon = document.getElementById(red.dataset.detalji);
    prozor.querySelector(".prozor-telo").replaceChildren(sablon.content.cloneNode(true));
    prozor.showModal();
}

// zvono kad stigne nova porudžbina; proverava se na svakoj strani zaposlenog
let zvono = null;

function proveriNovePorudzbine() {
    fetch(document.body.dataset.nove)
        .then(function (odgovor) {
            return odgovor.json();
        })
        .then(function (podaci) {
            const bilo = parseInt(document.body.dataset.brojNovih, 10) || 0;
            document.body.dataset.brojNovih = podaci.broj;
            if (podaci.broj > bilo) {
                zvono.currentTime = 0;
                zvono.play().catch(function () {});
                prikaziObavestenje(podaci.broj - bilo === 1 ? "Stigla je nova porudžbina." : "Stiglo je novih porudžbina: " + (podaci.broj - bilo) + ".", true);
            }
            if (podaci.broj !== bilo) {
                osveziStranu();
            }
        })
        .catch(function () {});
}

document.addEventListener("submit", function (dogadjaj) {
    const forma = dogadjaj.target;
    if (forma.classList.contains("forma-prekidac")) {
        dogadjaj.preventDefault();
        promeniPrekidac(forma);
    } else if (forma.classList.contains("bez-osvezavanja")) {
        dogadjaj.preventDefault();
        posaljiBezOsvezavanja(forma);
    }
});

document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll(".zona-slike").forEach(pripremiZonuSlike);
    if (document.body.dataset.nove) {
        zvono = new Audio("/static/zvono.wav");
        setInterval(proveriNovePorudzbine, 8000);
    }
    const tabla = document.querySelector("[data-osvezavanje]");
    if (tabla) {
        // nove porudžbine stižu same, bez treptanja strane; ne osvežava se dok je otvoren neki prozor
        setInterval(function () {
            if (!document.querySelector("dialog[open]")) {
                osveziStranu();
            }
        }, tabla.dataset.osvezavanje * 1000);
    }
    const porudzbina = document.getElementById("forma-porudzbina");
    if (porudzbina) {
        pripremiPorudzbinu(porudzbina);
        const ekran = location.hash.slice(1);
        if (document.getElementById("ekran-" + ekran)) {
            prikaziEkran(ekran);
        }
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

function sacuvajFajl(fajl, ime) {
    const veza = document.createElement("a");
    veza.href = URL.createObjectURL(fajl);
    veza.download = ime;
    veza.click();
}

// QR kod se preuzima kao SVG ili PNG; PNG se crta na platnu iz istog SVG-a
function preuzmiQR(dugme, format) {
    const deo = dugme.closest(".qr-preuzimanje");
    const svg = deo.querySelector(".qr-pregled svg").cloneNode(true);
    const velicina = 1200;
    const ime = "qr-soba-" + deo.dataset.soba;
    svg.setAttribute("width", velicina);
    svg.setAttribute("height", velicina);
    if (deo.querySelector('input[value="bela"]').checked) {
        const pozadina = document.createElementNS("http://www.w3.org/2000/svg", "rect");
        pozadina.setAttribute("width", "100%");
        pozadina.setAttribute("height", "100%");
        pozadina.setAttribute("fill", "#ffffff");
        svg.prepend(pozadina);
    }
    const svgFajl = new Blob([new XMLSerializer().serializeToString(svg)], { type: "image/svg+xml" });
    if (format === "svg") {
        sacuvajFajl(svgFajl, ime + ".svg");
        return;
    }
    const slika = new Image();
    slika.onload = function () {
        const platno = document.createElement("canvas");
        platno.width = velicina;
        platno.height = velicina;
        platno.getContext("2d").drawImage(slika, 0, 0, velicina, velicina);
        platno.toBlob(function (png) {
            sacuvajFajl(png, ime + ".png");
        });
    };
    slika.src = URL.createObjectURL(svgFajl);
}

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

// gost menja ekran preko donjeg menija, bez učitavanja nove strane;
// ekran se pamti u adresi (#info), pa osvežavanje strane ostaje na istom ekranu
function prikaziEkran(ime) {
    document.querySelectorAll(".ekran").forEach(function (ekran) {
        ekran.hidden = ekran.id !== "ekran-" + ime;
    });
    document.querySelectorAll(".gost-meni [data-ekran]").forEach(function (dugme) {
        dugme.classList.toggle("aktivan", dugme.dataset.ekran === ime);
    });
    history.replaceState(null, "", ime === "ponuda" ? location.pathname : "#" + ime);
    window.scrollTo(0, 0);
}

function otvoriIzborDela(dugme) {
    const otvoren = dugme.getAttribute("aria-expanded") === "true";
    dugme.setAttribute("aria-expanded", !otvoren);
}

// stavke ranije porudžbine idu u korpu; stavke koje više nisu u ponudi se preskaču
function poruciPonovo(dugme) {
    const forma = document.getElementById("forma-porudzbina");
    JSON.parse(dugme.dataset.stavke).forEach(function (par) {
        const polje = forma.elements["kolicina_" + par[0]];
        if (polje) {
            polje.value = par[1];
        }
    });
    forma.dispatchEvent(new Event("osvezi-korpu"));
    prikaziEkran("ponuda");
    document.getElementById("prozor-porudzbina").showModal();
}

function idiNaDeo(id) {
    document.querySelector(".izbor-dela-dugme").setAttribute("aria-expanded", "false");
    document.getElementById(id).scrollIntoView({ behavior: "smooth" });
}

// padajući meni se zatvara klikom bilo gde van njega
document.addEventListener("click", function (dogadjaj) {
    const dugme = document.querySelector(".izbor-dela-dugme");
    if (dugme && !dogadjaj.target.closest(".izbor-dela")) {
        dugme.setAttribute("aria-expanded", "false");
    }
});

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
        const slika = kartica.querySelector("img.stavka-pozadina");
        const red = document.createElement("li");
        red.innerHTML = '<span class="red-slika"></span><div class="red-info"><strong></strong><span></span></div>' +
            '<b></b><div class="koracnik vidljiv"><button type="button"></button>' +
            '<span class="koracnik-broj"></span><button type="button">+</button></div>';
        if (slika) {
            red.querySelector(".red-slika").style.backgroundImage = "url('" + slika.src + "')";
        }
        red.querySelector("strong").textContent = kartica.dataset.naziv;
        red.querySelector(".red-info span").textContent = cena ? uDinarima(cena) : "Besplatno";
        red.querySelector("b").textContent = cena ? uDinarima(cena * kolicina) : "";
        red.querySelector(".koracnik-broj").textContent = kolicina;
        const dugmad = red.querySelectorAll("button");
        // na količini 1 levo dugme uklanja stavku iz korpe
        dugmad[0].textContent = kolicina === 1 ? "×" : "−";
        dugmad[0].setAttribute("aria-label", kolicina === 1 ? "Ukloni" : "Manje");
        dugmad[0].addEventListener("click", function () { postavi(kartica, kolicina - 1); });
        dugmad[1].addEventListener("click", function () { postavi(kartica, kolicina + 1); });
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
        forma.querySelector(".korpa-jos").hidden = broj === 0;
        forma.querySelector(".korpa-podaci").hidden = broj === 0;
    }

    forma.addEventListener("osvezi-korpu", osvezi);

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
