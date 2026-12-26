// Bewegung der Startseite mit GSAP und ScrollTrigger (vendor/, lokal ausgeliefert).
// Ohne Skript, ohne GSAP oder bei „weniger Bewegung“ bleibt die Seite vollständig lesbar: dann fehlt nur die Klasse „js“.
(() => {
  const root = document.documentElement;
  const { gsap, ScrollTrigger } = window;
  if (!gsap || !ScrollTrigger) return root.classList.remove("js");
  gsap.registerPlugin(ScrollTrigger);
  window.stepsalesMotion = true;

  const all = (sel, el = document) => [...el.querySelectorAll(sel)];
  const one = (sel) => document.querySelector(sel);

  // Zerlegt eine Überschrift in Wörter, damit jedes einzeln hochfahren kann. Der Text bleibt derselbe.
  const splitWords = (el) => {
    const words = [];
    const walk = (node) => {
      for (const n of [...node.childNodes]) {
        if (n.nodeType !== 3) { walk(n); continue; }
        const frag = document.createDocumentFragment();
        for (const part of n.textContent.split(/(\s+)/)) {
          if (!part.trim()) { frag.append(part); continue; }
          const mask = document.createElement("span");
          const word = document.createElement("span");
          mask.className = "w";
          word.textContent = part;
          mask.append(word);
          frag.append(mask);
          words.push(word);
        }
        n.replaceWith(frag);
      }
    };
    walk(el);
    return words;
  };
  const heroWords = splitWords(one(".hero h1"));

  // Schriften und aufgeklappte Fragen ändern die Seitenhöhe: Auslösepunkte neu messen
  document.fonts?.ready.then(() => ScrollTrigger.refresh());
  all("details").forEach((d) => d.addEventListener("toggle", () => ScrollTrigger.refresh()));

  gsap.matchMedia().add(
    { always: "all", motion: "(prefers-reduced-motion: no-preference)", wide: "(min-width: 54rem)", mouse: "(hover: hover) and (pointer: fine)" },
    (ctx) => {
      const { motion, wide, mouse } = ctx.conditions;
      root.classList.toggle("js", motion);
      if (!motion) return;

      const off = new AbortController();
      const on = (el, type, fn) => el.addEventListener(type, fn, { signal: off.signal, passive: type !== "click" });
      const show = { autoAlpha: 1, x: 0, y: 0, scale: 1 };

      // Sprungmarken: weich scrollen (CSS-„smooth“ ist unter .js aus, es stört ScrollTrigger)
      all('a[href^="#"]:not(.skip)').forEach((a) =>
        on(a, "click", (e) => {
          const target = one(a.getAttribute("href"));
          if (!target) return;
          e.preventDefault();
          target.scrollIntoView({ behavior: "smooth" });
          history.pushState(null, "", a.hash);
        }),
      );

      // Fortschritt oben
      gsap.to(".progress", { scaleX: 1, ease: "none", scrollTrigger: { start: 0, end: "max", scrub: 0.3 } });

      // Einstieg: einmal beim Laden
      gsap.set(".hero h1", { autoAlpha: 1 });
      gsap
        .timeline({ defaults: { ease: "power4.out" } })
        .fromTo(".hero .eyebrow", { y: 20, autoAlpha: 0 }, { ...show, duration: 0.7 })
        .fromTo(heroWords, { yPercent: 115 }, { yPercent: 0, duration: 1, stagger: 0.07 }, "-=0.4")
        .fromTo(".hero .lead, .hero .actions", { y: 24, autoAlpha: 0 }, { ...show, duration: 0.8, stagger: 0.1 }, "-=0.6")
        .fromTo(".stage", { x: 60, scale: 0.94, autoAlpha: 0 }, { ...show, duration: 1.2 }, 0.3)
        .fromTo(".facts li, .facts p", { y: 24, autoAlpha: 0 }, { ...show, duration: 0.7, stagger: 0.1 }, 0.9);

      // Einstieg beim Scrollen: Text und Bild ziehen unterschiedlich schnell weg
      const heroScroll = { trigger: ".hero", start: "top top", end: "bottom top", scrub: true };
      gsap.to(".hero .copy", { y: -70, ease: "none", scrollTrigger: heroScroll });
      gsap.to(".stage img", { y: 50, ease: "none", scrollTrigger: heroScroll });

      // Alles mit „reveal“ fährt beim Hereinscrollen hoch
      all(".reveal").forEach((el) =>
        gsap.fromTo(el, { y: 36, autoAlpha: 0 }, { ...show, duration: 0.9, ease: "power3.out", scrollTrigger: { trigger: el, start: "top 90%" } }),
      );

      // Ablauf
      const steps = all(".steps li");
      if (wide) {
        // Der Abschnitt bleibt stehen; beim Weiterscrollen füllt sich die Linie und die drei Schritte treten nacheinander hervor.
        gsap.set(steps, { autoAlpha: 0.25, y: 30 });
        const tl = gsap.timeline({ scrollTrigger: { trigger: "#ablauf", start: "top top", end: "+=150%", pin: true, scrub: 0.6 } });
        steps.forEach((step, i) => {
          tl.to(".track i", { scaleX: (i + 1) / steps.length, ease: "none", duration: 1 }, i).to(step, { autoAlpha: 1, y: 0, duration: 0.6 }, i + 0.35);
        });
        tl.to({}, { duration: 0.4 }); // kurz stehen lassen, bevor es weitergeht
      } else {
        gsap.set(".track i", { scaleX: 1 });
        steps.forEach((step) =>
          gsap.fromTo(step, { y: 50, autoAlpha: 0 }, { ...show, duration: 0.8, ease: "power3.out", scrollTrigger: { trigger: step, start: "top 88%" } }),
        );
      }

      // Anruf erhalten
      const called = { trigger: ".called", start: "top 75%", end: "top 15%", scrub: 0.6 };
      gsap.fromTo(".called .intro", { x: -70, autoAlpha: 0 }, { ...show, ease: "none", scrollTrigger: called });
      gsap.fromTo(".called li", { x: 110, autoAlpha: 0 }, { ...show, ease: "none", stagger: 0.25, scrollTrigger: called });

      if (mouse) {
        // Lichtfleck folgt dem Mauszeiger im dunklen Abschnitt
        all(".spot").forEach((spot) => {
          const box = spot.parentElement;
          const x = gsap.quickTo(spot, "x", { duration: 0.6, ease: "power3" });
          const y = gsap.quickTo(spot, "y", { duration: 0.6, ease: "power3" });
          on(box, "mousemove", (e) => {
            const r = box.getBoundingClientRect();
            x(e.clientX - r.left);
            y(e.clientY - r.top);
            gsap.to(spot, { opacity: 1, duration: 0.4, overwrite: "auto" });
          });
          on(box, "mouseleave", () => gsap.to(spot, { opacity: 0, duration: 0.6, overwrite: "auto" }));
        });

        // Bild im Einstieg neigt sich zur Maus
        const hero = one(".hero");
        const tilt = (prop) => gsap.quickTo(".stage", prop, { duration: 0.8, ease: "power3" });
        const [rx, ry] = ["rotationX", "rotationY"].map(tilt);
        gsap.set(".stage", { transformPerspective: 900 });
        on(hero, "mousemove", (e) => {
          const r = hero.getBoundingClientRect();
          ry(((e.clientX - r.left) / r.width - 0.5) * 14);
          rx((0.5 - (e.clientY - r.top) / r.height) * 10);
        });
        on(hero, "mouseleave", () => { rx(0); ry(0); });

        // Knöpfe ziehen leicht zur Maus
        all(".btn").forEach((btn) => {
          const x = gsap.quickTo(btn, "x", { duration: 0.4, ease: "power3" });
          const y = gsap.quickTo(btn, "y", { duration: 0.4, ease: "power3" });
          on(btn, "mousemove", (e) => {
            const r = btn.getBoundingClientRect();
            x((e.clientX - r.left - r.width / 2) * 0.3);
            y((e.clientY - r.top - r.height / 2) * 0.4);
          });
          on(btn, "mouseleave", () => { x(0); y(0); });
        });
      }

      return () => off.abort();
    },
  );
})();
