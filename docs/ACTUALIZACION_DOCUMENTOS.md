# Actualización de historias de usuario, modelo relacional y diagrama de clases

Este documento resume qué cambió en el código de MarketExpress y qué debes corregir en
`HISTORIA DE USUARIO.xls`, en el modelo relacional (MySQL Workbench) y en el diagrama de
clases para que la documentación coincida con la aplicación.

---

## 1. Historias de usuario

### 1.1 Errores de forma en el archivo

| Dónde | Problema | Corrección sugerida |
|---|---|---|
| APP-001 | Hay dos escenarios con el número **3.0** (Iniciar sesión y Recuperar contraseña) y faltan el 6.0 y el 9.0 | Renumerar de forma consecutiva: 1, 2, 3, 4, 5… |
| APP-004 | No existe el escenario **2.0** ni el **9.0** | Renumerar o completar |
| APP-004 · 10.0 | «Ver historial de ganancias» es del **Repartidor**, no del Administrador | Moverlo a APP-003 como escenario 10 |
| APP-004 · 1.0 | Dice que el administrador entra «como cliente» | Ver la nueva redacción en 1.2 |
| APP-003 · 6.0 | El evento dice `Clic en ""` (texto vacío) | `Clic en "Escanear QR" o escribir el código impreso en la etiqueta` |
| Varias | Errores de ortografía: «mostar», «secciòn», «ah registrarte», «preciona», «amarrillas», «tabala», «moemto», «opiniendo» | Corregir |

### 1.2 Escenarios cuyo texto debe cambiar porque el comportamiento cambió

| ID · # | Texto actual (resumen) | Nueva redacción del resultado / evento |
|---|---|---|
| APP-001 · 3 Iniciar sesión | Ingresa correo y contraseña | Ingresa **correo o celular** y contraseña. |
| APP-001 · 8 Ver detalles | Precio en verde, opiniones con estrellas | Muestra foto, precio en verde, existencias, tienda verificada, **resumen de calificaciones (promedio y barras por estrella)** y productos relacionados. |
| APP-001 · 13/14 Calificar y opinar | Cualquier cliente puede opinar | **Solo puede opinar quien compró el producto.** Las estrellas se dan una sola vez y no se cambian; los comentarios no tienen límite. |
| APP-001 · 15 Finalizar compra | Efectivo, Tarjeta o Transferencia | Medios: **Efectivo, Tarjeta, Transferencia y Nequi**. Al confirmar se genera un **código de entrega de 6 dígitos** que el cliente da al repartidor. |
| APP-001 · 16 Seguir pedido | Mapa en tiempo real o línea de tiempo | **Línea de tiempo verde**: Recibido → Confirmado → Listo para despacho → En camino → Entregado; muestra repartidor asignado, código de entrega y enlace a Google Maps. *(El mapa con GPS en vivo no está implementado.)* |
| APP-002 · 2 Registrar vendedor | RUT/NIT, tienda, teléfono | Además del documento, se pide el **número de NIT/RUT**. Resultado: «Documentos recibidos. En 24 horas revisaremos tu cuenta». |
| APP-002 · 3 Recuperar acceso | Código por SMS/correo | Se envía un **enlace por correo**. *(El SMS requiere un proveedor de pago; queda fuera del alcance.)* |
| APP-002 · 6 Etiqueta de envío | Pendiente → Imprimir etiqueta | Pedido **Confirmado o En preparación** → «Listo e imprimir etiqueta». Se genera la etiqueta con **código QR y código del paquete** (se imprime o se guarda como PDF desde el navegador) y el pedido pasa a **Listo para despacho**. |
| APP-002 · 7 Despachar | «Marcar como despachado» | El despacho ocurre cuando el **repartidor escanea el QR** al recoger; el vendedor recibe aviso. |
| APP-002 · 8 Retiro de dinero | Valida cuenta bancaria | El vendedor debe **vincular banco y número de cuenta** en «Mi negocio». El retiro queda «Pendiente» hasta que el administrador lo aprueba o rechaza (si lo rechaza, el dinero vuelve al saldo). |
| APP-003 · 1 Iniciar sesión | Teléfono y contraseña; activa GPS | Correo o celular y contraseña. *(Sin GPS en vivo.)* |
| APP-003 · 2 Registro | Cédula, licencia, SOAT | Cédula obligatoria; **licencia y SOAT obligatorios para moto y carro**. |
| APP-003 · 3 Recuperar acceso | Por SMS | Por **enlace al correo**. |
| APP-003 · 4 Disponibilidad | Registra GPS | Interruptor verde «Disponible»; sin disponibilidad no ve ni acepta rutas. |
| APP-003 · 5 Aceptar pedido | Temporizador | Sin temporizador: el primero que acepta se queda con la ruta (los demás ven «ya fue aceptado»). |
| APP-003 · 6 Código del paquete | Escanear QR | «Escanear QR» con la cámara (navegadores compatibles) o escribir el código. Si coincide, el pedido pasa a **En camino**. |
| APP-003 · 8 Confirmar entrega | Código + foto | Pide el **código de entrega de 6 dígitos** (obligatorio) y una **foto de prueba** (opcional). Suma la ganancia al repartidor y la venta al saldo del vendedor. |
| APP-003 · 9 Reportar novedad | Motivo y reintento | Motivos: cliente ausente, dirección no encontrada, cliente rechazó, paquete dañado, otro. Notifica al cliente y a soporte; botón **«Reintentar entrega»**. |
| APP-004 · 1 Iniciar sesión admin | Entra como cliente + escudo rojo + contraseña | El administrador inicia sesión **con su cuenta de administrador**; el escudo rojo solo lo ven los administradores. Luego ingresa la **clave privada** (segundo factor, 5 intentos). |
| APP-004 · 3 Bloquear usuario | Motivo obligatorio | Buscar por nombre, correo o celular → «Bloquear cuenta» → **motivo obligatorio**. Cierra sus sesiones, oculta la tienda si es vendedor y envía correo con el motivo. |
| APP-004 · 4/5 Aprobar tienda / repartidor | Aprobar | Además de **Aprobar**, existe **Rechazar con motivo** (se notifica por correo). |
| APP-004 · 6 Moderación | Pausar publicación | Los clientes **reportan** publicaciones; el administrador ve «Publicaciones reportadas», puede **Pausar** (con causa) o **Descartar**. El vendedor no puede reactivar una publicación pausada por moderación. |
| APP-004 · 7 Disputas | Revisa chat y pruebas | Revisa relato del cliente, foto de entrega y datos del envío. **Aprobar reembolso** (marca el pago como reembolsado y descuenta la venta al vendedor) o **Rechazar** con respuesta obligatoria. *(No hay chat.)* |
| APP-004 · 8 Exportar reportes | Excel con comisiones, ventas e IVA | Excel con pedido, fecha, cliente, estado, método, pago, subtotal, **IVA 19 %**, envío y total, con fila de totales. *(No se calculan comisiones porque la plataforma no cobra comisión.)* |

