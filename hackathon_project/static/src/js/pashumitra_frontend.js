document.addEventListener("DOMContentLoaded", () => {
    const menuBtn = document.getElementById("pmMenuBtn");
    const nav = document.getElementById("pmNav");
    const serviceSelect = document.getElementById("service");

    if (menuBtn && nav) {
        menuBtn.addEventListener("click", () => {
            nav.classList.toggle("is-open");
        });

        nav.querySelectorAll("a").forEach((link) => {
            link.addEventListener("click", () => {
                nav.classList.remove("is-open");
            });
        });
    }

    document.querySelectorAll("[data-service]").forEach((btn) => {
        btn.addEventListener("click", () => {
            if (!serviceSelect) return;
            const target = btn.getAttribute("data-service");
            for (const opt of serviceSelect.options) {
                if (opt.value === target) {
                    serviceSelect.value = target;
                    break;
                }
            }
        });
    });
});
