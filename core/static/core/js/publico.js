(function () {
  var root = document.documentElement;
  var button = document.querySelector("[data-theme-toggle]");
  var key = "cc_public_theme";

  function setTheme(theme) {
    root.dataset.theme = theme;
    if (button) {
      var oscuro = theme === "dark";
      button.setAttribute("aria-label", oscuro ? "Cambiar a modo claro" : "Cambiar a modo oscuro");
      button.setAttribute("title", oscuro ? "Cambiar a modo claro" : "Cambiar a modo oscuro");
    }
  }

  var navLinks = document.querySelectorAll(".public-nav a[href^='#']");
  function updateActiveLink() {
    var currentHash = window.location.hash || "#inicio";
    navLinks.forEach(function (link) {
      if (link.getAttribute("href") === currentHash) {
        link.setAttribute("aria-current", "location");
      } else {
        link.removeAttribute("aria-current");
      }
    });
  }

  document.querySelectorAll("[data-carousel]").forEach(function (carousel) {
    var slides = Array.prototype.slice.call(carousel.querySelectorAll("[data-carousel-slide]"));
    var indicators = Array.prototype.slice.call(carousel.querySelectorAll("[data-carousel-to]"));
    var previous = carousel.querySelector("[data-carousel-prev]");
    var next = carousel.querySelector("[data-carousel-next]");
    var active = slides.findIndex(function (slide) { return !slide.hidden; });
    var interval;
    if (!slides.length) return;
    if (active < 0) active = 0;

    function showSlide(index) {
      active = (index + slides.length) % slides.length;
      slides.forEach(function (slide, i) {
        slide.hidden = i !== active;
        slide.setAttribute("aria-hidden", i !== active ? "true" : "false");
      });
      indicators.forEach(function (indicator, i) {
        if (i === active) indicator.setAttribute("aria-current", "true");
        else indicator.removeAttribute("aria-current");
      });
    }

    function startRotation() {
      window.clearInterval(interval);
      interval = window.setInterval(function () { showSlide(active + 1); }, 10000);
    }

    function moveTo(index) {
      showSlide(index);
      startRotation();
    }

    if (previous) previous.addEventListener("click", function () { moveTo(active - 1); });
    if (next) next.addEventListener("click", function () { moveTo(active + 1); });
    indicators.forEach(function (indicator) {
      indicator.addEventListener("click", function () {
        moveTo(Number(indicator.getAttribute("data-carousel-to")));
      });
    });
    carousel.addEventListener("mouseenter", function () { window.clearInterval(interval); });
    carousel.addEventListener("mouseleave", startRotation);
    carousel.addEventListener("focusin", function () { window.clearInterval(interval); });
    carousel.addEventListener("focusout", startRotation);
    showSlide(active);
    startRotation();
  });

  var saved;
  try { saved = localStorage.getItem(key); } catch (error) { saved = null; }
  setTheme(saved === "dark" ? "dark" : "light");
  updateActiveLink();
  window.addEventListener("hashchange", updateActiveLink);

  if (button) {
    button.addEventListener("click", function () {
      var theme = root.dataset.theme === "dark" ? "light" : "dark";
      setTheme(theme);
      try { localStorage.setItem(key, theme); } catch (error) {}
    });
  }
})();
