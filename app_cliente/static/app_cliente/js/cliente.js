/* MarketExpress · buscador y favoritos de la tienda (sin dependencias). */
(function () {
    "use strict";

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
})();
