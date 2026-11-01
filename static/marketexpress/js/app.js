/* MarketExpress · comportamiento compartido (sin dependencias). */
(function () {
    "use strict";

    // Avisos flotantes: se cierran solos a los 5 s o con su botón.
    document.querySelectorAll(".toast").forEach(function (toast, indice) {
        function cerrar() {
            toast.classList.add("saliendo");
            window.setTimeout(function () { toast.remove(); }, 200);
        }
        var boton = toast.querySelector("button");
        if (boton) boton.addEventListener("click", cerrar);
        window.setTimeout(cerrar, 5000 + indice * 400);
    });

    // Menús desplegables (notificaciones, cuenta).
    document.querySelectorAll("[data-desplegable]").forEach(function (disparador) {
        var menu = document.getElementById(disparador.getAttribute("aria-controls"));
        if (!menu) return;
        disparador.addEventListener("click", function (evento) {
            evento.stopPropagation();
            var abierto = !menu.hidden;
            document.querySelectorAll(".desplegable-menu").forEach(function (otro) { otro.hidden = true; });
            document.querySelectorAll("[data-desplegable]").forEach(function (otro) { otro.setAttribute("aria-expanded", "false"); });
            menu.hidden = abierto;
            disparador.setAttribute("aria-expanded", String(!abierto));
        });
    });
    document.addEventListener("click", function (evento) {
        if (!evento.target.closest(".desplegable-menu")) {
            document.querySelectorAll(".desplegable-menu").forEach(function (menu) { menu.hidden = true; });
            document.querySelectorAll("[data-desplegable]").forEach(function (d) { d.setAttribute("aria-expanded", "false"); });
        }
    });
    document.addEventListener("keydown", function (evento) {
        if (evento.key === "Escape") {
            document.querySelectorAll(".desplegable-menu").forEach(function (menu) { menu.hidden = true; });
            var app = document.querySelector(".app.menu-abierto");
            if (app) app.classList.remove("menu-abierto");
        }
    });

    // Menú lateral en pantallas pequeñas.
    document.querySelectorAll("[data-menu-lateral]").forEach(function (boton) {
        boton.addEventListener("click", function () {
            document.querySelector(".app").classList.toggle("menu-abierto");
        });
    });
    document.addEventListener("click", function (evento) {
        var app = document.querySelector(".app.menu-abierto");
        if (app && !evento.target.closest(".lateral") && !evento.target.closest("[data-menu-lateral]")) {
            app.classList.remove("menu-abierto");
        }
    });

    // Diálogos: <button data-abrir="id-del-dialogo"> y <button data-cerrar>.
    document.querySelectorAll("[data-abrir]").forEach(function (boton) {
        boton.addEventListener("click", function () {
            var dialogo = document.getElementById(boton.getAttribute("data-abrir"));
            if (dialogo && dialogo.showModal) {
                dialogo.showModal();
                var campo = dialogo.querySelector("input:not([type=hidden]), select, textarea");
                if (campo) campo.focus();
            }
        });
    });
    document.querySelectorAll("dialog [data-cerrar]").forEach(function (boton) {
        boton.addEventListener("click", function () { boton.closest("dialog").close(); });
    });
    document.querySelectorAll("dialog.dialogo").forEach(function (dialogo) {
        dialogo.addEventListener("click", function (evento) {
            if (evento.target === dialogo) dialogo.close();
        });
    });

    // Confirmación antes de acciones irreversibles: <form data-confirmar="¿Seguro?">.
    document.querySelectorAll("form[data-confirmar]").forEach(function (formulario) {
        formulario.addEventListener("submit", function (evento) {
            if (!window.confirm(formulario.getAttribute("data-confirmar"))) evento.preventDefault();
        });
    });

    // Evita doble envío de formularios.
    document.querySelectorAll("form").forEach(function (formulario) {
        formulario.addEventListener("submit", function (evento) {
            if (evento.defaultPrevented) return;
            var boton = formulario.querySelector("button[type=submit]:not([name])");
            if (boton) window.setTimeout(function () { boton.disabled = true; }, 0);
        });
    });

    // Interruptor de disponibilidad.
    document.querySelectorAll("[data-interruptor]").forEach(function (boton) {
        boton.addEventListener("click", function () { boton.closest("form").submit(); });
    });

    // Autocompletado del buscador con sugerencias en tiempo real.
    document.querySelectorAll("[data-sugerencias]").forEach(function (entrada) {
        var lista = document.getElementById(entrada.getAttribute("aria-controls"));
        var url = entrada.getAttribute("data-sugerencias");
        var temporizador = null;
        var activa = -1;
        var precio = new Intl.NumberFormat("es-CO", { style: "currency", currency: "COP", maximumFractionDigits: 0 });

        function escapar(texto) {
            var div = document.createElement("div");
            div.textContent = texto;
            return div.innerHTML;
        }
        function resaltar(nombre, consulta) {
            var seguro = escapar(nombre);
            var indice = nombre.toLowerCase().indexOf(consulta.toLowerCase());
            if (indice < 0) return seguro;
            return escapar(nombre.slice(0, indice)) + "<mark>" + escapar(nombre.slice(indice, indice + consulta.length)) + "</mark>" + escapar(nombre.slice(indice + consulta.length));
        }
        function cerrar() { lista.hidden = true; entrada.setAttribute("aria-expanded", "false"); activa = -1; }
        function marcar(nueva) {
            var enlaces = lista.querySelectorAll("a");
            if (!enlaces.length) return;
            activa = (nueva + enlaces.length) % enlaces.length;
            enlaces.forEach(function (enlace, i) { enlace.classList.toggle("activa", i === activa); });
        }

        entrada.addEventListener("input", function () {
            window.clearTimeout(temporizador);
            var consulta = entrada.value.trim();
            if (consulta.length < 2) { cerrar(); return; }
            temporizador = window.setTimeout(function () {
                fetch(url + "?q=" + encodeURIComponent(consulta), { headers: { "Accept": "application/json" } })
                    .then(function (r) { return r.ok ? r.json() : { resultados: [] }; })
                    .then(function (datos) {
                        if (!datos.resultados.length) {
                            lista.innerHTML = '<li><a href="#" tabindex="-1" aria-disabled="true"><span>Sin coincidencias para «' + escapar(consulta) + '»</span></a></li>';
                        } else {
                            lista.innerHTML = datos.resultados.map(function (item) {
                                return '<li><a href="' + item.url + '"><span>' + resaltar(item.nombre, consulta) + ' <small>en ' + escapar(item.categoria) + '</small></span><small>' + precio.format(item.precio) + '</small></a></li>';
                            }).join("");
                        }
                        lista.hidden = false;
                        entrada.setAttribute("aria-expanded", "true");
                        activa = -1;
                    })
                    .catch(cerrar);
            }, 180);
        });
        entrada.addEventListener("keydown", function (evento) {
            if (lista.hidden) return;
            if (evento.key === "ArrowDown") { evento.preventDefault(); marcar(activa + 1); }
            else if (evento.key === "ArrowUp") { evento.preventDefault(); marcar(activa - 1); }
            else if (evento.key === "Enter" && activa >= 0) {
                evento.preventDefault();
                lista.querySelectorAll("a")[activa].click();
            }
        });
        document.addEventListener("click", function (evento) {
            if (evento.target !== entrada && !lista.contains(evento.target)) cerrar();
        });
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

    // Vista previa de imágenes antes de subirlas.
    document.querySelectorAll("input[type=file][data-vista-previa]").forEach(function (entrada) {
        var imagen = document.getElementById(entrada.getAttribute("data-vista-previa"));
        entrada.addEventListener("change", function () {
            if (entrada.files && entrada.files[0] && imagen) {
                imagen.src = URL.createObjectURL(entrada.files[0]);
                imagen.hidden = false;
            }
        });
    });

    // Mostrar u ocultar la contraseña.
    document.querySelectorAll("[data-ver-clave]").forEach(function (boton) {
        boton.addEventListener("click", function () {
            var campo = boton.parentElement.querySelector("input");
            var visible = campo.type === "text";
            campo.type = visible ? "password" : "text";
            boton.setAttribute("aria-label", visible ? "Mostrar contraseña" : "Ocultar contraseña");
        });
    });

    // Cajas de carga: muestran el nombre del archivo elegido.
    document.querySelectorAll(".subir-archivo input[type=file]").forEach(function (entrada) {
        entrada.addEventListener("change", function () {
            var caja = entrada.closest(".subir-archivo");
            var texto = caja.querySelector("[data-nombre-archivo]");
            if (entrada.files && entrada.files[0]) {
                texto.textContent = entrada.files[0].name;
                caja.classList.add("con-archivo");
            } else {
                texto.textContent = "Subir foto";
                caja.classList.remove("con-archivo");
            }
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

    // Favoritos sin recargar la página.
    document.querySelectorAll("form[data-favorito]").forEach(function (formulario) {
        formulario.addEventListener("submit", function (evento) {
            evento.preventDefault();
            var boton = formulario.querySelector("button");
            fetch(formulario.action, {
                method: "POST",
                headers: { "Accept": "application/json", "X-CSRFToken": formulario.querySelector("[name=csrfmiddlewaretoken]").value },
                body: new FormData(formulario)
            }).then(function (r) { return r.json(); }).then(function (datos) {
                boton.classList.toggle("activo", datos.favorito);
                boton.setAttribute("aria-pressed", String(datos.favorito));
                boton.disabled = false;
            }).catch(function () { formulario.submit(); });
        });
    });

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