### 1.3 Historias nuevas que conviene agregar (ya están implementadas)

| ID sugerido | Rol | Funcionalidad | Resultado esperado |
|---|---|---|---|
| APP-001 · 17 | Cliente | Cancelar un pedido que aún no se prepara (Recibido o Confirmado) | El pedido pasa a Cancelado, las unidades vuelven al inventario, el pago queda Anulado y se avisa a la tienda. |
| APP-001 · 18 | Cliente | Reportar una publicación (motivo y detalle) | «Gracias. Revisaremos esta publicación»; el administrador recibe aviso. |
| APP-001 · 19 | Cliente | Abrir un reclamo sobre un pedido en camino o entregado | El reclamo queda Abierto y el cliente ve la respuesta en el seguimiento. |
| APP-001 · 20 | Cliente | Calificar al repartidor (1 a 5 estrellas y comentario) | «Gracias por calificar tu entrega»; solo una vez por pedido. |
| APP-005 · 1 | Todos | Ver notificaciones (campana con contador) | Avisos de cambios de pedido, aprobaciones, bloqueos, retiros y nuevas rutas; «Marcar todas como leídas». |
| APP-002 · 9 | Vendedor | Confirmar o rechazar un pedido nuevo | Al confirmar, el cliente recibe aviso; al rechazar, se cancela y se devuelve el stock. |
| APP-002 · 10 | Vendedor | Pausar o reactivar una publicación | El producto deja de verse o vuelve al catálogo. |
| APP-004 · 9 | Administrador | Ver panel con métricas | Ventas totales y del día, pedidos de hoy, ticket promedio, usuarios activos, entregas con novedad, gráfico de 7 días, **ranking de tiendas y repartidores**. |
| APP-004 · 10 | Administrador | Resolver solicitudes de retiro | Aprobar o rechazar; el vendedor recibe aviso. |

---

## 2. Modelo relacional (MySQL Workbench)

### 2.1 Tablas nuevas

