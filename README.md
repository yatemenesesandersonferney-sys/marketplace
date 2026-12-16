# MarketExpress

> **Versión actual: WordPress.** El proyecto final es el plugin que está en la carpeta
> [`wordpress`](wordpress), con sus pasos de instalación. El resto del repositorio es la
> primera versión, hecha en Django, que se conserva como referencia.

MarketExpress es una aplicación Django con cuentas `Cliente`, `Vendedor`,
`Repartidor` y `Administrador`. El registro de vendedores y repartidores crea
cuentas pendientes; un administrador debe aprobarlas antes de habilitar sus
paneles.

## Configuración

El proyecto usa SQLite (`db.sqlite3`) por defecto, sesiones Django y el sistema
de hash de contraseñas de Django. Las fotos de perfil se guardan bajo
`MEDIA_ROOT`; las imágenes del RUT y del documento de identidad van a
`PRIVATE_MEDIA_ROOT`, fuera de `MEDIA_URL`. La base de datos conserva las rutas
de acceso a los archivos; el endpoint de documentos solo las entrega a un
administrador autenticado y autorizado.

Variables disponibles (ver `.env.example`):

| Variable | Uso | Valor local |
|---|---|---|
| `DJANGO_DEBUG` | Modo Django; en producción debe ser `False` | `True` |
| `DJANGO_SECRET_KEY` | Clave de firma, obligatoria en producción | Reemplazar por una clave aleatoria |
| `DJANGO_ALLOWED_HOSTS` | Hosts separados por comas | `localhost,127.0.0.1` |
| `ADMIN_ACCESS_CODE` | Código adicional requerido para abrir el panel administrativo | `56071` solo en desarrollo |
| `PRIVATE_MEDIA_ROOT` | Carpeta privada para documentos de verificación | `private_media` |

En Windows PowerShell, configura variables para la sesión actual antes de
arrancar el servidor, por ejemplo:

```powershell
$env:DJANGO_DEBUG = "True"
$env:DJANGO_SECRET_KEY = "una-clave-local-larga-y-aleatoria"
$env:ADMIN_ACCESS_CODE = "56071"
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py runserver
```

También puedes copiar `.env.example` como `.env`: el proyecto lo carga
automáticamente (las variables del sistema tienen prioridad).

Instala las dependencias con:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Despliegue en producción

El proyecto incluye lo necesario para plataformas tipo Render, Railway o un
servidor Linux con Gunicorn:

| Archivo | Función |
|---|---|
| `requirements.txt` | Dependencias fijadas (Django, Gunicorn, WhiteNoise, psycopg) |
| `build.sh` | Instala dependencias, ejecuta `collectstatic` y `migrate` |
| `Procfile` | Arranca Gunicorn con `pr_marketplace.wsgi` |
| `.python-version` | Versión de Python (3.14) |

Variables mínimas en producción:

| Variable | Ejemplo |
|---|---|
| `DJANGO_DEBUG` | `False` |
| `DJANGO_SECRET_KEY` | Generar con `python -c "import secrets; print(secrets.token_urlsafe(50))"` |
| `DJANGO_ALLOWED_HOSTS` | `midominio.com,www.midominio.com` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | `https://midominio.com,https://www.midominio.com` |
| `ADMIN_ACCESS_CODE` | Código privado |
| `DATABASE_URL` | `postgres://usuario:clave@host:5432/marketexpress` (recomendado) |
| `DJANGO_SERVE_MEDIA` | `True` si no hay Nginx sirviendo `/media/` |

Con `DJANGO_DEBUG=False` el proyecto activa redirección a HTTPS, cookies
seguras, HSTS y confía en el encabezado `X-Forwarded-Proto` del proxy. Los
archivos estáticos se comprimen y versionan con WhiteNoise; las páginas de
error 400, 403, 404 y 500 son propias. Los registros salen por consola.

Pasos:

```bash
./build.sh
gunicorn pr_marketplace.wsgi:application --bind 0.0.0.0:8000
python manage.py createsuperuser
python manage.py check --deploy
```

`MEDIA_ROOT` y `PRIVATE_MEDIA_ROOT` deben vivir en un disco persistente (en
Render/Railway, un volumen montado). El directorio privado nunca debe
exponerse desde el servidor web. Para recuperar contraseñas por correo,
configura `DJANGO_EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend`
y las variables `DJANGO_EMAIL_*`.

### Publicar gratis en Render

El archivo `render.yaml` crea la base de datos PostgreSQL y el servicio web en
el plan gratuito:

