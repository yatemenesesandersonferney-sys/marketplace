Crea el mockup interactivo de "MarketExpress", un marketplace web en español (Colombia, precios en COP con formato $1.234.567) donde tiendas locales venden, repartidores entregan a domicilio y un administrador supervisa. Es una aplicación WEB adaptable (computador, tableta y celular); NO es una app móvil nativa. Usa datos de ejemplo realistas.

## DISEÑO VISUAL
- Fuente Inter. Fondo gris claro #F1F5F9, tarjetas blancas con bordes redondeados (16 px) y sombra suave.
- Colores: azul principal #2563EB (botones primarios y pestaña activa), amarillo #FACC15 (logo y franja promocional), verde #16A34A (éxito, "Envío gratis", confirmar entrega), rojo #DC2626 (errores, bloquear, escudo de administración), texto #0F172A, texto secundario #475569.
- Línea superior delgada con degradado de azul a amarillo sobre la cabecera.
- CABECERA común en todas las pantallas: logo cuadrado amarillo con ícono de tienda + "MarketExpress"; insignia de rol azul claro ("Cliente · Comprar", "Vendedor · Vender", "Repartidor · Repartir", "Administrador · Gestionar"); a la derecha íconos: campana con contador de no leídas, usuario (perfil), carrito con contador (solo cliente), ESCUDO ROJO (visitantes, clientes y administradores), casa (ir a la tienda) y salir. Sin sesión muestra: "Vende con nosotros", "Reparte con nosotros", "Ingresar", botón azul "Crear cuenta" y el escudo rojo.
- Debajo, en la tienda, una FRANJA AMARILLA con texto editable por el administrador: "Envío gratis en compras desde $100.000 · Paga en efectivo, tarjeta, transferencia o Nequi".
- La navegación de cada panel es con PESTAÑAS horizontales blancas (la activa en azul), no con menú lateral.
- Avisos flotantes (toasts) verdes para éxito y rojos para error; ventanas de confirmación antes de acciones irreversibles. Insignias de estado con color (Recibido, Confirmado, En preparación, Listo para despacho, En camino, Entregado, Cancelado).
- Íconos de línea simples. Inicio de sesión y registro en una tarjeta centrada con campos con ícono y botón para ver la contraseña; las fotos se suben en cajas punteadas con ícono de cámara.

## ACCESO (todos)
- Iniciar sesión con "Correo electrónico o celular" + contraseña, botón azul "Iniciar sesión". Error: "El correo o la contraseña no son correctos." Cuenta pendiente: "Tu cuenta está en revisión. Te avisaremos cuando sea aprobada." Bloqueada: "Esta cuenta no está activa." Bienvenida: "¡Bienvenido, [nombre]!".
- Debajo: "¿Olvidaste tu contraseña?", "Crear una cuenta nueva", botón azul "Registrarme como repartidor" y botón blanco "Registrar mi tienda".
- Recuperar contraseña por ENLACE AL CORREO: escribir correo → "Enviar enlace" → "✓ Revisa tu correo para continuar." → nueva contraseña y confirmación → "Guardar contraseña" → "Tu contraseña fue actualizada."
- Registro con tres pestañas: Cliente, Vendedor, Repartidor.
  - Cliente: nombre completo, teléfono, correo, contraseña, dirección de entrega → "Registrarme". Queda activo y entra al catálogo.
  - Vendedor: nombre del negocio, NIT o RUT, foto del RUT/NIT, calle, número, ciudad, teléfono, correo, contraseña, foto de perfil (opcional) → "Registrar tienda".
  - Repartidor: nombre, celular, correo, contraseña, foto del documento, tipo de vehículo (moto, bicicleta, carro), placa, foto de licencia y SOAT (obligatorios solo para moto y carro), foto de perfil (opcional) → "Enviar documentos".
  - Vendedor y repartidor quedan "Pendiente" y ven: "Documentos recibidos. En un plazo de 24 horas revisaremos tu cuenta y te avisaremos por correo."
- Notificaciones: la campana abre un menú con los últimos avisos, "Marcar como leídas" y página completa con "Marcar todas como leídas". También se envían correos en eventos clave.

## CLIENTE (pestañas "Explorar" y "Mis pedidos")
- CATÁLOGO público: buscador "Buscar productos..." con sugerencias en tiempo real (nombre + categoría, resaltando lo escrito) y botón de corazón para ver favoritos. Fila de filtros tipo píldora que baja de línea: Todas, Computadores y portátiles, Celulares y tablets, Audio y video, Videojuegos, Electrodomésticos, Hogar y muebles, Ropa y calzado, Accesorios, Deportes, Suplementos, Belleza y cuidado personal, Juguetes y bebés, Libros y papelería, Mascotas, Herramientas y ferretería, Mercado y bebidas | Más vendido, Recomendado para ti, Envío gratis.
- Tarjeta de producto: foto cuadrada, etiquetas "Más vendido" (amarilla) y "Envío gratis" (verde), corazón de favorito, nombre, estrellas promedio, precio en azul, nombre de la tienda y botón azul "Agregar al carrito".
- DETALLE: ruta (Catálogo › Categoría › Producto), foto, categoría, precio "sin IVA", existencias, envío ($6.000, gratis desde $100.000), "Vendido por [tienda], tienda verificada", descripción, botón "Agregar al carrito" (sin sesión: "Inicia sesión para comprar"), "Reportar esta publicación", productos relacionados.
  - "Opiniones de clientes": promedio grande, barras por estrella y "N calificaciones". Si compró el producto: elige 1 a 5 estrellas + comentario → "Enviar opinión" → "Gracias por tu opinión." LAS ESTRELLAS SE DAN UNA SOLA VEZ y no se cambian; luego solo aparece "Agrega otro comentario" con "Tu calificación: ★★★★☆". LOS COMENTARIOS SON ILIMITADOS. Si no compró: "Podrás calificar este producto después de comprarlo."
