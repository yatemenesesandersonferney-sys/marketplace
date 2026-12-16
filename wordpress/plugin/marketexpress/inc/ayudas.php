<?php
/**
 * Ayudas compartidas: dinero, fechas, iconos, sesión, avisos, seguridad de formularios y archivos.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/* ---------------------------------------------------------------------
 * Presentación
 * ------------------------------------------------------------------ */

function mx_iconos() {
	static $datos = null;
	if ( null === $datos ) {
		$datos = require MX_DIR . 'inc/iconos.php';
	}
	return $datos;
}

function mx_icono( $nombre, $clase = '' ) {
	$iconos = mx_iconos()['iconos'];
	$trazos = isset( $iconos[ $nombre ] ) ? $iconos[ $nombre ] : $iconos['info'];
	return '<svg class="ico ' . esc_attr( $clase ) . '" viewBox="0 0 24 24" aria-hidden="true" focusable="false">' . $trazos . '</svg>';
}

function mx_icono_campo( $nombre ) {
	$campos = mx_iconos()['campos'];
	return isset( $campos[ $nombre ] ) ? $campos[ $nombre ] : '';
}

function mx_tono( $estado ) {
	$tonos = mx_iconos()['tonos'];
	return isset( $tonos[ (string) $estado ] ) ? $tonos[ (string) $estado ] : 'gris';
}

function mx_cop( $valor ) {
	return '$' . number_format( round( (float) $valor ), 0, ',', '.' );
}

function mx_iniciales( $nombre ) {
	$partes = preg_split( '/\s+/', trim( (string) $nombre ), -1, PREG_SPLIT_NO_EMPTY );
	$texto  = '';
	foreach ( array_slice( $partes, 0, 2 ) as $parte ) {
		$texto .= mb_substr( $parte, 0, 1 );
	}
	return '' === $texto ? '?' : mb_strtoupper( $texto );
}

function mx_estrellas( $valor, $clase = '' ) {
	$puntaje = max( 0, min( 5, (float) $valor ) );
	$vacias  = str_repeat( '<svg class="ico" viewBox="0 0 24 24">' . mx_iconos()['iconos']['estrella'] . '</svg>', 5 );
	return sprintf(
		'<span class="estrellas %s" role="img" aria-label="%s de 5 estrellas"><span class="estrellas-base">%s</span><span class="estrellas-relleno" style="width:%d%%">%s</span></span>',
		esc_attr( $clase ),
		number_format( $puntaje, 1, ',', '' ),
		$vacias,
		round( $puntaje * 20 ),
		$vacias
	);
}

/** Gráfico de líneas SVG (sin JavaScript) para series diarias de dinero. */
function mx_grafico_lineas( $serie ) {
	$valores = array();
	foreach ( (array) $serie as $punto ) {
		$valores[] = (float) $punto['total'];
	}
	if ( ! $valores ) {
		return '';
	}
	list( $ancho, $alto, $izq, $der, $arriba, $abajo ) = array( 700, 220, 52, 12, 12, 30 );
	$util_x = $ancho - $izq - $der;
	$util_y = $alto - $arriba - $abajo;
	$maximo = max( $valores );
	$bruto  = ( $maximo ? $maximo : 1 ) / 4;
	$mag    = pow( 10, max( strlen( (string) (int) $bruto ) - 1, 0 ) );
	$div    = 10 * $mag;
	foreach ( array( 1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10 ) as $m ) {
		if ( $m * $mag >= $bruto ) {
			$div = $m * $mag;
			break;
		}
	}
	$tope = $maximo ? $div * 4 : 4000;
	$n    = count( $valores );
	$x    = function ( $i ) use ( $izq, $util_x, $n ) {
		return $izq + $util_x * $i / max( $n - 1, 1 );
	};
	$y    = function ( $v ) use ( $arriba, $util_y, $tope ) {
		return $arriba + $util_y - ( $v / $tope ) * $util_y;
	};
	$f    = function ( $v ) {
		return number_format( $v, 1, '.', '' );
	};
	$puntos = array();
	foreach ( $valores as $i => $v ) {
		$puntos[] = $f( $x( $i ) ) . ',' . $f( $y( $v ) );
	}
	$puntos = implode( ' ', $puntos );
	$base   = $arriba + $util_y;
	$svg    = "<svg class=\"grafico-lineas\" viewBox=\"0 0 $ancho $alto\" role=\"img\" aria-label=\"Ventas de los últimos $n días\">";
	for ( $k = 0; $k < 5; $k++ ) {
		$valor = $tope * $k / 4;
		$yy    = $y( $valor );
		if ( $tope >= 4000 ) {
			$miles = $valor / 1000;
			$txt   = '$' . number_format( $miles, floor( $miles ) == $miles ? 0 : 1, ',', '.' ) . 'k'; // phpcs:ignore
		} else {
			$txt = mx_cop( $valor );
		}
		$svg .= sprintf( '<line class="gl-guia" x1="%d" x2="%d" y1="%s" y2="%s"/>', $izq, $ancho - $der, $f( $yy ), $f( $yy ) );
		$svg .= sprintf( '<text class="gl-eje" x="%d" y="%s" text-anchor="end">%s</text>', $izq - 8, $f( $yy + 4 ), $txt );
	}
	$svg .= sprintf( '<polygon class="gl-area" points="%s,%s %s %s,%s"/>', $f( $x( 0 ) ), $base, $puntos, $f( $x( $n - 1 ) ), $base );
	$svg .= "<polyline class=\"gl-linea\" points=\"$puntos\"/>";
	foreach ( $valores as $i => $v ) {
		$dia  = mx_fecha( $serie[ $i ]['fecha'], 'D' );
		$svg .= sprintf( '<circle class="gl-punto%s" cx="%s" cy="%s" r="4"><title>%s %s</title></circle>', $i === $n - 1 ? ' gl-hoy' : '', $f( $x( $i ) ), $f( $y( $v ) ), $dia, mx_cop( $v ) );
		$svg .= sprintf( '<text class="gl-eje" x="%s" y="%d" text-anchor="middle">%s</text>', $f( $x( $i ) ), $alto - 8, $dia );
	}
	return $svg . '</svg>';
}

