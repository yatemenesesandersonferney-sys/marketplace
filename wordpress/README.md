# MarketExpress en WordPress

La misma tienda del proyecto original en Django, hecha como un plugin propio de WordPress.

## Qué hay aquí

| Carpeta | Contenido |
|---|---|
| `plugin/marketexpress` | El plugin: modelos, vistas, reglas, plantillas, estilos y catálogo de ejemplo |
| `pruebas` | Guion que recorre la página con los cuatro roles |

## Requisitos

- WordPress 7.2
- PHP 8.2
- MySQL o MariaDB 10.4 (por ejemplo, con XAMPP)

## Instalación

1. Instala WordPress.
2. Copia `plugin/marketexpress` en `wp-content/plugins/`.
3. En WordPress entra a **Plugins** y activa **MarketExpress**. Se crean las tablas, los roles y el catálogo de ejemplo.
4. En **Ajustes → Enlaces permanentes** elige **Nombre de la entrada**.
5. Define la clave del panel de administración en el menú **MarketExpress** del escritorio, o en `wp-config.php`:

```php
define( 'MX_ADMIN_ACCESS_CODE', 'escribe-aquí-tu-clave' );
```

Sin esa clave nadie puede entrar al panel de administración.

## Antes de publicar en internet

- Activar HTTPS.
- Configurar el correo (SMTP). En localhost los correos se guardan en un archivo y no se envían.
- Programar el respaldo automático.
- No usar cuentas de prueba.

## Pruebas

Crean y modifican datos: úsalas solo en una copia local, con respaldo. Cambia las rutas del comienzo de `probar.py` si tu instalación es distinta.

```powershell
$env:MX_CLAVE_ADMIN = "la-clave-del-panel"
python wordpress/pruebas/probar.py
```
