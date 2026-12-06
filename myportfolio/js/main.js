
(function () {
  const S = window.SITE;
  const $ = (id) => document.getElementById(id);

  const esc = (s) =>
    String(s).replace(/[&<>"]/g, (c) => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;"
    }[c]));

  /* Theme */

  let theme = "light";

  try {
    theme = localStorage.getItem("theme") || "light";
  } catch (e) {}

  function applyTheme(value) {
    theme = value;

    document.documentElement.dataset.theme = theme;

    $("themeBtn").textContent = theme === "dark" ? "☀" : "☾";

    $("themeBtn").setAttribute(
      "aria-label",
      theme === "dark" ? "Switch to light mode" : "Switch to dark mode"
    );

    $("themeBtn").title =
      theme === "dark" ? "Light mode" : "Dark mode";

    try {
      localStorage.setItem("theme", theme);
    } catch (e) {}
  }

  applyTheme(theme);

  $("themeBtn").addEventListener("click", () => {
    applyTheme(theme === "light" ? "dark" : "light");
  });

  /* Language and content */

  function render(lang) {
    const t = S[lang];

    if (!t) return;

    document.documentElement.lang = lang;
    document.documentElement.dir = t.dir;

    $("langBtn").textContent = t.switchTo;

    $("nav").innerHTML = Object.keys(t.nav)
      .map((k) => `<a href="#${k}">${esc(t.nav[k])}</a>`)
      .join("");

    $("heroHello").textContent = t.hello;
    $("heroName").textContent = t.name;
    $("heroRole").textContent = t.role;
    $("heroLead").textContent = t.lead;

    $("ctaWork").textContent = t.ctaWork;
    $("ctaCv").textContent = t.ctaCv;

    $("initials").textContent = S.initials;

    const j = t.json;
    const q = (v) => `<i>"${esc(v)}"</i>`;

    $("jsonCard").innerHTML =
`{
  <b>"location"</b>: ${q(j.location)},
  <b>"focus"</b>: [${j.focus.map(q).join(", ")}],
  <b>"languages"</b>: [${j.languages.map(q).join(", ")}],
  <b>"open_to"</b>: ${q(j.open_to)}
}`;

    /* About */

    $("aboutTitle").textContent = t.about.title;

    $("aboutBody").innerHTML = t.about.paragraphs
      .map((p) => `<p>${esc(p)}</p>`)
      .join("");

    /* Skills */

    $("skillsTitle").textContent = t.skills.title;

    $("skillsGrid").innerHTML = t.skills.groups
  .map((g) => `
    <div class="skill-group">
      <h3>${esc(g.name)}</h3>

      <div class="skill-line">
        <span class="skill-line-fill"></span>
      </div>

      <div class="chips">
        ${g.items.map((i) => `<span class="chip">${esc(i)}</span>`).join("")}
      </div>
    </div>
  `)
  .join("");

document.dispatchEvent(new Event("skills:rendered"));

    /* Projects */

    $("projectsTitle").textContent = t.projects.title;

    $("projectsGrid").innerHTML = t.projects.items
      .map((p) => {
        const shot = p.image
          ? `<img src="${esc(p.image)}" alt="${esc(p.title)}">`
          : `<span>assets/projects/</span>`;

        const more = p.link
          ? `<a class="more" href="${esc(p.link)}" target="_blank" rel="noopener">${esc(t.projects.more)}</a>`
          : "";

        return `
          <article class="project">
            <div class="shot">${shot}</div>
            <div class="project-body">
              <h3>${esc(p.title)}</h3>
              <p>${esc(p.desc)}</p>
              <div class="chips">
                ${p.tags.map((x) => `<span class="chip">${esc(x)}</span>`).join("")}
              </div>
              ${more}
            </div>
          </article>
        `;
      })
      .join("");

    /* Experience */

    $("expTitle").textContent = t.experience.title;

    $("timeline").innerHTML = t.experience.items
      .map((e) => `
        <li>
          <h3>${esc(e.title)}</h3>
          <div class="meta">${esc(e.org)} | ${esc(e.period)}</div>
          ${e.text ? `<p>${esc(e.text)}</p>` : ""}
        </li>
      `)
      .join("");

    /* Contact */

    $("contactTitle").textContent = t.contact.title;
    $("contactText").textContent = t.contact.text;

    $("contactLinks").innerHTML = S.links
      .filter((l) => l.href)
      .map((l) => `
        <a class="btn" href="${esc(l.href)}" target="_blank" rel="noopener">
          ${esc(t.contact.labels[l.key] || l.key)}
        </a>
      `)
      .join("");

    $("footer").textContent = t.footer;

    document.title = t.name;

    try {
      localStorage.setItem("lang", lang);
    } catch (e) {}
  }

  let lang = "ar";

  try {
    lang = localStorage.getItem("lang") || "ar";
  } catch (e) {}

  if (!S[lang]) lang = "ar";

  render(lang);

  $("langBtn").addEventListener("click", () => {
    lang = lang === "ar" ? "en" : "ar";
    render(lang);
  });

})();


/* =================================
   SCROLL ANIMATIONS & BACK TO TOP
================================= */

// ظهور الأقسام والبطاقات تدريجياً
const revealItems = document.querySelectorAll(
  "main > section, .skill-group, .project"
);

