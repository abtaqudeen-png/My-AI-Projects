
(function () {
  "use strict";

  const S = window.SITE;

  if (!S) {
    console.error("SITE content is missing. Check js/content.js");
    return;
  }

  const $ = (id) => document.getElementById(id);

  const esc = (value) =>
    String(value ?? "").replace(/[&<>"']/g, (char) => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;"
    }[char]));

  const reducedMotion = window.matchMedia(
    "(prefers-reduced-motion: reduce)"
  ).matches;

  const finePointer = window.matchMedia(
    "(hover: hover) and (pointer: fine)"
  ).matches;

  /* =================================
     THEME
  ================================= */

  let theme = "light";

  try {
    const savedTheme = localStorage.getItem("theme");
    if (savedTheme === "light" || savedTheme === "dark") {
      theme = savedTheme;
    }
  } catch (e) {}

  function applyTheme(value) {
    theme = value;

    document.documentElement.dataset.theme = theme;

    const button = $("themeBtn");

    if (button) {
      button.textContent = theme === "dark" ? "☀" : "☾";

      button.setAttribute(
        "aria-label",
        theme === "dark"
          ? "Switch to light mode"
          : "Switch to dark mode"
      );

      button.title = theme === "dark" ? "Light mode" : "Dark mode";
    }

    try {
      localStorage.setItem("theme", theme);
    } catch (e) {}
  }

  applyTheme(theme);

  $("themeBtn")?.addEventListener("click", () => {
    applyTheme(theme === "light" ? "dark" : "light");
  });


  /* =================================
     SCROLL REVEAL
  ================================= */

  let revealObserver = null;

  function setupReveal() {
    if (revealObserver) {
      revealObserver.disconnect();
    }

    const items = document.querySelectorAll("main > section");

    if (!("IntersectionObserver" in window) || reducedMotion) {
      items.forEach((item) => {
        item.classList.remove("reveal");
        item.classList.add("visible");
      });
      return;
    }

    revealObserver = new IntersectionObserver(
      (entries, observer) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("visible");
            observer.unobserve(entry.target);
          }
        });
      },
      {
        threshold: 0.12,
        rootMargin: "0px 0px -35px 0px"
      }
    );

    items.forEach((item) => {
      item.classList.add("reveal");
      revealObserver.observe(item);
    });
  }


  /* =================================
     SKILL ANIMATIONS
  ================================= */

  let skillsObserver = null;

  function setupSkills() {
    if (skillsObserver) {
      skillsObserver.disconnect();
    }

    const groups = document.querySelectorAll(".skill-group");

    if (!("IntersectionObserver" in window) || reducedMotion) {
      groups.forEach((group) => group.classList.add("visible"));
      return;
    }

    skillsObserver = new IntersectionObserver(
      (entries, observer) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("visible");
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.2 }
    );

    groups.forEach((group) => {
      skillsObserver.observe(group);
    });
  }


  /* =================================
     LANGUAGE AND CONTENT
  ================================= */

  function render(lang) {
    const t = S[lang];

    if (!t) return;

    document.documentElement.lang = lang;
    document.documentElement.dir = t.dir;

    if ($("langBtn")) {
      $("langBtn").textContent = t.switchTo;
    }

    if ($("nav")) {
      $("nav").innerHTML = Object.keys(t.nav)
        .map((key) => `
          <a href="#${esc(key)}">${esc(t.nav[key])}</a>
        `)
        .join("");
    }

    const textFields = {
      heroHello: t.hello,
      heroName: t.name,
      heroRole: t.role,
      heroLead: t.lead,
      ctaWork: t.ctaWork,
      ctaCv: t.ctaCv,
      initials: S.initials,
      aboutTitle: t.about.title,
      skillsTitle: t.skills.title,
      projectsTitle: t.projects.title,
      expTitle: t.experience.title,
      contactTitle: t.contact.title,
      contactText: t.contact.text,
      footer: t.footer
    };

    Object.entries(textFields).forEach(([id, value]) => {
      const element = $(id);
      if (element) element.textContent = value ?? "";
    });


    /* JSON CARD */

    if ($("jsonCard")) {
      const j = t.json;
      const q = (value) => `<i>"${esc(value)}"</i>`;

      $("jsonCard").innerHTML =
`{
  <b>"location"</b>: ${q(j.location)},
  <b>"focus"</b>: [${j.focus.map(q).join(", ")}],
  <b>"languages"</b>: [${j.languages.map(q).join(", ")}],
  <b>"open_to"</b>: ${q(j.open_to)}
}`;
    }


    /* ABOUT */

    if ($("aboutBody")) {
      $("aboutBody").innerHTML = t.about.paragraphs
        .map((paragraph) => `<p>${esc(paragraph)}</p>`)
        .join("");
    }


    /* SKILLS */

    if ($("skillsGrid")) {
      $("skillsGrid").innerHTML = t.skills.groups
        .map((group) => `
          <div class="skill-group">
            <h3>${esc(group.name)}</h3>

            <div class="skill-line">
              <span class="skill-line-fill"></span>
            </div>

            <div class="chips">
              ${group.items
                .map((item) => `<span class="chip">${esc(item)}</span>`)
                .join("")}
            </div>
          </div>
        `)
        .join("");
    }


    
/* PROJECTS */

if ($("projectsGrid")) {
  $("projectsGrid").innerHTML = t.projects.items
    .map((project) => {
      const shot = project.image
        ? `<img src="${esc(project.image)}"
               alt="${esc(project.title)}"
               loading="lazy">`
        : `<span>assets/projects/</span>`;

      const more = project.link
        ? `<a class="more"
              href="${esc(project.link)}"
              target="_blank"
              rel="noopener noreferrer">
              ${esc(t.projects.more)}
           </a>`
        : "";

      const dashboard = project.dashboard
        ? `<a class="dashboard-link"
              href="${esc(project.dashboard)}"
              target="_blank"
              rel="noopener noreferrer">
              ${esc(t.projects.dashboard)}
              <span aria-hidden="true">↗</span>
           </a>`
        : "";

      return `
        <article class="project">
          <div class="shot">${shot}</div>

          <div class="project-body">
            <h3>${esc(project.title)}</h3>

            <p>${esc(project.desc)}</p>

            <div class="chips">
              ${project.tags
                .map((tag) => `<span class="chip">${esc(tag)}</span>`)
                .join("")}
            </div>

            <div class="project-actions">
              ${more}
              ${dashboard}
            </div>
          </div>
        </article>
      `;
    })
    .join("");
}


    /* EXPERIENCE */

    if ($("timeline")) {
      $("timeline").innerHTML = t.experience.items
        .map((item) => `
          <li>
            <h3>${esc(item.title)}</h3>

            <div class="meta">
              ${esc(item.org)} | ${esc(item.period)}
            </div>

            ${item.text ? `<p>${esc(item.text)}</p>` : ""}
          </li>
        `)
        .join("");
    }


/* CONTACT */

if ($("contactLinks")) {
  const contactIcons = {
    email: `<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="3"/><path d="m4 7 8 7 8-7"/></svg>`,

    github: `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 .9a11.1 11.1 0 0 0-3.51 21.63c.55.1.76-.24.76-.54v-2.1c-3.1.67-3.76-1.32-3.76-1.32-.5-1.28-1.23-1.62-1.23-1.62-1.01-.69.08-.68.08-.68 1.12.08 1.71 1.15 1.71 1.15.99 1.7 2.6 1.21 3.23.92.1-.72.39-1.21.7-1.49-2.48-.28-5.09-1.24-5.09-5.51 0-1.22.44-2.21 1.15-2.99-.12-.28-.5-1.42.11-2.95 0 0 .94-.3 3.05 1.14a10.6 10.6 0 0 1 5.55 0c2.12-1.44 3.05-1.14 3.05-1.14.61 1.53.23 2.67.12 2.95.71.78 1.14 1.77 1.14 2.99 0 4.28-2.61 5.23-5.1 5.5.4.35.75 1.02.75 2.06v3.09c0 .3.2.65.76.54A11.1 11.1 0 0 0 12 .9Z"/></svg>`,

    whatsapp: `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20.5 11.7a8.5 8.5 0 0 1-12.6 7.4L3 20.5l1.4-4.7a8.5 8.5 0 1 1 16.1-4.1Z"/><path d="M8.5 8.1c.3-.6.6-.6.9-.6h.5c.2 0 .4.1.5.4l.8 1.8c.1.2.1.4-.1.6l-.6.7c-.2.2-.2.4-.1.6.5.9 1.2 1.6 2.1 2.1.2.1.4.1.6-.1l.7-.8c.2-.2.4-.2.6-.1l1.8.9c.2.1.3.3.3.5 0 .3-.2 1.1-.7 1.5-.5.4-1.1.6-1.8.5-1-.1-2.4-.7-3.8-2-1.2-1.1-2-2.5-2.2-3.5-.2-1 .1-1.8.5-2.5Z"/></svg>`
  };

  $("contactLinks").innerHTML = S.links
    .filter((link) => link.href)
    .map((link) => `
      <a class="btn contact-btn contact-${esc(link.key)}"
         href="${esc(link.href)}"
         ${link.key === "email" ? "" : 'target="_blank" rel="noopener noreferrer"'}>
        <span class="contact-icon">
          ${contactIcons[link.key] || ""}
        </span>
        <span class="contact-label">
          ${esc(t.contact.labels[link.key] || link.key)}
        </span>
        <span class="contact-arrow" aria-hidden="true">↗</span>
      </a>
    `)
    .join("");
}


    /* REFRESH ANIMATIONS AFTER RENDER */

    setupReveal();
    setupSkills();

    try {
      localStorage.setItem("lang", lang);
    } catch (e) {}

  }


  /* INITIAL LANGUAGE */

  let lang = "ar";

  try {
    lang = localStorage.getItem("lang") || "ar";
  } catch (e) {}

  if (!S[lang]) lang = "ar";

  render(lang);

  $("langBtn")?.addEventListener("click", () => {
    lang = lang === "ar" ? "en" : "ar";
    render(lang);
  });


  /* =================================
     BACK TO TOP
  ================================= */

  let backToTop = $(".back-to-top");

  if (!backToTop) {
    backToTop = document.createElement("button");

    backToTop.className = "back-to-top";
    backToTop.type = "button";
    backToTop.innerHTML = "↑";

    backToTop.setAttribute(
      "aria-label",
      "العودة إلى أعلى الصفحة"
    );

    document.body.appendChild(backToTop);
  }

  window.addEventListener(
    "scroll",
    () => {
      backToTop.classList.toggle(
        "show",
        window.scrollY > 400
      );
    },
    { passive: true }
  );

  backToTop.addEventListener("click", () => {
    window.scrollTo({
      top: 0,
      behavior: reducedMotion ? "auto" : "smooth"
    });
  });


  /* =================================
     SCROLL PROGRESS
  ================================= */

  if (!$("scrollProgress")) {
    const progressBar = document.createElement("div");

    progressBar.id = "scrollProgress";
    document.body.appendChild(progressBar);

    let ticking = false;

    function updateProgress() {
      const scrollable =
        document.documentElement.scrollHeight - window.innerHeight;

      const progress = scrollable > 0
        ? (window.scrollY / scrollable) * 100
        : 0;

      progressBar.style.width =
        `${Math.min(progress, 100)}%`;

      ticking = false;
    }

    window.addEventListener(
      "scroll",
      () => {
        if (!ticking) {
          requestAnimationFrame(updateProgress);
          ticking = true;
        }
      },
      { passive: true }
    );

    window.addEventListener("resize", updateProgress);

    updateProgress();
  }


  /* =================================
     PROJECT 3D INTERACTION
  ================================= */

  const projectsGrid = $("projectsGrid");

  if (
    projectsGrid &&
    finePointer &&
    !reducedMotion
  ) {
    let activeCard = null;

    function resetCard(card) {
  card.style.setProperty("--rotate-x", "0deg");
  card.style.setProperty("--rotate-y", "0deg");

  card.style.setProperty("--magnetic-x", "0px");
  card.style.setProperty("--magnetic-y", "0px");
}

    projectsGrid.addEventListener("pointermove", (event) => {
      const card = event.target.closest(".project");

      if (!card) return;

      if (activeCard && activeCard !== card) {
        resetCard(activeCard);
      }

      activeCard = card;

      const rect = card.getBoundingClientRect();

      if (!rect.width || !rect.height) return;

      const x = (event.clientX - rect.left) / rect.width - 0.5;
      const y = (event.clientY - rect.top) / rect.height - 0.5;

      card.style.setProperty("--rotate-y", `${x * 24}deg`);
      card.style.setProperty("--rotate-x", `${-y * 24}deg`);

      card.style.setProperty("--magnetic-x", `${x * 5}px`);
      card.style.setProperty("--magnetic-y", `${y * 5}px`);

      card.style.setProperty("--light-x", `${(x + 0.5) * 100}%`);
      card.style.setProperty("--light-y", `${(y + 0.5) * 100}%`);

      card.style.setProperty(
        "--cursor-x",
        `${event.clientX - rect.left}px`
      );

      card.style.setProperty(
        "--cursor-y",
        `${event.clientY - rect.top}px`
      );
    });

    projectsGrid.addEventListener("pointerleave", () => {
      if (activeCard) {
        resetCard(activeCard);
        activeCard = null;
      }
    });
  }


  /* =================================
     CYBER CUSTOM CURSOR
  ================================= */

  if (finePointer && !reducedMotion) {
    const dot = document.createElement("div");
    const ring = document.createElement("div");

    dot.id = "cursor-dot";
    ring.id = "cursor-ring";

    document.body.append(dot, ring);

    document.documentElement.classList.add("custom-cursor");

    let mouseX = -100;
    let mouseY = -100;

    let ringX = -100;
    let ringY = -100;

    let animationId = null;

    document.addEventListener("pointermove", (event) => {
      if (event.pointerType !== "mouse") return;

      mouseX = event.clientX;
      mouseY = event.clientY;

      dot.style.left = `${mouseX}px`;
      dot.style.top = `${mouseY}px`;

      if (!animationId) {
        animateRing();
      }
    });

    function animateRing() {
      ringX += (mouseX - ringX) * 0.18;
      ringY += (mouseY - ringY) * 0.18;

      ring.style.left = `${ringX}px`;
      ring.style.top = `${ringY}px`;

      if (
        Math.abs(mouseX - ringX) > 0.1 ||
        Math.abs(mouseY - ringY) > 0.1
      ) {
        animationId = requestAnimationFrame(animateRing);
      } else {
        animationId = null;
      }
    }

    document.addEventListener("pointerover", (event) => {
      if (event.pointerType !== "mouse") return;

      const target = event.target.closest(
        "a, button, .project, .skill-group"
      );

      document.documentElement.classList.toggle(
        "cursor-hover",
        Boolean(target)
      );
    });

    document.addEventListener("pointerdown", () => {
      document.documentElement.classList.add("cursor-click");
    });

    document.addEventListener("pointerup", () => {
      document.documentElement.classList.remove("cursor-click");
    });

    document.addEventListener("pointerleave", () => {
      document.documentElement.classList.remove("cursor-hover");
      document.documentElement.classList.remove("cursor-click");
    });
  }

})();