```sql
CREATE TABLE Notificacion (
  Id_notificacion INT AUTO_INCREMENT PRIMARY KEY,
  Id_usuario      INT NOT NULL,           -- FK → Usuario
  Titulo          VARCHAR(120) NOT NULL,
  Mensaje         TEXT NOT NULL,
  Enlace          VARCHAR(255),
  Fecha           DATETIME NOT NULL,
  Leida           TINYINT(1) NOT NULL DEFAULT 0
);

CREATE TABLE Reclamo (
  Id_reclamo   INT AUTO_INCREMENT PRIMARY KEY,
  Id_pedido    INT NOT NULL UNIQUE,       -- FK → Pedido (1 a 0..1)
  Motivo       VARCHAR(14) NOT NULL,      -- No_entregado, Defectuoso, Incompleto, Otro
  Descripcion  TEXT NOT NULL,
  Fecha        DATETIME NOT NULL,
  Estado       VARCHAR(12) NOT NULL,      -- Abierto, Reembolsado, Rechazado
  Respuesta    TEXT
);

CREATE TABLE Reporte_Producto (
  Id_reporte  INT AUTO_INCREMENT PRIMARY KEY,
  Id_prod     INT NOT NULL,               -- FK → Producto
  Id_clie     INT NOT NULL,               -- FK → Cliente
  Motivo      VARCHAR(12) NOT NULL,       -- Prohibido, Falso, Precio, Otro
  Detalle     TEXT,
  Fecha       DATETIME NOT NULL,
  Estado      VARCHAR(12) NOT NULL,       -- Abierto, Pausado, Descartado
  UNIQUE (Id_prod, Id_clie)
);
```

### 2.2 Columnas nuevas en tablas existentes

| Tabla | Columna | Tipo | Para qué |
|---|---|---|---|
| Usuario | Motivo_bloqueo | TEXT | Motivo registrado al bloquear |
| Vendedor | banco | VARCHAR(60) | Banco para retiros |
| Vendedor | cuenta_bancaria | VARCHAR(30) | Número de cuenta para retiros |
| Repartidor | Foto_Licencia | VARCHAR(255) | Licencia de conducción |
| Repartidor | Foto_Soat | VARCHAR(255) | SOAT |
| Producto | moderado | TINYINT(1) | Pausado por el administrador |
| Producto | motivo_moderacion | TEXT | Causa de la pausa |
| Pago | Estado | VARCHAR(12) | Aprobado, Anulado, Reembolsado |
| Envio | Codigo_paquete | VARCHAR(8) | Código impreso en la etiqueta (QR) |
| Envio | Intentos | SMALLINT | Intentos de entrega con novedad |
| Envio | Fecha_entrega | DATETIME | Momento de la entrega |

### 2.3 Columnas que ya existían en el código pero no aparecen en tu diagrama

| Tabla | Columnas |
|---|---|
| Cliente | Foto_perfil |
| Vendedor | verificado, nit_rut, rut_foto_url, saldo |
| Repartidor | Foto_Perfil, disponible |
| Producto | activo, categoria, mas_vendido, envio_gratis |
| Pedido | Codigo_entrega, Foto_entrega, Motivo_novedad |
| Envio | Estado_envio |
| Tabla `app_calificacion_opinionproducto` | Id_opinion, Comentario, Fecha, Id_prod_id → Producto, Id_clie_id → Cliente (comentarios del cliente, sin límite) |
| Tabla `app_calificacion_puntuacionproducto` | Id_puntuacion, Puntuacion, Fecha, Id_prod_id → Producto, Id_clie_id → Cliente (estrellas: una por cliente y producto) |
| Columna `Pedido.Fecha_confirmacion_cliente` | Momento en que el cliente confirma que recibió el pedido |
| Tabla `app_vendedor_retirodinero` | id, vendedor_id → Vendedor, monto, fecha, estado |

### 2.4 Relaciones que hay que corregir en el diagrama actual

- **Repartidor ↔ Vendedor** y **Repartidor ↔ Producto**: en el diagrama aparecen líneas entre estas tablas, pero no existen esas llaves foráneas. Bórralas.
- **Envio ↔ Producto**: tampoco existe; Envio solo se relaciona con **Pedido** (1 a 1) y **Repartidor** (N a 0..1).
- **Pedido ↔ Pago** es **1 a 1** (`Pedido.Id_pago` es único), no 1 a N.
- **Calificacion** se relaciona con **Pedido**, **Cliente** y **Repartidor**. No tiene relación con Vendedor.
- **Producto.Meto_pago_preferido** no se usa en la aplicación (siempre vale «Efectivo»). Puedes dejarla documentada como heredada o quitarla en una migración futura.

---

## 3. Diagrama de clases

### 3.1 Correcciones

- **Pago** está marcado como `<<Enum>>`, pero es una **clase** con atributos. Quita el estereotipo; la enumeración es su atributo `Estado` (Aprobado, Anulado, Reembolsado).
- **Cliente ◆— Producto (composición)** es incorrecta: el cliente no es dueño de los productos. La relación correcta es **Vendedor ◆— Producto (1 a 0..*)**. El cliente se relaciona con Producto a través de **Detalle_Pedido** y **OpinionProducto**.
- **Pedido ◇— Repartidor**: el repartidor se relaciona con **Envio**, no directamente con Pedido.
- **Servicio_Notificaciones** ahora tiene implementación: la clase **Notificacion** la realiza (línea punteada con triángulo hueco).
- **Administrador** no tiene la tabla de permisos que sugieren los métodos; su acceso se valida con el rol `TD = Administrador` y la clave privada.

