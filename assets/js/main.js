/* ------------------------------------------------------------------
   Site configuration — edit these values to update the whole site.
   Leave github / linkedin empty to show "Link coming soon".
------------------------------------------------------------------- */
const PROFILE = {
  email: ["chrieoenga", "gmail.com"],   // kept split so the address isn't plain text in the page source
  github: "https://github.com/chrieoenga-ship-it",    // filled in automatically by the GitHub Pages workflow, or set by hand
  linkedin: "https://www.linkedin.com/in/chrie-papi-875735452",  // set the LINKEDIN_URL repository variable, or set by hand
  qaRepo: ""     // filled in automatically by the GitHub Pages workflow
};

{
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* nav: scrolled state + mobile menu */
  const nav = document.querySelector(".nav");
  const menuBtn = document.querySelector(".menu-btn");
  if (nav) {
    const onScroll = () => nav.classList.toggle("scrolled", window.scrollY > 8);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
  }
  if (menuBtn && nav) {
    menuBtn.addEventListener("click", () => {
      const open = nav.classList.toggle("open");
      menuBtn.setAttribute("aria-expanded", String(open));
    });
    nav.querySelectorAll(".nav-links a").forEach(a =>
      a.addEventListener("click", () => {
        nav.classList.remove("open");
        menuBtn.setAttribute("aria-expanded", "false");
      })
    );
  }

  /* scroll reveal */
  const revealEls = document.querySelectorAll(".reveal, .steps");
  if ("IntersectionObserver" in window && !reduce) {
    const revealObs = new IntersectionObserver(entries => {
      entries.forEach(e => {
        if (e.isIntersecting) { e.target.classList.add("in"); revealObs.unobserve(e.target); }
      });
    }, { threshold: 0.12, rootMargin: "0px 0px -40px 0px" });
    revealEls.forEach(el => revealObs.observe(el));
  } else {
    revealEls.forEach(el => el.classList.add("in"));
  }

  /* active section link in nav (homepage) */
  const navLinks = [...document.querySelectorAll('.nav-links a[href^="#"], .nav-links a[href*="index.html#"]')];
  const sections = navLinks
    .map(a => document.getElementById((a.getAttribute("href").split("#")[1] || "")))
    .filter(Boolean);
  if (sections.length && "IntersectionObserver" in window) {
    const secObs = new IntersectionObserver(entries => {
      entries.forEach(e => {
        if (!e.isIntersecting) return;
        navLinks.forEach(a => a.classList.toggle("active", a.getAttribute("href").endsWith("#" + e.target.id)));
      });
    }, { rootMargin: "-45% 0px -50% 0px" });
    sections.forEach(s => secObs.observe(s));
  }

  /* hero console: typed system check */
  const consoleBody = document.getElementById("console-body");
  if (consoleBody) {
    const lines = [
      ["run", "profile.check --all", ""],
      ["›", "education", "CS · Paris-Saclay"],
      ["›", "software_testing", "pass"],
      ["›", "python + sql", "pass"],
      ["›", "data_validation", "pass"],
      ["›", "workflow_automation", "pass"],
      ["›", "ai_model_evaluation", "pass"],
      ["›", "troubleshooting", "pass"],
      ["›", "availability", "US hours"],
    ];
    const esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
    const row = ([p, k, r]) =>
      `<div class="ln"><span class="p">${esc(p)}</span><span class="${p === "run" ? "k" : "d"}">${esc(k)}</span>${r ? `<span class="ok">${esc(r)}</span>` : ""}</div>`;
    const finalLine = `<div class="ln"><span class="p">$</span><span class="k">status: ready to contribute</span><span class="cursor" aria-hidden="true"></span></div>`;
    if (reduce) {
      consoleBody.innerHTML = lines.map(row).join("") + finalLine;
    } else {
      let i = 0;
      consoleBody.innerHTML = "";
      const tick = () => {
        if (i < lines.length) {
          consoleBody.insertAdjacentHTML("beforeend", row(lines[i++]));
          setTimeout(tick, i === 1 ? 520 : 260);
        } else {
          consoleBody.insertAdjacentHTML("beforeend", finalLine);
        }
      };
      setTimeout(tick, 450);
    }
  }

  /* project filters */
  const filters = document.querySelectorAll(".filter");
  const cards = document.querySelectorAll(".proj");
  filters.forEach(btn =>
    btn.addEventListener("click", () => {
      const f = btn.dataset.filter;
      filters.forEach(b => b.setAttribute("aria-pressed", String(b === btn)));
      cards.forEach(c => {
        const show = f === "all" || (c.dataset.cat || "").split(" ").includes(f);
        c.classList.toggle("hide", !show);
      });
    })
  );

  /* project card spotlight follows the cursor */
  cards.forEach(card =>
    card.addEventListener("pointermove", e => {
      const r = card.getBoundingClientRect();
      card.style.setProperty("--mx", `${e.clientX - r.left}px`);
      card.style.setProperty("--my", `${e.clientY - r.top}px`);
    })
  );

  /* profile links (GitHub / LinkedIn placeholders) */
  document.querySelectorAll("[data-profile-row]").forEach(row => {
    if (PROFILE[row.dataset.profileRow]) row.hidden = false;   // rows stay hidden until a link is configured
  });
  document.querySelectorAll("[data-profile]").forEach(el => {
    const url = PROFILE[el.dataset.profile];
    if (url) {
      const a = document.createElement("a");
      a.href = url; a.target = "_blank"; a.rel = "noopener";
      a.textContent = url.replace(/^https?:\/\/(www\.)?/, "");
      el.replaceChildren(a);
    } else {
      el.textContent = "";
    }
  });

  /* QA repository link on the case study (shown once configured) */
  if (PROFILE.qaRepo) {
    document.querySelectorAll("[data-repo-link]").forEach(el => { el.hidden = false; const a = el.querySelector("a"); if (a) a.href = PROFILE.qaRepo; });
    document.querySelectorAll("[data-repo-note]").forEach(el => el.hidden = true);
  }

  /* email: assembled in the browser so it isn't plain text in the HTML */
  const EMAIL = PROFILE.email.join("@");
  document.querySelectorAll(".js-email").forEach(el => {
    const addr = el.dataset.u + "@" + el.dataset.d;
    if (el.hasAttribute("data-link")) {
      const a = document.createElement("a"); a.href = "mailto:" + addr; a.textContent = addr; el.replaceChildren(a);
    } else el.textContent = addr;
  });

  /* copy email */
  document.querySelectorAll("[data-copy], [data-copy-email]").forEach(btn =>
    btn.addEventListener("click", async () => {
      const text = btn.dataset.copy || EMAIL;
      try {
        await navigator.clipboard.writeText(text);
        btn.textContent = "Copied";
      } catch {
        btn.textContent = "Select and copy";
      }
      btn.classList.add("done");
      setTimeout(() => { btn.textContent = "Copy"; btn.classList.remove("done"); }, 1800);
    })
  );

  /* case study table of contents */
  const tocLinks = [...document.querySelectorAll(".toc a")];
  const tocSecs = tocLinks.map(a => document.querySelector(a.getAttribute("href"))).filter(Boolean);
  if (tocSecs.length && "IntersectionObserver" in window) {
    const tocObs = new IntersectionObserver(entries => {
      entries.forEach(e => {
        if (e.isIntersecting) tocLinks.forEach(a => a.classList.toggle("active", a.getAttribute("href") === "#" + e.target.id));
      });
    }, { rootMargin: "-30% 0px -60% 0px" });
    tocSecs.forEach(s => tocObs.observe(s));
  }

  /* footer year */
  document.querySelectorAll("[data-year]").forEach(el => (el.textContent = new Date().getFullYear()));
}
