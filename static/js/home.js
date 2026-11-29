// ------ Home page animations ------//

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