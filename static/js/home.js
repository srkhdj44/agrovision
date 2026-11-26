// ------ Home page animations ------//

// Only hide things for animation when this script actually runs.
// Without JavaScript, every section stays visible.
document.documentElement.classList.add("anim");

const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

// ------ 1. Fill a confidence ring from 0 to its value ------//
function fillRing(ring, number, target) {
    if (reduceMotion) {
        ring.style.setProperty("--p", target);
        number.textContent = target + "%";
        return;
    }

    ring.style.setProperty("--p", 0);
    number.textContent = "0%";

    // Wait one frame so the browser sees the change from 0 and animates it
    requestAnimationFrame(function () {
        ring.style.setProperty("--p", target);
    });

    // Count the number up at the same time
    const duration = 1400;
    let start = null;
    function step(time) {
        if (start === null) {
            start = time;
        }
        const progress = Math.min((time - start) / duration, 1);
        const eased = 1 - Math.pow(1 - progress, 3); // fast at first, slow at the end
        number.textContent = Math.round(target * eased) + "%";
        if (progress < 1) {
            requestAnimationFrame(step);
        }
    }
    requestAnimationFrame(step);
}

// ------ 2. Hero card: scan the leaf, then show the result ------//
const demoImg = document.getElementById("demo-img");
const demoTag = document.getElementById("demo-tag");
const demoRing = document.getElementById("demo-ring");
const demoNum = document.getElementById("demo-num");

if (reduceMotion) {
    demoImg.classList.add("done");
} else {
    demoTag.textContent = "Scanning…";
    demoRing.style.setProperty("--p", 0);
    demoNum.textContent = "0%";

    setTimeout(function () {
        demoImg.classList.add("scanning");
    }, 900);

    setTimeout(function () {
        demoImg.classList.remove("scanning");
        demoImg.classList.add("done");
        demoTag.textContent = "Model focus";
        fillRing(demoRing, demoNum, 94);
    }, 4100);
}

// ------ 3. Show sections as they scroll into view ------//
const observer = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
        if (entry.isIntersecting) {
            entry.target.classList.add("in");
            observer.unobserve(entry.target); // animate only once
        }
    });
}, { threshold: 0.15 });

document.querySelectorAll(".reveal, #home-crops").forEach(function (element) {
    observer.observe(element);
});

// Make the crop tags pop in one after another
document.querySelectorAll("#home-crops li").forEach(function (tag, index) {
    tag.style.animationDelay = (index * 0.04) + "s";
});