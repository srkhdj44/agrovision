/* Sticky header: background on scroll and active link on the Home page */
(function () {
    var header = document.getElementById("site-header");
    if (!header) return;

    var links = header.querySelectorAll("[data-nav]");
    var sections = ["home", "how", "about"]
        .map(function (id) { return document.getElementById(id); })
        .filter(function (el) { return el !== null; });
    var lockUntil = 0;

    function setActive(id) {
        links.forEach(function (a) { a.classList.toggle("active", a.dataset.nav === id); });
    }

    function currentSection() {
        var line = header.getBoundingClientRect().bottom + window.innerHeight * 0.3;
        var atBottom = window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 2;
        if (atBottom) return sections[sections.length - 1].id;
        var found = sections[0].id;
        sections.forEach(function (el) {
            if (el.getBoundingClientRect().top <= line) found = el.id;
        });
        return found;
    }

    var ticking = false;
    function update() {
        header.classList.toggle("scrolled", window.scrollY > 8);
        if (sections.length && Date.now() > lockUntil) setActive(currentSection());
        ticking = false;
    }

    window.addEventListener("scroll", function () {
        if (!ticking) { ticking = true; requestAnimationFrame(update); }
    }, { passive: true });

    /* On the Home page, highlight the clicked link straight away */
    links.forEach(function (a) {
        a.addEventListener("click", function () {
            if (!sections.length) return;
            setActive(a.dataset.nav);
            lockUntil = Date.now() + 900;
        });
    });

    update();
})();