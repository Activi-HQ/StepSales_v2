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

  gsap.matchMedia().add(
    { always: "all", motion: "(prefers-reduced-motion: no-preference)", wide: "(min-width: 54rem)", mouse: "(hover: hover) and (pointer: fine)" },
    (ctx) => {
      const { motion, wide, mouse } = ctx.conditions;
      root.classList.toggle("js", motion);
      if (!motion) return;

      const off = new AbortController();
      const on = (el, type, fn) => el.addEventListener(type, fn, { signal: off.signal, passive: type !== "click" });
      const show = { autoAlpha: 1, x: 0, y: 0, scale: 1 };
      const reveal = (sel) =>
        all(sel).forEach((el) =>
          gsap.fromTo(el, { y: 36, autoAlpha: 0 }, { ...show, duration: 0.9, ease: "power3.out", scrollTrigger: { trigger: el, start: "top 88%" } }),
        );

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
        .fromTo(".hero .pill", { y: 20, autoAlpha: 0 }, { ...show, duration: 0.7 })
        .fromTo(heroWords, { yPercent: 115 }, { yPercent: 0, duration: 1, stagger: 0.07 }, "-=0.4")
        .fromTo(".hero .lead, .hero .actions", { y: 24, autoAlpha: 0 }, { ...show, duration: 0.8, stagger: 0.1 }, "-=0.6")
        .fromTo(".fan .doc-wrap", { x: -50, autoAlpha: 0 }, { ...show, duration: 1 }, 0.3)
        .fromTo(".fan .path, .fan .pulse", { autoAlpha: 0 }, { autoAlpha: 1, duration: 0.6, stagger: 0.06 }, 0.8)
        .fromTo(".fan .ch", { scale: 0.5, autoAlpha: 0, transformOrigin: "50% 50%" }, { ...show, duration: 0.7, stagger: 0.1, ease: "back.out(2)" }, 1)
        .fromTo(".facts li", { y: 24, autoAlpha: 0 }, { ...show, duration: 0.7, stagger: 0.1 }, 1.1);

      // Einstieg beim Scrollen: Text und Bild ziehen unterschiedlich schnell weg
      const heroScroll = { trigger: ".hero", start: "top top", end: "bottom top", scrub: true };
      gsap.to(".hero .copy", { y: -90, opacity: 0, ease: "none", scrollTrigger: heroScroll });
      gsap.to(".hero .stage", { y: 70, scale: 1.12, ease: "none", scrollTrigger: heroScroll });

      // Ablauf
      reveal("#ablauf .reveal");
      const cards = all(".steps li");
      const lit = { autoAlpha: 1, y: 0, scale: 1, borderColor: "rgba(0,130,255,0.7)", duration: 0.6 };
      if (wide) {
        // Der Abschnitt bleibt stehen; beim Weiterscrollen füllt sich die Linie und die drei Schritte leuchten nacheinander auf.
        gsap.set(cards, { autoAlpha: 0.35, y: 30, scale: 0.96 });
        const tl = gsap.timeline({ scrollTrigger: { trigger: "#ablauf", start: "top top", end: "+=170%", pin: true, scrub: 0.6 } });
        cards.forEach((card, i) => {
          tl.to(".track i", { scaleX: (i + 1) / cards.length, ease: "none", duration: 1 }, i)
            .to(card, { ...lit }, i + 0.35)
            .to(card.querySelector(".num"), { opacity: 1, color: "#0082ff", duration: 0.6 }, i + 0.35);
        });
        tl.to({}, { duration: 0.4 }); // kurz stehen lassen, bevor es weitergeht
      } else {
        cards.forEach((card) =>
          gsap.fromTo(card, { y: 50, autoAlpha: 0 }, { ...show, duration: 0.8, ease: "power3.out", scrollTrigger: { trigger: card, start: "top 85%" } }),
        );
      }

      // Laufband: zwei Zeilen, die beim Scrollen gegeneinander wandern
      const band = { trigger: ".band", start: "top bottom", end: "bottom top", scrub: 0.5 };
      gsap.fromTo(".band p:first-child", { xPercent: 0 }, { xPercent: -22, ease: "none", scrollTrigger: band });
      gsap.fromTo(".band p:last-child", { xPercent: -22 }, { xPercent: 0, ease: "none", scrollTrigger: band });

      // Anruf erhalten
      const called = { trigger: ".called", start: "top 75%", end: "top 20%", scrub: 0.6 };
      gsap.fromTo(".called .intro", { x: -70, autoAlpha: 0 }, { ...show, ease: "none", scrollTrigger: called });
      gsap.fromTo(".called li", { x: 110, autoAlpha: 0 }, { ...show, ease: "none", stagger: 0.25, scrollTrigger: called });

      // Kontakt
      reveal("#kontakt .reveal");
      gsap.fromTo(".contact div", { y: 60, autoAlpha: 0 }, { ...show, duration: 0.8, stagger: 0.12, ease: "power3.out", scrollTrigger: { trigger: ".contact", start: "top 88%" } });

      if (mouse) {
        // Lichtfleck folgt dem Mauszeiger (Einstieg und dunkler Abschnitt)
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
        const fan = one(".fan");
        const tilt = (prop) => gsap.quickTo(fan, prop, { duration: 0.8, ease: "power3" });
        const [fanRx, fanRy, fanX, fanY] = ["rotationX", "rotationY", "x", "y"].map(tilt);
        on(hero, "mousemove", (e) => {
          const r = hero.getBoundingClientRect();
          const nx = (e.clientX - r.left) / r.width - 0.5;
          const ny = (e.clientY - r.top) / r.height - 0.5;
          fanRy(nx * 16); fanRx(-ny * 12); fanX(nx * 18); fanY(ny * 14);
        });
        on(hero, "mouseleave", () => { fanRy(0); fanRx(0); fanX(0); fanY(0); });

        // Karten neigen sich, ein Schein folgt der Maus (Position als CSS-Variable)
        all(".steps li, .contact div").forEach((card) => {
          gsap.set(card, { transformPerspective: 900 });
          const rx = gsap.quickTo(card, "rotationX", { duration: 0.5, ease: "power3" });
          const ry = gsap.quickTo(card, "rotationY", { duration: 0.5, ease: "power3" });
          on(card, "mousemove", (e) => {
            const r = card.getBoundingClientRect();
            const px = (e.clientX - r.left) / r.width;
            const py = (e.clientY - r.top) / r.height;
            ry((px - 0.5) * 10); rx((0.5 - py) * 10);
            card.style.setProperty("--mx", `${px * 100}%`);
            card.style.setProperty("--my", `${py * 100}%`);
          });
          on(card, "mouseleave", () => { rx(0); ry(0); });
        });

        // Knöpfe ziehen leicht zur Maus
        all(".btn-primary, .btn-light, .nav .btn").forEach((btn) => {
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
