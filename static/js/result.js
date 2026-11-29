// ------ Result page animations ------//

// Only start bars at 0 when this script runs. Without JS, they show at full width.
document.documentElement.classList.add("anim");

const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const resultPage = document.getElementById("result-page");
const ring = document.getElementById("res-ring");
const ringNum = document.getElementById("res-num");

// ------ 1. Fill the confidence ring and count the number up ------//
function fillRing(target) {
    if (reduceMotion) {
        return; // the ring already shows the value from the HTML
    }

    ring.style.setProperty("--p", 0);
    ringNum.textContent = "0%";

    // Wait two frames so the browser sees 0 first, then animates to the target
    requestAnimationFrame(function () {
        requestAnimationFrame(function () {
            ring.style.setProperty("--p", target);
        });
    });

    const duration = 1400;
    let start = null;
    function step(time) {
        if (start === null) {
            start = time;
        }
        const progress = Math.min((time - start) / duration, 1);
        const eased = 1 - Math.pow(1 - progress, 3); // fast at first, slow at the end
        ringNum.textContent = Math.round(target * eased) + "%";
        if (progress < 1) {
            requestAnimationFrame(step);
        }
    }
    requestAnimationFrame(step);
}

if (ring) {
    fillRing(Number(ring.dataset.value));
}

// ------ 2. Grow the probability bars ------//
requestAnimationFrame(function () {
    requestAnimationFrame(function () {
        resultPage.classList.add("shown");
    });
});