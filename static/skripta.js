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

function otvoriStavku(izvor) {
    const prozor = document.getElementById("prozor-stavka");
    const forma = prozor.querySelector("form");
    forma.action = izvor.dataset.akcija;
    forma.naziv.value = izvor.dataset.naziv || "";
    forma.cena.value = izvor.dataset.cena || "";
    forma.opis.value = izvor.dataset.opis || "";
    forma.sifra_kategorije.value = izvor.dataset.kategorija;
    prozor.querySelector("h2").textContent = izvor.dataset.naslov;
    prozor.querySelectorAll(".greska-linija").forEach(function (greska) {
        greska.remove();
    });
    prozor.showModal();
    forma.naziv.focus();
}

document.addEventListener("DOMContentLoaded", function () {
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
