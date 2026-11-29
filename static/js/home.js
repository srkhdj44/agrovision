// ------ Home page animations ------//
// Only hide sections for the fade-up when this script runs
document.documentElement.classList.add("anim");

const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

// ------ 1. Hero leaf: labels appear, then the leaf switches to the heatmap and back ------//
const stage = document.getElementById("stage");

if (stage) {
    setTimeout(function () {
        stage.classList.add("go");
    }, reduceMotion ? 0 : 600);

    if (!reduceMotion) {
        setInterval(function () {
            stage.classList.toggle("show-heat");
        }, 3500);
    }
}

// ------ 2. Sections fade up when they scroll into view ------//
const observer = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
        if (entry.isIntersecting) {
            entry.target.classList.add("in");
            observer.unobserve(entry.target);   // animate once only
        }
    });
}, { threshold: 0.12 });

document.querySelectorAll(".reveal").forEach(function (el) {
    observer.observe(el);
});