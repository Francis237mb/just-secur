/* ==========================================================================
   JUST SECUR — Interactions Frontend (Glassmorphism, Mode sombre, 3D, Lightbox, Devis)
   ========================================================================== */

document.addEventListener("DOMContentLoaded", function () {
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const finePointer = window.matchMedia("(hover: hover) and (pointer: fine)").matches;

  // 1. Initialisation des icônes Lucide
  if (window.lucide && typeof window.lucide.createIcons === "function") {
    window.lucide.createIcons();
  }

  // 2. Bascule Mode Sombre / Clair
  const themeToggle = document.querySelector("[data-theme-toggle]");
  const syncThemeButton = () => {
    if (!themeToggle) return;
    const isDark = document.documentElement.getAttribute("data-theme") === "dark";
    themeToggle.setAttribute("aria-pressed", String(isDark));
  };
  syncThemeButton();
  if (themeToggle) {
    themeToggle.addEventListener("click", () => {
      const isDark = document.documentElement.getAttribute("data-theme") === "dark";
      const nextTheme = isDark ? "light" : "dark";
      if (nextTheme === "dark") {
        document.documentElement.setAttribute("data-theme", "dark");
      } else {
        document.documentElement.removeAttribute("data-theme");
      }
      try {
        localStorage.setItem("justsecur-theme", nextTheme);
      } catch (e) {}
      syncThemeButton();
    });
  }

  // 3. Navbar flottante : compacité & opacité au scroll
  const headerWrap = document.querySelector("[data-site-header]");
  if (headerWrap) {
    const onScroll = () => {
      headerWrap.classList.toggle("is-scrolled", window.scrollY > 18);
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
  }

  // 4. Menu mobile accessible
  const menuBtn = document.querySelector("[data-mobile-menu-toggle]");
  const mobileDrawer = document.querySelector("[data-mobile-drawer]");
  if (menuBtn && mobileDrawer) {
    menuBtn.addEventListener("click", () => {
      const expanded = menuBtn.getAttribute("aria-expanded") === "true";
      menuBtn.setAttribute("aria-expanded", String(!expanded));
      mobileDrawer.classList.toggle("is-open", !expanded);
    });
  }

  // 5. Apparitions au scroll échelonnées (respect prefers-reduced-motion)
  const revealEls = document.querySelectorAll("[data-reveal]");
  revealEls.forEach((el, idx) => {
    if (!el.style.getPropertyValue("--reveal-delay")) {
      el.style.setProperty("--reveal-delay", `${(idx % 6) * 55}ms`);
    }
  });

  if (reduceMotion || !("IntersectionObserver" in window)) {
    revealEls.forEach((el) => el.classList.add("is-visible"));
  } else {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.08 }
    );
    revealEls.forEach((el) => observer.observe(el));
  }

  // 6. Compteurs animés (uniquement si des chiffres clés sont publiés)
  const counterEls = document.querySelectorAll("[data-counter]");
  if (counterEls.length && !reduceMotion && "IntersectionObserver" in window) {
    const animateCounter = (el) => {
      const raw = (el.getAttribute("data-counter") || "").trim();
      const match = raw.match(/^([^\d]*)(\d+)(.*)$/);
      if (!match) return;
      const [, prefix, numStr, suffix] = match;
      const target = parseInt(numStr, 10);
      if (isNaN(target) || target <= 1) return;
      const duration = 900;
      const start = performance.now();
      const tick = (now) => {
        const progress = Math.min(1, (now - start) / duration);
        const eased = 1 - Math.pow(1 - progress, 3);
        const current = Math.round(eased * target);
        el.textContent = `${prefix}${current}${suffix}`;
        if (progress < 1) requestAnimationFrame(tick);
        else el.textContent = raw;
      };
      requestAnimationFrame(tick);
    };

    const counterObserver = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            animateCounter(entry.target);
            counterObserver.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.35 }
    );
    counterEls.forEach((el) => counterObserver.observe(el));
  }

  // 7. Halo lumineux & inclinaison 3D discrète des cartes au survol (desktop uniquement)
  if (finePointer && !reduceMotion) {
    document.querySelectorAll(".card").forEach((card) => {
      const allowTilt = card.hasAttribute("data-tilt-card");
      card.addEventListener("mousemove", (e) => {
        const rect = card.getBoundingClientRect();
        const x = e.clientX - rect.left;
        const y = e.clientY - rect.top;
        card.style.setProperty("--mx", `${x}px`);
        card.style.setProperty("--my", `${y}px`);
        if (allowTilt) {
          const rx = ((y / rect.height) - 0.5) * -4.5;
          const ry = ((x / rect.width) - 0.5) * 4.5;
          card.style.transform = `perspective(900px) rotateX(${rx.toFixed(2)}deg) rotateY(${ry.toFixed(2)}deg) translateY(-3px)`;
        }
      });
      card.addEventListener("mouseleave", () => {
        if (allowTilt) {
          card.style.transform = "";
        }
      });
    });

    // 8. Curseur personnalisé discret sur ordinateur
    const cursor = document.querySelector("[data-custom-cursor]");
    if (cursor) {
      let cx = -100, cy = -100;
      let tx = -100, ty = -100;
      let rafId = null;

      const renderCursor = () => {
        cx += (tx - cx) * 0.25;
        cy += (ty - cy) * 0.25;
        const offset = cursor.classList.contains("is-hover") ? 18 : 12;
        cursor.style.transform = `translate3d(${(cx - offset).toFixed(1)}px, ${(cy - offset).toFixed(1)}px, 0)`;
        if (Math.abs(tx - cx) > 0.2 || Math.abs(ty - cy) > 0.2) {
          rafId = requestAnimationFrame(renderCursor);
        } else {
          rafId = null;
        }
      };

      document.addEventListener("mousemove", (e) => {
        tx = e.clientX;
        ty = e.clientY;
        cursor.classList.add("is-active");
        if (!rafId) rafId = requestAnimationFrame(renderCursor);
      }, { passive: true });

      document.addEventListener("mouseleave", () => cursor.classList.remove("is-active"));

      document.querySelectorAll("a, button, .card[data-tilt-card]").forEach((el) => {
        el.addEventListener("mouseenter", () => cursor.classList.add("is-hover"));
        el.addEventListener("mouseleave", () => cursor.classList.remove("is-hover"));
      });
    }
  }

  // 9. Accordéons FAQ accessibles
  document.querySelectorAll("[data-faq-trigger]").forEach((trigger) => {
    trigger.addEventListener("click", () => {
      const expanded = trigger.getAttribute("aria-expanded") === "true";
      const panelId = trigger.getAttribute("aria-controls");
      const panel = panelId ? document.getElementById(panelId) : null;
      trigger.setAttribute("aria-expanded", String(!expanded));
      if (panel) {
        panel.hidden = expanded;
      }
    });
  });

  // 10. Visionneuse Lightbox pour les galeries de réalisations
  const lightbox = document.querySelector("[data-lightbox]");
  const thumbBtns = Array.from(document.querySelectorAll("[data-gallery-index]"));
  if (lightbox && thumbBtns.length) {
    const lbImg = lightbox.querySelector("[data-lightbox-img]");
    const lbCaption = lightbox.querySelector("[data-lightbox-caption]");
    const btnClose = lightbox.querySelector("[data-lightbox-close]");
    const btnPrev = lightbox.querySelector("[data-lightbox-prev]");
    const btnNext = lightbox.querySelector("[data-lightbox-next]");
    let currentIndex = 0;

    const showImage = (idx) => {
      currentIndex = (idx + thumbBtns.length) % thumbBtns.length;
      const btn = thumbBtns[currentIndex];
      lbImg.src = btn.getAttribute("data-gallery-src") || "";
      lbImg.alt = btn.getAttribute("data-gallery-caption") || "";
      const cap = btn.getAttribute("data-gallery-caption") || "";
      lbCaption.textContent = `${cap} (${currentIndex + 1} / ${thumbBtns.length})`;
      lightbox.hidden = false;
      document.body.style.overflow = "hidden";
    };

    const closeLightbox = () => {
      lightbox.hidden = true;
      document.body.style.overflow = "";
    };

    thumbBtns.forEach((btn, idx) => {
      btn.addEventListener("click", () => showImage(idx));
    });

    if (btnClose) btnClose.addEventListener("click", closeLightbox);
    if (btnPrev) btnPrev.addEventListener("click", () => showImage(currentIndex - 1));
    if (btnNext) btnNext.addEventListener("click", () => showImage(currentIndex + 1));

    lightbox.addEventListener("click", (e) => {
      if (e.target === lightbox) closeLightbox();
    });

    document.addEventListener("keydown", (e) => {
      if (lightbox.hidden) return;
      if (e.key === "Escape") closeLightbox();
      if (e.key === "ArrowLeft") showImage(currentIndex - 1);
      if (e.key === "ArrowRight") showImage(currentIndex + 1);
    });
  }

  // 11. Formulaire de demande de devis multi-étapes
  const wizard = document.querySelector("[data-quote-wizard]");
  if (wizard) {
    const panels = Array.from(wizard.querySelectorAll("[data-wizard-panel]"));
    const tabs = Array.from(wizard.querySelectorAll("[data-wizard-tab]"));
    let activeStep = 0;

    panels.forEach((panel, idx) => {
      if (panel.querySelector(".form-error")) {
        activeStep = idx;
      }
    });

    const renderStep = (stepIdx) => {
      activeStep = Math.max(0, Math.min(stepIdx, panels.length - 1));
      panels.forEach((p, idx) => {
        p.hidden = idx !== activeStep;
      });
      tabs.forEach((t, idx) => {
        t.classList.toggle("is-active", idx === activeStep);
        t.classList.toggle("is-done", idx < activeStep);
      });
    };

    const validateCurrentStep = () => {
      const panel = panels[activeStep];
      const fields = Array.from(panel.querySelectorAll("input, select, textarea"));
      for (const field of fields) {
        if (!field.checkValidity()) {
          field.reportValidity();
          return false;
        }
      }
      return true;
    };

    wizard.querySelectorAll("[data-wizard-next]").forEach((btn) => {
      btn.addEventListener("click", () => {
        if (validateCurrentStep()) {
          renderStep(activeStep + 1);
          wizard.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "start" });
        }
      });
    });

    wizard.querySelectorAll("[data-wizard-prev]").forEach((btn) => {
      btn.addEventListener("click", () => renderStep(activeStep - 1));
    });

    renderStep(activeStep);
  }
});
