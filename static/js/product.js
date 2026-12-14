/* Mobile nav toggle, offer banner date guard, and Home Cold Brew carousel */
document.addEventListener("DOMContentLoaded", () => {
  const toggleBtn = document.getElementById("nav-toggle");
  const nav = document.getElementById("primary-nav");

  if (toggleBtn && nav) {
    toggleBtn.addEventListener("click", () => {
      const isOpen = nav.classList.toggle("is-open");
      toggleBtn.setAttribute("aria-expanded", String(isOpen));
    });
  }

  const banner = document.getElementById("offer-banner");
  if (banner) {
    const start = banner.dataset.startDate;
    const end = banner.dataset.endDate;
    if (start && end) {
      const today = new Date().toISOString().slice(0, 10);
      if (today < start || today > end) {
        banner.hidden = true;
      }
    }
  }

  // Interactive Cold Brew dark-brown showcase carousel on Home
  const showcaseDataEl = document.getElementById("showcase-data");
  if (showcaseDataEl) {
    const products = JSON.parse(showcaseDataEl.textContent || "[]");
    if (products.length > 0) {
      let currentIndex = 0;
      const packEl = document.getElementById("showcase-pack");
      const titleEl = document.getElementById("showcase-title");
      const descEl = document.getElementById("showcase-desc");
      const linkEl = document.getElementById("showcase-link");
      const bulletsEl = document.getElementById("showcase-bullets");
      const prevBtn = document.getElementById("showcase-prev");
      const nextBtn = document.getElementById("showcase-next");

      function renderSlide(idx) {
        const item = products[idx];
        if (!item) return;
        if (packEl) packEl.textContent = `${item.pack_size} · ${item.currency}${item.price}`;
        if (titleEl) titleEl.textContent = item.name;
        if (descEl) descEl.textContent = item.tagline;
        if (linkEl) linkEl.href = `/products/${item.slug}`;
        if (bulletsEl && Array.isArray(item.benefits)) {
          bulletsEl.innerHTML = item.benefits
            .map((b) => `<li><span aria-hidden="true">→</span> ${b.title}</li>`)
            .join("");
        }
      }

      if (prevBtn) {
        prevBtn.addEventListener("click", () => {
          currentIndex = (currentIndex - 1 + products.length) % products.length;
          renderSlide(currentIndex);
        });
      }
      if (nextBtn) {
        nextBtn.addEventListener("click", () => {
          currentIndex = (currentIndex + 1) % products.length;
          renderSlide(currentIndex);
        });
      }
    }
  }
});