/* ---------------------------------------------------------------------
 * Fechas (siempre en hora de Colombia)
 * ------------------------------------------------------------------ */

function mx_zona() {
	return new DateTimeZone( 'America/Bogota' );
}
function mx_ahora() {
	return ( new DateTime( 'now', mx_zona() ) )->format( 'Y-m-d H:i:s' );
}
function mx_hoy() {
	return substr( mx_ahora(), 0, 10 );
}
function mx_dia( $desde, $dias ) {
	return ( new DateTime( $desde, mx_zona() ) )->modify( ( $dias >= 0 ? '+' : '' ) . $dias . ' days' )->format( 'Y-m-d' );
}

function mx_fecha( $valor, $formato ) {
	if ( ! $valor ) {
		return '';
	}
	$fecha   = new DateTime( (string) $valor, mx_zona() );
	$dias    = array( 'domingo', 'lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado' );
	$meses   = array( 1 => 'enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre' );
	$salida  = '';
	$formato = null === $formato ? 'j \d\e F \d\e Y' : $formato;
	for ( $i = 0, $n = strlen( $formato ); $i < $n; $i++ ) {
		$c = $formato[ $i ];
		if ( '\\' === $c ) {
			$salida .= ++$i < $n ? $formato[ $i ] : '';
		} elseif ( 'l' === $c || 'D' === $c ) {
			$dia     = $dias[ (int) $fecha->format( 'w' ) ];
			$salida .= 'D' === $c ? mb_substr( $dia, 0, 3 ) : $dia;
		} elseif ( 'F' === $c || 'M' === $c ) {
			$mes     = $meses[ (int) $fecha->format( 'n' ) ];
			$salida .= 'M' === $c ? ucfirst( substr( $mes, 0, 3 ) ) : $mes;
		} else {
			$salida .= $fecha->format( $c );
		}
	}
	return $salida;
}

/** «3 horas, 5 minutos» desde una fecha. */
function mx_hace( $valor ) {
	if ( ! $valor ) {
		return '';
	}
	$resta    = max( 0, time() - ( new DateTime( (string) $valor, mx_zona() ) )->getTimestamp() );
	$unidades = array(
		array( 31536000, 'año', 'años' ),
		array( 2592000, 'mes', 'meses' ),
		array( 604800, 'semana', 'semanas' ),
		array( 86400, 'día', 'días' ),
		array( 3600, 'hora', 'horas' ),
		array( 60, 'minuto', 'minutos' ),
	);
	foreach ( $unidades as $i => $u ) {
		$cuantas = intdiv( $resta, $u[0] );
		if ( $cuantas ) {
			$texto = $cuantas . ' ' . ( 1 === $cuantas ? $u[1] : $u[2] );
			if ( isset( $unidades[ $i + 1 ] ) ) {
				$sig  = $unidades[ $i + 1 ];
				$mas  = intdiv( $resta % $u[0], $sig[0] );
				$texto .= $mas ? ', ' . $mas . ' ' . ( 1 === $mas ? $sig[1] : $sig[2] ) : '';
			}
			return $texto;
		}
	}
	return '0 minutos';
}

