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
})();
