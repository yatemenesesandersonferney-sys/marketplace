/* MarketExpress · panel de entregas (sin dependencias). */
(function () {
    "use strict";

    // Interruptor de disponibilidad.
    document.querySelectorAll("[data-interruptor]").forEach(function (boton) {
        boton.addEventListener("click", function () { boton.closest("form").submit(); });
    });

    // Lector de QR con la cámara (si el navegador lo soporta) para el código del paquete.
    document.querySelectorAll("[data-escanear]").forEach(function (boton) {
        var destino = document.getElementById(boton.getAttribute("data-escanear"));
        var contenedor = document.getElementById(boton.getAttribute("data-visor"));
        if (!("BarcodeDetector" in window) || !navigator.mediaDevices) {
            boton.hidden = true;
            return;
        }
        boton.addEventListener("click", function () {
            var detector = new window.BarcodeDetector({ formats: ["qr_code"] });
            var video = document.createElement("video");
            video.setAttribute("playsinline", "");
            contenedor.innerHTML = "";
            contenedor.appendChild(video);
            contenedor.hidden = false;
            navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } }).then(function (flujo) {
                video.srcObject = flujo;
                video.play();
                function detener() { flujo.getTracks().forEach(function (pista) { pista.stop(); }); contenedor.hidden = true; }
                function leer() {
                    detector.detect(video).then(function (codigos) {
                        if (codigos.length) {
                            destino.value = codigos[0].rawValue.split("|").pop().toUpperCase();
                            if (navigator.vibrate) navigator.vibrate(120);
                            detener();
                        } else if (!contenedor.hidden) {
                            window.requestAnimationFrame(leer);
                        }
                    }).catch(function () { window.requestAnimationFrame(leer); });
                }
                leer();
            }).catch(function () {
                contenedor.hidden = true;
                window.alert("No pudimos abrir la cámara. Escribe el código de la etiqueta.");
            });
        });
    });

    // Pestañas dentro de una misma página (panel del repartidor).
    var pestanas = document.querySelectorAll("[data-pestana]");
    if (pestanas.length) {
        function mostrar(nombre) {
            var existe = document.querySelector('[data-panel="' + nombre + '"]');
            if (!existe) nombre = pestanas[0].getAttribute("data-pestana");
            document.querySelectorAll("[data-panel]").forEach(function (panel) {
                panel.hidden = panel.getAttribute("data-panel") !== nombre;
            });
            pestanas.forEach(function (p) { p.classList.toggle("activo", p.getAttribute("data-pestana") === nombre); });
        }
        pestanas.forEach(function (p) {
            p.addEventListener("click", function (evento) {
                evento.preventDefault();
                history.replaceState(null, "", "#" + p.getAttribute("data-pestana"));
                mostrar(p.getAttribute("data-pestana"));
            });
        });
        var inicial = window.location.hash.replace("#", "") || (document.querySelector("[data-panel-inicial]") || pestanas[0]).getAttribute("data-panel-inicial") || pestanas[0].getAttribute("data-pestana");
        mostrar(inicial);
    }

    // Recarga suave de paneles que muestran datos en vivo (p. ej. rutas disponibles).
    var recarga = document.querySelector("[data-recargar]");
    if (recarga) {
        var segundos = parseInt(recarga.getAttribute("data-recargar"), 10) || 20;
        window.setInterval(function () {
            var ocupado = document.activeElement && /INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName);
            var dialogoAbierto = document.querySelector("dialog[open]");
            if (!document.hidden && !ocupado && !dialogoAbierto) window.location.reload();
        }, segundos * 1000);
    }
})();
