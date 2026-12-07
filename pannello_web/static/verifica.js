// Pagina di verifica: manda al server il fuso orario del browser (D64, indizio contro le VPN) e un'impronta del
// dispositivo (D183, per riconoscere i secondi account di chi è stato bannato). L'impronta è un SHA-256 di poche
// caratteristiche del browser (schermo, lingua, processore, piattaforma): niente cookie, niente dati personali.
(function () {
  try {
    var campo = document.getElementById("fuso");
    if (campo) campo.value = Intl.DateTimeFormat().resolvedOptions().timeZone || "";
  } catch (e) {}
  try {
    var impronta = document.getElementById("impronta");
    if (!impronta || !window.crypto || !crypto.subtle) return;
    var n = navigator, s = screen;
    var testo = [s.width, s.height, s.colorDepth, window.devicePixelRatio || 1, n.language, n.hardwareConcurrency || 0,
      n.platform, n.maxTouchPoints || 0, new Date().getTimezoneOffset()].join("|");
    crypto.subtle.digest("SHA-256", new TextEncoder().encode(testo)).then(function (b) {
      impronta.value = Array.prototype.map.call(new Uint8Array(b), function (x) {
        return ("0" + x.toString(16)).slice(-2);
      }).join("");
    });
  } catch (e) {}
})();
