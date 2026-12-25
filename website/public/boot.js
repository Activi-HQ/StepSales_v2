// Läuft vor dem ersten Bild: mit „js“ versteckt styles.css, was app.js gleich einblendet.
// Startet app.js nicht (Datei fehlt, Fehler), zeigt die Seite nach 3 Sekunden alles ohne Bewegung.
document.documentElement.classList.add("js");
setTimeout(function () {
  if (!window.stepsalesMotion) document.documentElement.classList.remove("js");
}, 3000);