1. Entra a [render.com](https://render.com) con tu cuenta de GitHub.
2. **New → Blueprint** y elige este repositorio y la rama a publicar.
3. Render pide un solo valor: `ADMIN_ACCESS_CODE` (la clave del escudo rojo).
4. Al terminar, la aplicación queda en `https://marketexpress.onrender.com`
   (o el nombre que Render asigne). El dominio se agrega solo a
   `ALLOWED_HOSTS` y `CSRF_TRUSTED_ORIGINS`.

Limitaciones del plan gratuito: el servicio se suspende tras 15 minutos sin
visitas (la primera carga tarda cerca de un minuto), la base de datos gratuita
vence a los 30 días y las fotos que suban los usuarios se pierden al
reiniciar, porque no hay disco persistente. El catálogo de demostración se
vuelve a cargar con sus fotos en cada despliegue (`SEMBRAR_CATALOGO=true`).

## Funcionalidades por rol

- **Cliente:** catálogo con filtros y autocompletado, detalle con calificaciones,
  carrito, pago (efectivo, tarjeta, transferencia, Nequi), seguimiento con línea de
  tiempo, confirmación de que recibió el pedido, cancelación de pedidos, reclamos,
  reportes de publicaciones y calificación del repartidor. Por producto da sus
  estrellas una sola vez y puede dejar los comentarios que quiera.
- **Vendedor:** panel con métricas, confirmación y preparación de pedidos, etiqueta
  de envío con código QR, catálogo, finanzas con cuenta bancaria y retiros.
- **Repartidor:** disponibilidad, aceptación de rutas, verificación del paquete por
  QR, entrega con código del cliente y foto, novedades con reintento y ganancias.
- **Administrador:** métricas y ranking, usuarios (bloqueo con motivo),
  verificaciones, moderación, disputas con reembolso, retiros y exportación a Excel.
- **Todos:** notificaciones internas (campana) y por correo en los eventos clave.

Los cambios frente a las historias de usuario y los diagramas están en
[`docs/ACTUALIZACION_DOCUMENTOS.md`](docs/ACTUALIZACION_DOCUMENTOS.md).

## Registro e inicio de sesión

- Registro: `http://127.0.0.1:8000/register/` (pestañas Cliente, Vendedor y
  Repartidor).
- Inicio de sesión: `http://127.0.0.1:8000/login/`.
- Salir: botón de cierre de sesión; el endpoint acepta solo `POST`.
- Clientes quedan activos y entran al inicio (`/`).
- Vendedores y repartidores quedan `Pendiente`; el acceso se deniega hasta la
  aprobación administrativa.
- Los documentos de verificación aceptan JPG, PNG y WEBP de hasta 5 MB.
  Los celulares se normalizan a diez dígitos colombianos.

## Aprobación administrativa y prueba manual

1. Aplica las migraciones y crea un administrador:

   ```powershell
   .\venv\Scripts\python.exe manage.py migrate
   .\venv\Scripts\python.exe manage.py createsuperuser
   ```

2. Abre `/register/?role=vendedor`. Registra negocio, dirección, correo,
   contraseña y una imagen del RUT. Se confirma el envío y la sesión no se
   activa todavía.
3. Abre `/register/?role=repartidor`. Registra nombre, celular, correo,
   contraseña, documento, vehículo y placa cuando aplique.
4. Inicia sesión con una cuenta de cliente o de administrador y toca el escudo
   rojo de la cabecera. Ingresa el `ADMIN_ACCESS_CODE`; en “Solicitudes pendientes”, aprueba cada cuenta.
   La acción actualiza el perfil y el estado de usuario a `Activo`.
5. Inicia sesión con el vendedor: debe entrar a `/vendedor/`. Comprueba resumen,
   catálogo, pedidos y edición de negocio. Cada consulta y cambio de producto o
   pedido se limita al vendedor de la sesión.
6. Inicia sesión con el repartidor: debe entrar a `/repartidor/`. Activa la
   disponibilidad, acepta un pedido listo y actualiza la entrega. Los pedidos
   disponibles se refrescan cada 10 segundos; una actualización condicional de
   base de datos evita que dos repartidores acepten el mismo envío.
7. Prueba que una cuenta pendiente recibe el aviso de revisión y que un usuario
   de otro rol es redirigido a su propio panel.

## Esquema y migraciones

El esquema de producción es el que define Django en los modelos y migraciones;
las tablas conservan nombres y columnas heredados (`Usuario`, `Vendedor`,
`Repartidor`, `Producto`, `Pedido`, entre otras). Ejecuta `migrate` en vez de
crear tablas paralelas manualmente. Las migraciones nuevas añaden la URL del RUT
del vendedor, la foto de perfil del repartidor y el estado `Preparando` al flujo
de pedidos.

El SQL efectivo para cada motor se obtiene con:

```powershell
.\venv\Scripts\python.exe manage.py sqlmigrate app_vendedor 0003
.\venv\Scripts\python.exe manage.py sqlmigrate app_repartidor 0003
.\venv\Scripts\python.exe manage.py sqlmigrate app_pedido 0003
```

En términos relacionales, `Usuario` es la tabla de identidad y rol; `Cliente`,
`Vendedor` y `Repartidor` tienen una relación uno-a-uno con ella. `Producto`
pertenece a un único vendedor; `Detalle_Pedido` relaciona productos con
pedidos; `Envio` vincula un pedido con cero o un repartidor. Los guards Django
validan sesión, estado y rol en cada vista mutadora o de panel, y todas las
consultas operativas se acotan al perfil del usuario autenticado.

## Verificación automatizada

```powershell
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\python.exe manage.py test app_usuario app_vendedor app_repartidor app_producto app_administrador
```