- CARRITO: lista con botones − y +, papelera, subtotal, IVA (19 %), envío ($6.000 o Gratis), total y barra "Te faltan $X para tener envío gratis". Botón "Realizar pedido".
- PAGO: dirección de entrega y medio de pago (Efectivo, Tarjeta, Transferencia, Nequi) → "Confirmar pago" → pantalla "¡Pedido confirmado!" con número de pedido, total y CÓDIGO DE ENTREGA de 6 dígitos grande con borde punteado.
- MIS PEDIDOS: filtros Todos / En curso / Entregados / Cancelados; cada tarjeta con número, fecha, total, pago, estado y productos; botones "Ver seguimiento", "Confirmar que lo recibí" (verde) o "Calificar entrega".
- SEGUIMIENTO: línea de tiempo verde de 6 pasos: Recibido → Confirmado → Listo para despacho → En camino → Entregado → Recibido por ti. Tarjeta con el código de entrega, repartidor asignado (avatar con iniciales y vehículo), dirección y "Ver dirección en el mapa" (abre Google Maps). NO hay mapa en vivo.
  - Cuando el repartidor confirma la entrega aparece un recuadro verde "¿Ya recibiste tu pedido?" con "Sí, lo recibí" y "No lo recibí". "Sí" muestra "Gracias por confirmar que recibiste tu pedido." y abre la calificación de la entrega; "No" abre el reclamo con el motivo "No recibí el pedido".
  - "Cancelar pedido" solo en Recibido o Confirmado.
  - "Abrir reclamo" (En camino o Entregado): motivo (No recibí el pedido, Producto defectuoso, Pedido incompleto, Otro) + descripción → "Enviar reclamo"; luego muestra el estado del reclamo y la respuesta.
- CALIFICAR ENTREGA: avatar del repartidor, "¿Cómo te fue con la entrega?", 5 estrellas, "Cuéntanos más", botones "Ahora no" y "Enviar calificación". Una vez por pedido.
- PERFIL: foto, datos y "Editar" (dirección, teléfono, foto) → "Guardar cambios".

## VENDEDOR (pestañas: Resumen, Mis productos, Pedidos, Finanzas, Mi negocio; botón "Agregar producto" arriba a la derecha)
- RESUMEN: métricas con ícono de color (Ventas del día, Pedidos pendientes, Productos activos, Calificación promedio), gráfico de líneas de ventas de 7 días, últimos pedidos y más vendidos.
- MIS PRODUCTOS: tabla con buscador y filtro (Todos, Publicados, Pausados, Sin stock); columnas producto, categoría, precio, existencias, estado; acciones Editar (lápiz), Pausar/Publicar y Eliminar (papelera). Un producto pausado por moderación muestra el motivo y no se puede publicar.
- AGREGAR/EDITAR PRODUCTO: nombre, precio (mínimo $100, sin IVA), existencias, categoría (las 16), descripción, foto, casillas "Más vendido" y "Envío gratis" → "Guardar producto" → "Producto publicado exitosamente."
- PEDIDOS: filtros por estado con contadores. Pedido Recibido: "Confirmar" o "Rechazar". Confirmado: "Empezar a preparar". En preparación: "Listo e imprimir etiqueta". Listo: "Etiqueta".
- ETIQUETA DE ENVÍO (100 mm, para imprimir o guardar PDF): logo, número de pedido, remitente, destinatario, dirección, CÓDIGO QR y código del paquete; botones "Imprimir etiqueta" y "Volver".
- FINANZAS: saldo disponible, historial de retiros (Pendiente/Aprobado/Rechazado) y "Retirar dinero" (monto → "Confirmar transferencia" → "Retiro en proceso."). Exige cuenta bancaria vinculada.
- MI NEGOCIO: nombre, dirección, teléfono, foto, banco y número de cuenta → "Guardar cambios".