/* ---------------------------------------------------------------------
 * Sesión, avisos y protección de formularios
 * ------------------------------------------------------------------ */

function mx_iniciar_sesion_php() {
	if ( PHP_SESSION_ACTIVE === session_status() ) {
		return;
	}
	session_name( 'mx_sesion' );
	session_set_cookie_params(
		array(
			'lifetime' => 14 * DAY_IN_SECONDS,
			'path'     => mx_base() . '/',
			'secure'   => is_ssl(),
			'httponly' => true,
			'samesite' => 'Lax',
		)
	);
	ini_set( 'session.gc_maxlifetime', (string) ( 14 * DAY_IN_SECONDS ) ); // phpcs:ignore
	ini_set( 'session.use_strict_mode', '1' ); // phpcs:ignore
	session_start();
}

function mx_sesion( $clave, $defecto = null ) {
	return isset( $_SESSION[ $clave ] ) ? $_SESSION[ $clave ] : $defecto;
}

function mx_csrf() {
	if ( empty( $_SESSION['csrf'] ) ) {
		$_SESSION['csrf'] = bin2hex( random_bytes( 24 ) );
	}
	return $_SESSION['csrf'];
}

function mx_csrf_valido() {
	$enviado = isset( $_POST['csrfmiddlewaretoken'] ) ? (string) wp_unslash( $_POST['csrfmiddlewaretoken'] ) : '';
	return '' !== $enviado && ! empty( $_SESSION['csrf'] ) && hash_equals( $_SESSION['csrf'], $enviado );
}

/** Aviso flotante para la siguiente pantalla: success, error o info. */
function mx_aviso( $tipo, $texto ) {
	$_SESSION['avisos'][] = array( $tipo, $texto );
}

/** Mensaje con la forma que esperan las plantillas. */
class MX_Aviso {
	public $tags;
	private $texto;
	public function __construct( $tags, $texto ) {
		$this->tags  = $tags;
		$this->texto = $texto;
	}
	public function __toString() {
		return $this->texto;
	}
}

function mx_tomar_avisos() {
	$avisos = array();
	foreach ( mx_sesion( 'avisos', array() ) as $a ) {
		$avisos[] = new MX_Aviso( $a[0], $a[1] );
	}
	unset( $_SESSION['avisos'] );
	return $avisos;
}

/** Valor de un formulario, sin espacios a los lados. */
function mx_post( $clave, $defecto = '' ) {
	return isset( $_POST[ $clave ] ) && is_string( $_POST[ $clave ] ) ? trim( wp_unslash( $_POST[ $clave ] ) ) : $defecto; // phpcs:ignore
}
function mx_get( $clave, $defecto = '' ) {
	return isset( $_GET[ $clave ] ) && is_string( $_GET[ $clave ] ) ? trim( wp_unslash( $_GET[ $clave ] ) ) : $defecto; // phpcs:ignore
}
function mx_es_post() {
	return 'POST' === $_SERVER['REQUEST_METHOD'];
}

/* ---------------------------------------------------------------------
 * Navegación
 * ------------------------------------------------------------------ */

/** Carpeta donde vive WordPress, por ejemplo «/web/wp/wordpress». */
function mx_base() {
	return untrailingslashit( (string) wp_parse_url( home_url(), PHP_URL_PATH ) );
}

function mx_ir( $destino ) {
	nocache_headers();
	wp_safe_redirect( $destino );
	exit;
}
function mx_redir( $nombre, ...$args ) {
	mx_ir( mx_url( $nombre, ...$args ) );
}

/** Solo acepta regresar a una página de este mismo sitio. */
function mx_destino_seguro( $destino ) {
	$base = mx_base() . '/';
	return is_string( $destino ) && 0 === strpos( $destino, $base )
		&& 0 !== strpos( $destino, '//' ) && ! preg_match( '/[\\\\\x00-\x1f]/', $destino );
}
function mx_volver( $por_defecto, ...$args ) {
	$destino = mx_post( 'next' );
	if ( mx_destino_seguro( $destino ) ) {
		mx_ir( $destino );
	}
	mx_redir( $por_defecto, ...$args );
}

/* ---------------------------------------------------------------------
 * Archivos: fotos públicas y documentos privados
 * ------------------------------------------------------------------ */