### 3.2 Clases nuevas

```
Notificacion  (implementa Servicio_Notificaciones)
  - Id_notificacion: int
  - Titulo: string
  - Mensaje: string
  - Enlace: string
  - Fecha: DateTime
  - Leida: boolean
  + Recibir_Notificaciones()
  + Marcar_Leida()
  Usuario 1 ——— 0..* Notificacion

Reclamo
  - Id_reclamo: int
  - Motivo: enum (No_entregado, Defectuoso, Incompleto, Otro)
  - Descripcion: string
  - Fecha: DateTime
  - Estado: enum (Abierto, Reembolsado, Rechazado)
  - Respuesta: string
  + Abrir()
  + Resolver(decision, respuesta)
  Pedido 1 ——— 0..1 Reclamo

ReporteProducto
  - Id_reporte: int
  - Motivo: enum (Prohibido, Falso, Precio, Otro)
  - Detalle: string
  - Fecha: DateTime
  - Estado: enum (Abierto, Pausado, Descartado)
  Producto 1 ——— 0..* ReporteProducto ; Cliente 1 ——— 0..* ReporteProducto

OpinionProducto
  - Id_opinion: int
  - Comentario: string
  - Fecha: Date
  Producto 1 ——— 0..* OpinionProducto ; Cliente 1 ——— 0..* OpinionProducto

PuntuacionProducto
  - Id_puntuacion: int
  - Puntuacion: int (1..5)
  - Fecha: Date
  Producto 1 ——— 0..* PuntuacionProducto ; Cliente 1 ——— 0..* PuntuacionProducto
  (un cliente puntúa cada producto una sola vez)

RetiroDinero
  - id: int
  - monto: float
  - fecha: Date
  - estado: enum (Pendiente, Aprobado, Rechazado)
  Vendedor 1 ——— 0..* RetiroDinero
```

### 3.3 Atributos y métodos que cambian en clases existentes

| Clase | Agregar atributos | Agregar o ajustar métodos |
|---|---|---|
| Usuario | Motivo_bloqueo | Iniciar_Sesion(correo_o_celular, contraseña) |
| Cliente | Foto_perfil | Cancelar_Pedido(), Reportar_Producto(), Abrir_Reclamo(), Calificar_Producto() |
| Vendedor | verificado, nit_rut, saldo, banco, cuenta_bancaria | Confirmar_Pedido(), Rechazar_Pedido(), Generar_Etiqueta(), Solicitar_Retiro() |
| Repartidor | Foto_Licencia, Foto_Soat, disponible | Verificar_Codigo_Paquete(), Confirmar_Entrega(codigo, foto), Reportar_Novedad(motivo), Reintentar_Entrega() |
| Administrador | — | Bloquear_Usuario(motivo), Aprobar/Rechazar_Verificacion(motivo), Pausar_Publicacion(causa), Resolver_Disputa(), Resolver_Retiro(), Exportar_Reporte(desde, hasta), Ver_Ranking() |
| Producto | activo, categoria, mas_vendido, envio_gratis, moderado, motivo_moderacion | Disponible() |
| Pedido | Codigo_entrega, Foto_entrega, Motivo_novedad; Estado con Preparando | Cancelar() (devuelve stock), Cambiar_Estado() |
| Pago | Estado (Aprobado, Anulado, Reembolsado) | Anular(), Reembolsar() |
| Envio | Estado_envio, Codigo_paquete, Intentos, Fecha_entrega | Asignar_Repartidor() |

### 3.4 Estados del pedido (para un diagrama de estados opcional)

```
Pendiente (Recibido) ──confirmar──▶ Confirmado ──preparar──▶ Preparando ──etiqueta──▶ Listo
     │                                   │                                              │
     └──────────── cancelar ─────────────┘                          repartidor escanea QR
                        ▼                                                               ▼
                    Cancelado                                                       En_camino ──código del cliente──▶ Entregado
                                                                                      │   ▲
                                                                          novedad ────┘   └──── reintentar
```

---

## 4. Funciones que no se implementaron (y por qué)

| Historia | Motivo |
|---|---|
| Mapa con ubicación del repartidor en tiempo real (GPS) | Requiere una app móvil o un servicio de mapas de pago. Se usa la línea de tiempo y enlaces a Google Maps. |
| Recuperación de contraseña por SMS | Requiere un proveedor de SMS de pago. Se usa enlace por correo. |
| Pasarela de pagos real (tarjeta, PSE, Nequi) | El pago se registra pero no se cobra; integrar Wompi, ePayco o Mercado Pago requiere cuenta comercial. |
| Notificaciones push al celular | Las notificaciones son internas (campana) y algunas también llegan por correo. |
