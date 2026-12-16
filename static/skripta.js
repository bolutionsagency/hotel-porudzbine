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