function mx_dir_medios() {
	$u = wp_upload_dir( null, false );
	return $u['basedir'] . '/marketexpress/';
}
function mx_url_medios() {
	$u = wp_upload_dir( null, false );
	return (string) wp_parse_url( $u['baseurl'], PHP_URL_PATH ) . '/marketexpress/';
}
function mx_dir_privado() {
	return defined( 'MX_PRIVATE_MEDIA_ROOT' ) ? trailingslashit( MX_PRIVATE_MEDIA_ROOT ) : WP_CONTENT_DIR . '/mx-privado/';
}

/** Crea la carpeta privada y la cierra al navegador. */
function mx_preparar_privado() {
	$dir = mx_dir_privado();
	wp_mkdir_p( $dir . 'verificacion' );
	if ( ! is_file( $dir . '.htaccess' ) ) {
		file_put_contents( $dir . '.htaccess', "Require all denied\n" ); // phpcs:ignore
		file_put_contents( $dir . 'index.php', "<?php // Carpeta privada.\n" ); // phpcs:ignore
	}
	return $dir;
}

/** Revisa tamaño, extensión y contenido real de una imagen. Devuelve el error o ''. */
function mx_error_imagen( $archivo ) {
	if ( UPLOAD_ERR_INI_SIZE === $archivo['error'] || UPLOAD_ERR_FORM_SIZE === $archivo['error'] || $archivo['size'] > 5 * 1024 * 1024 ) {
		return 'La imagen no puede superar los 5 MB.';
	}
	if ( UPLOAD_ERR_OK !== $archivo['error'] || ! is_uploaded_file( $archivo['tmp_name'] ) ) {
		return 'El archivo no es una imagen válida.';
	}
	if ( ! in_array( mx_extension( $archivo['name'] ), array( 'jpg', 'jpeg', 'png', 'webp' ), true ) ) {
		return 'Usa una imagen JPG, PNG o WEBP.';
	}
	$datos = @getimagesize( $archivo['tmp_name'] ); // phpcs:ignore
	if ( ! $datos ) {
		return 'El archivo no es una imagen válida.';
	}
	return in_array( $datos[2], array( IMAGETYPE_JPEG, IMAGETYPE_PNG, IMAGETYPE_WEBP ), true ) ? '' : 'Usa una imagen JPG, PNG o WEBP.';
}
function mx_extension( $nombre ) {
	return strtolower( pathinfo( (string) $nombre, PATHINFO_EXTENSION ) );
}

/** Guarda una foto pública y devuelve su ruta, por ejemplo «productos/uuid.jpg». */
function mx_guardar_foto( $archivo, $carpeta ) {
	$ruta = $carpeta . '/' . wp_generate_uuid4() . '.' . mx_extension( $archivo['name'] );
	wp_mkdir_p( dirname( mx_dir_medios() . $ruta ) );
	return move_uploaded_file( $archivo['tmp_name'], mx_dir_medios() . $ruta ) ? $ruta : '';
}

/** Guarda un documento de verificación: solo lo puede ver un administrador. */
function mx_guardar_documento( $archivo ) {
	$uuid = wp_generate_uuid4();
	$dir  = mx_preparar_privado();
	if ( ! move_uploaded_file( $archivo['tmp_name'], $dir . 'verificacion/' . $uuid . '.' . mx_extension( $archivo['name'] ) ) ) {
		return '';
	}
	return $uuid;
}

/** Foto pública con la forma que esperan las plantillas: {{ producto.Foto_url.url }}. */
class MX_Archivo {
	public $name;
	public $url;
	public function __construct( $ruta ) {
		$this->name = $ruta;
		$this->url  = mx_url_medios() . $ruta;
	}
	public function __toString() {
		return $this->name;
	}
}

/** Servidor de pruebas en este PC. */
function mx_es_local() {
	return in_array( wp_parse_url( home_url(), PHP_URL_HOST ), array( 'localhost', '127.0.0.1', '::1' ), true );
}

/**
 * Envía un correo. En localhost XAMPP no puede enviar correos, así que se guardan
 * en el archivo privado correos.log, salvo que haya un SMTP configurado.
 */
function mx_correo( $para, $asunto, $mensaje ) {
	if ( mx_es_local() && ! has_action( 'phpmailer_init' ) ) {
		$linea = '[' . mx_ahora() . "] Para: $para\nAsunto: $asunto\n$mensaje\n\n";
		return false !== file_put_contents( mx_preparar_privado() . 'correos.log', $linea, FILE_APPEND | LOCK_EX ); // phpcs:ignore
	}
	return wp_mail( $para, $asunto, $mensaje );
}