## REPARTIDOR (franja de disponibilidad + pestañas: Pedidos disponibles, Entrega actual, Mis ganancias, Mi perfil)
- Franja superior con interruptor "Disponible para recibir pedidos" (apagado: "No disponible: activa el interruptor para recibir rutas").
- PEDIDOS DISPONIBLES: lista de pedidos listos (tienda → dirección de entrega, ganancia en verde) con botón azul "Aceptar ruta". Se actualiza sola cada 15 segundos. Sin temporizador ni distancia; el primero que acepta se queda con el pedido.
- ENTREGA ACTUAL: tarjeta por pedido con estado y "Ganas $X"; pasos verticales: 1) Recoger en [tienda] con "Navegar a la tienda", 2) Entregar a [cliente] con dirección y teléfono, 3) Confirmar la entrega.
  - En la tienda: campo "Código del paquete", botón "Escanear QR" (abre la cámara) y "Confirmar recogida" → "Paquete verificado. Ya puedes navegar hacia el cliente."
  - En camino: botón azul "Navegar hacia el cliente" (Google Maps), RECUADRO VERDE VISIBLE "¿Ya entregaste el pedido?" con "Código de entrega" (6 dígitos), "Foto de prueba de entrega (opcional)" y botón verde "Confirmar entrega" → "Entrega completada."; botón rojo "Reportar novedad" (motivo: Cliente ausente, Dirección no encontrada, El cliente rechazó el pedido, Paquete dañado, Otro + detalle → "Confirmar reporte"), luego "Reintentar entrega".
  - Aviso azul si es efectivo: "Pago en efectivo: cobra $X al entregar."
  - Sección "Entregas que confirmaste" con insignia "Cliente confirmó" (verde) o "Falta confirmación del cliente" (amarilla).
- MIS GANANCIAS: Hoy, Esta semana, Total acumulado, Calificación (estrellas); tabla de los últimos 7 días (hoy marcado) y entregas recientes.
- MI PERFIL: nombre, teléfono, vehículo, placa, foto → "Guardar cambios".

## ADMINISTRADOR
- ACCESO: el administrador inicia sesión (puede ser con una cuenta de cliente), da clic en el ESCUDO ROJO de la cabecera y llega a la tarjeta "Área de administración" con ícono de escudo rojo, campo "Clave de administrador" (con escudo dentro del campo) y botón "Continuar". "Tienes 5 intentos por sesión." Errores: "La clave de administrador no es correcta." / "Se alcanzó el límite de 5 intentos. El acceso está bloqueado." Vendedores y repartidores no pueden entrar.
- Pestañas: Dashboard, Solicitudes pendientes, Publicaciones reportadas, Disputas abiertas, Usuarios, Pedidos, Pedidos sin asignar, Retiros, Reportes, Banner. Botón "Salir del modo administrador".
- DASHBOARD: métricas (Ventas totales con "Hoy", Pedidos de hoy con ticket promedio, Usuarios activos, Entregas con novedad en rojo), "Pendientes de revisión" (tiendas, repartidores, publicaciones reportadas, disputas, retiros con botón "Revisar"), "Ventas últimos 7 días" con gráfico de líneas Y TABLA (día y ventas, hoy marcado), "Mejores tiendas", "Mejores repartidores" (entregas y estrellas) y "Pedidos recientes". Botón "Exportar ventas".
- SOLICITUDES PENDIENTES: tarjetas de tiendas (foto del RUT/NIT) y repartidores (documento, licencia, SOAT) con "Aprobar tienda"/"Aprobar repartidor" (verde) y "Rechazar" con motivo.
- PUBLICACIONES REPORTADAS: producto, tienda, motivos y cantidad de reportes; "Pausar publicación" (rojo, con causa), "Descartar"; sección de pausadas con "Permitir de nuevo".
- DISPUTAS ABIERTAS: relato del cliente, "Pruebas del envío" (estado, repartidor, "Entregado (repartidor)" con fecha, "Recibido (cliente)" con fecha o "Sin confirmar", pago, novedad, foto de entrega), respuesta, "Rechazar reclamo" y "Aprobar reembolso" (verde). NO hay chat.
- USUARIOS: buscador por nombre, correo o celular; filtros por tipo y estado; "Bloquear cuenta" (rojo, motivo obligatorio en ventana), "Reactivar".
- PEDIDOS / PEDIDOS SIN ASIGNAR: tablas filtrables con detalle del pedido; el administrador puede cancelar un pedido que no ha salido.
- RETIROS: solicitudes de vendedores con banco y cuenta; "Aprobar" / "Rechazar".
- REPORTES: rango "Desde"–"Hasta", "Aplicar", resumen (pedidos, subtotal, IVA 19 %, envío, total), tabla de pedidos, ventas por tienda y botón azul "Exportar a Excel".
- BANNER: texto de la franja amarilla con vista previa y "Guardar banner".

## NO INCLUIR (se eliminó o no existe)
- App móvil nativa, GPS en vivo, mapa con la ubicación del repartidor, temporizador para aceptar, rechazar ruta en 2 minutos, botón "Llegué al vendedor", distancia en km.
- Costo de envío por distancia ($2.500 + $500 por km), comisión del 10 %, "ganancia neta", estado "Pagado", pasarela de pago real o "Pago rechazado".
- Recuperación por SMS o código, token 2FA, notificaciones Push, "Validación de Drivers" o la palabra "Driver" (siempre "Repartidor").
- Asignar repartidor manualmente, inventario crítico del administrador, aviso de pedidos demorados, retiro de ganancias del repartidor, chat en disputas, botón "Marcar como despachado", galería de varias fotos por producto, menú lateral.