if ("IntersectionObserver" in window) {
  const revealObserver = new IntersectionObserver((entries, observer) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
  entry.target.classList.remove("visible");

  void entry.target.offsetWidth;

  entry.target.classList.add("visible");
} else {
  entry.target.classList.remove("visible");
}
    });
  }, {
    threshold: 0.12
  });

  revealItems.forEach(item => {
    item.classList.add("reveal");
    revealObserver.observe(item);
  });
} else {
  revealItems.forEach(item => item.classList.add("visible"));
}

// إنشاء زر العودة للأعلى
const backToTop = document.createElement("button");

backToTop.className = "back-to-top";
backToTop.type = "button";
backToTop.innerHTML = "↑";
backToTop.setAttribute("aria-label", "العودة إلى أعلى الصفحة");

document.body.appendChild(backToTop);

// إظهار الزر عند التمرير
window.addEventListener("scroll", () => {
  backToTop.classList.toggle("show", window.scrollY > 400);
}, { passive: true });

// العودة إلى الأعلى
backToTop.addEventListener("click", () => {
  window.scrollTo({
    top: 0,
    behavior: "smooth"
  });
});


/* =================================
   3D PROJECT INTERACTION
================================= */

/* ADVANCED MAGNETIC 3D PROJECT INTERACTION */

const projectsGrid = document.getElementById("projectsGrid");

if (
  projectsGrid &&
  window.matchMedia("(hover: hover) and (pointer: fine)").matches &&
  !window.matchMedia("(prefers-reduced-motion: reduce)").matches
) {
  let activeCard = null;

  function resetCard(card) {
    card.style.setProperty("--rotate-x", "0deg");
    card.style.setProperty("--rotate-y", "0deg");
    card.style.setProperty("--magnetic-x", "0px");
    card.style.setProperty("--magnetic-y", "0px");
    card.style.setProperty("--light-x", "50%");
    card.style.setProperty("--light-y", "50%");
  }

  projectsGrid.addEventListener("pointermove", (event) => {
    const card = event.target.closest(".project");
    if (!card) return;

    if (activeCard && activeCard !== card) {
      resetCard(activeCard);
    }

    activeCard = card;

    const rect = card.getBoundingClientRect();

    const x = (event.clientX - rect.left) / rect.width - 0.5;
    const y = (event.clientY - rect.top) / rect.height - 0.5;

    card.style.setProperty("--rotate-y", `${x * 32}deg`);
    card.style.setProperty("--rotate-x", `${-y * 32}deg`);

    card.style.setProperty("--magnetic-x", `${x * 12}px`);
    card.style.setProperty("--magnetic-y", `${y * 12}px`);

    card.style.setProperty("--light-x", `${(x + 0.5) * 100}%`);
    card.style.setProperty("--light-y", `${(y + 0.5) * 100}%`);
  });

  projectsGrid.addEventListener("pointerleave", () => {
    if (activeCard) {
      resetCard(activeCard);
      activeCard = null;
    }
  });
}



/* SCROLL PROGRESS */
(() => {
  const bar = document.createElement("div");
  bar.id = "scrollProgress";
  document.body.appendChild(bar);

  let ticking = false;

  function updateProgress() {
    const scrollable =
      document.documentElement.scrollHeight - window.innerHeight;

    const progress = scrollable > 0
      ? (window.scrollY / scrollable) * 100
      : 0;

    bar.style.width = `${Math.min(progress, 100)}%`;
    ticking = false;
  }

  window.addEventListener("scroll", () => {
    if (!ticking) {
      requestAnimationFrame(updateProgress);
      ticking = true;
    }
  }, { passive: true });

  window.addEventListener("resize", updateProgress);
  updateProgress();
})();


/* PROJECT CURSOR SPOTLIGHT */
(() => {
  const grid = document.getElementById("projectsGrid");
  if (!grid) return;

  if (!window.matchMedia("(hover: hover) and (pointer: fine)").matches) return;

  grid.addEventListener("pointermove", (event) => {
    const card = event.target.closest(".project");
    if (!card) return;

    const rect = card.getBoundingClientRect();

    card.style.setProperty("--cursor-x", `${event.clientX - rect.left}px`);
    card.style.setProperty("--cursor-y", `${event.clientY - rect.top}px`);
  });
})();


/* ANIMATED SKILL LINES */

(() => {
  const observeSkills = () => {
    const groups = document.querySelectorAll(
      ".skill-group:not(.visible)"
    );

    if (!("IntersectionObserver" in window)) {
      groups.forEach(group => group.classList.add("visible"));
      return;
    }

    const observer = new IntersectionObserver((entries) => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          entry.target.classList.add("visible");
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.2 });

    groups.forEach(group => observer.observe(group));
  };

  observeSkills();

  document.addEventListener("skills:rendered", observeSkills);
})();




/* CYBER CUSTOM CURSOR */

(() => {
  const finePointer = window.matchMedia(
    "(hover: hover) and (pointer: fine)"
  ).matches;

  const reducedMotion = window.matchMedia(
    "(prefers-reduced-motion: reduce)"
  ).matches;

  if (!finePointer || reducedMotion) return;

  const dot = document.createElement("div");
  dot.id = "cursor-dot";

  const ring = document.createElement("div");
  ring.id = "cursor-ring";

  document.body.append(dot, ring);
  document.documentElement.classList.add("custom-cursor");

  let mouseX = -100;
  let mouseY = -100;
  let ringX = -100;
  let ringY = -100;
  let animationId;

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
  });
})();

