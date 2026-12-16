<?php
/**
 * Rutas y permisos. Las direcciones y sus nombres son los mismos del proyecto original.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/** nombre => [dirección, función, solo_post]. {id} es un número; {token} y {uid}, texto corto. */
function mx_rutas() {
	return array(
		'inicio_principal'                   => array( '', 'mx_v_catalogo' ),
		'catalogo'                           => array( 'catalogo/', 'mx_v_catalogo' ),
		'login'                              => array( 'login/', 'mx_v_login' ),
		'register'                           => array( 'register/', 'mx_v_registro' ),
		'logout'                             => array( 'logout/', 'mx_v_logout', true ),

		'usuario:inicio_usuario'             => array( 'usuario/', 'mx_v_login' ),
		'usuario:login'                      => array( 'usuario/ingresar/', 'mx_v_login' ),
		'usuario:registro'                   => array( 'usuario/registro/', 'mx_v_registro' ),
		'usuario:archivo_privado'            => array( 'usuario/documentos/{token}/', 'mx_v_archivo_privado' ),
		'usuario:logout'                     => array( 'usuario/salir/', 'mx_v_logout', true ),
		'usuario:recuperar'                  => array( 'usuario/recuperar/', 'mx_v_recuperar' ),
		'usuario:restablecer'                => array( 'usuario/restablecer/{uid}/{token}/', 'mx_v_restablecer' ),

		'cliente:inicio'                     => array( 'cliente/', 'mx_v_catalogo' ),
		'cliente:registro'                   => array( 'cliente/registro/', 'mx_v_registro' ),
		'cliente:detalle_producto'           => array( 'cliente/producto/{id}/', 'mx_v_detalle_producto' ),
		'cliente:pedidos'                    => array( 'cliente/pedidos/', 'mx_v_mis_pedidos' ),
		'cliente:perfil'                     => array( 'cliente/perfil/', 'mx_v_mi_perfil' ),
		'cliente:editar_perfil'              => array( 'cliente/perfil/editar/', 'mx_v_editar_perfil_cliente' ),
		'cliente:carrito'                    => array( 'cliente/carrito/', 'mx_v_carrito' ),
		'cliente:agregar_carrito'            => array( 'cliente/carrito/agregar/{id}/', 'mx_v_agregar_carrito', true ),
		'cliente:cambiar_cantidad'           => array( 'cliente/carrito/cantidad/{id}/{accion}/', 'mx_v_cambiar_cantidad', true ),
		'cliente:eliminar_carrito'           => array( 'cliente/carrito/eliminar/{id}/', 'mx_v_eliminar_carrito', true ),
		'cliente:sugerencias'                => array( 'cliente/sugerencias/', 'mx_v_sugerencias' ),
		'cliente:favorito'                   => array( 'cliente/favorito/{id}/', 'mx_v_favorito', true ),
		'cliente:cancelar_pedido'            => array( 'cliente/pedido/{id}/cancelar/', 'mx_v_cancelar_pedido', true ),
		'cliente:abrir_reclamo'              => array( 'cliente/pedido/{id}/reclamo/', 'mx_v_abrir_reclamo', true ),
		'cliente:confirmar_recibido'         => array( 'cliente/pedido/{id}/recibido/', 'mx_v_confirmar_recibido', true ),
		'cliente:reportar_producto'          => array( 'cliente/producto/{id}/reportar/', 'mx_v_reportar_producto', true ),
		'cliente:checkout'                   => array( 'cliente/checkout/', 'mx_v_checkout' ),
		'cliente:confirmar_pago'             => array( 'cliente/checkout/confirmar/', 'mx_v_confirmar_pago', true ),
		'cliente:pedido_confirmado'          => array( 'cliente/pedido/{id}/confirmado/', 'mx_v_pedido_confirmado' ),
		'cliente:seguimiento_pedido'         => array( 'cliente/pedido/{id}/seguimiento/', 'mx_v_seguimiento' ),
		'cliente:opinar_producto'            => array( 'cliente/producto/{id}/opinar/', 'mx_v_opinar_producto', true ),

		'vendedor:inicio'                    => array( 'vendedor/', 'mx_v_vendedor' ),
		'vendedor:editar_negocio'            => array( 'vendedor/negocio/editar/', 'mx_v_editar_negocio' ),
		'vendedor:pedidos'                   => array( 'vendedor/pedidos/', 'mx_v_pedidos_vendedor' ),
		'vendedor:etiqueta'                  => array( 'vendedor/pedido/{id}/etiqueta/', 'mx_v_etiqueta' ),
		'vendedor:solicitar_retiro'          => array( 'vendedor/finanzas/', 'mx_v_retiro' ),
		'vendedor:marcar_pedido_listo'       => array( 'vendedor/pedido/{id}/listo/', 'mx_v_marcar_pedido', true ),

		'producto:inicio'                    => array( 'producto/', 'mx_v_productos' ),
		'producto:publicar'                  => array( 'producto/nuevo/', 'mx_v_publicar_producto' ),
		'producto:editar'                    => array( 'producto/{id}/editar/', 'mx_v_editar_producto' ),
		'producto:cambiar_publicacion'       => array( 'producto/{id}/publicacion/', 'mx_v_cambiar_publicacion', true ),
		'producto:eliminar'                  => array( 'producto/{id}/eliminar/', 'mx_v_eliminar_producto', true ),

		'repartidor:inicio'                  => array( 'repartidor/', 'mx_v_repartidor' ),
		'repartidor:editar_perfil'           => array( 'repartidor/perfil/editar/', 'mx_v_editar_perfil_repartidor' ),
		'repartidor:disponibilidad'          => array( 'repartidor/disponibilidad/', 'mx_v_disponibilidad', true ),
		'repartidor:aceptar_envio'           => array( 'repartidor/envio/{id}/aceptar/', 'mx_v_aceptar_envio', true ),
		'repartidor:actualizar_estado'       => array( 'repartidor/envio/{id}/estado/', 'mx_v_estado_envio', true ),

		'calificacion:inicio'                => array( 'calificacion/', 'mx_v_calificaciones' ),
		'calificacion:crear'                 => array( 'calificacion/pedido/{id}/nueva/', 'mx_v_calificar' ),

		'notificacion:lista'                 => array( 'notificaciones/', 'mx_v_notificaciones' ),
		'notificacion:abrir'                 => array( 'notificaciones/{id}/', 'mx_v_abrir_notificacion' ),
		'notificacion:marcar_todas'          => array( 'notificaciones/leidas/', 'mx_v_marcar_leidas', true ),

		'administrador:acceso'               => array( 'administrador/acceso/', 'mx_v_acceso_admin' ),
		'administrador:salir'                => array( 'administrador/salir/', 'mx_v_salir_admin', true ),
		'administrador:inicio'               => array( 'administrador/', 'mx_v_admin' ),
		'administrador:usuarios'             => array( 'administrador/usuarios/', 'mx_v_admin_usuarios' ),
		'administrador:cambiar_estado_usuario' => array( 'administrador/usuario/{id}/estado/', 'mx_v_admin_estado_usuario', true ),
		'administrador:verificaciones'       => array( 'administrador/verificaciones/', 'mx_v_admin_verificaciones' ),
		'administrador:verificar_vendedor'   => array( 'administrador/vendedor/{id}/verificar/', 'mx_v_admin_verificar_vendedor', true ),
		'administrador:verificar_repartidor' => array( 'administrador/repartidor/{id}/verificar/', 'mx_v_admin_verificar_repartidor', true ),
		'administrador:moderacion'           => array( 'administrador/moderacion/', 'mx_v_admin_moderacion' ),
		'administrador:moderar_producto'     => array( 'administrador/producto/{id}/moderar/', 'mx_v_admin_moderar', true ),
		'administrador:disputas'             => array( 'administrador/disputas/', 'mx_v_admin_disputas' ),
		'administrador:resolver_reclamo'     => array( 'administrador/reclamo/{id}/resolver/', 'mx_v_admin_resolver_reclamo', true ),
		'administrador:retiros'              => array( 'administrador/retiros/', 'mx_v_admin_retiros' ),
		'administrador:resolver_retiro'      => array( 'administrador/retiro/{id}/resolver/', 'mx_v_admin_resolver_retiro', true ),
		'administrador:actualizar_estado_pedido' => array( 'administrador/pedido/{id}/estado/', 'mx_v_admin_estado_pedido', true ),
		'administrador:reportes'             => array( 'administrador/reportes/', 'mx_v_admin_reportes' ),
		'administrador:exportar_reporte'     => array( 'administrador/reportes/exportar/', 'mx_v_admin_exportar' ),
		'administrador:banner'               => array( 'administrador/banner/', 'mx_v_admin_banner' ),

		'pedido:inicio'                      => array( 'pedido/', 'mx_v_admin_pedidos' ),
		'detalle_pedido:inicio'              => array( 'detalle-pedido/{id}/', 'mx_v_admin_detalle_pedido' ),
		'envio:inicio'                       => array( 'envio/', 'mx_v_admin_envios' ),
		'pago:inicio'                        => array( 'pago/', 'mx_v_admin_pagos' ),
	);
}

/** Dirección de una pantalla por su nombre. */
function mx_url( $nombre, ...$args ) {
	$rutas = mx_rutas();
	if ( ! isset( $rutas[ $nombre ] ) ) {
		throw new RuntimeException( "Ruta desconocida: $nombre" );
	}
	$ruta = preg_replace_callback(
		'/\{[a-z]+\}/',
		function () use ( &$args ) {
			return rawurlencode( (string) array_shift( $args ) );
		},
		$rutas[ $nombre ][0]
	);
	return mx_base() . '/' . $ruta;
}

/* ---------------------------------------------------------------------
 * Usuario actual y permisos
 * ------------------------------------------------------------------ */

function mx_usuario() {
	$id = get_current_user_id();
	$u  = $id ? MX_Usuario::obtener( $id ) : null;
	return $u ? $u : new MX_Anonimo();
}

const MX_DESTINOS = array(
	'Cliente'       => 'inicio_principal',
	'Vendedor'      => 'vendedor:inicio',
	'Repartidor'    => 'repartidor:inicio',
	'Administrador' => 'administrador:inicio',
);

function mx_cerrar_sesion() {
	wp_logout();
	wp_set_current_user( 0 );
	$_SESSION = array();
	session_regenerate_id( true );
}

/** Cualquier rol con la cuenta activa. */
function mx_exigir_sesion() {
	$u = mx_usuario();
	if ( ! $u->is_authenticated ) {
		mx_ir( mx_url( 'usuario:login' ) . '?next=' . rawurlencode( mx_ruta_actual() ) );
	}
	if ( 'Activo' !== $u->Estado ) {
		$pendiente = 'Pendiente' === $u->Estado;
		mx_cerrar_sesion();
		mx_aviso( 'error', $pendiente ? 'Tu cuenta está en revisión. Te avisaremos cuando sea aprobada.' : 'Tu cuenta no está activa.' );
		mx_redir( 'usuario:login' );
	}
	return $u;
}

/** Exige un rol. Para Administrador pide además la clave privada. */
function mx_exigir_rol( $rol ) {
	$u       = mx_exigir_sesion();
	$permiso = 'Administrador' === $rol ? $u->puede_entrar_admin : $u->TD === $rol;
	if ( ! $permiso ) {
		mx_aviso( 'error', 'No tienes permiso para acceder a esta sección.' );
		mx_redir( MX_DESTINOS[ $u->TD ] );
	}
	if ( 'Administrador' === $rol && ! mx_sesion( 'admin_access_granted' ) ) {
		mx_ir( mx_url( 'administrador:acceso' ) . '?next=' . rawurlencode( mx_ruta_actual() ) );
	}
	return $u;
}

/** Clave privada de administración: en wp-config.php o en wp-admin → MarketExpress. Si está vacía, nadie entra al panel. */
function mx_clave_admin() {
	if ( defined( 'MX_ADMIN_ACCESS_CODE' ) && MX_ADMIN_ACCESS_CODE ) {
		return (string) MX_ADMIN_ACCESS_CODE;
	}
	return (string) get_option( 'mx_clave_admin', '' );
}

/* ---------------------------------------------------------------------
 * Atender la petición
 * ------------------------------------------------------------------ */

function mx_ruta_actual() {
	return isset( $_SERVER['REQUEST_URI'] ) ? (string) wp_unslash( $_SERVER['REQUEST_URI'] ) : '/'; // phpcs:ignore
}

/** Dibuja una pantalla con los datos comunes (usuario, avisos, carrito y campana). */
function mx_mostrar( $plantilla, $datos = array(), $codigo = 200 ) {
	$u      = mx_usuario();
	$comun  = array(
		'request'      => array(
			'user'           => $u,
			'GET'            => array_filter( wp_unslash( $_GET ), 'is_string' ), // phpcs:ignore
			'session'        => array( 'admin_access_granted' => mx_sesion( 'admin_access_granted' ) ),
			'get_full_path'  => mx_ruta_actual(),
			'resolver_match' => array(
				'url_name'  => MX_Ruta::$url_name,
				'namespace' => MX_Ruta::$namespace,
			),
		),
		'messages'         => mx_tomar_avisos(),
		'carrito_cantidad' => array_sum( mx_sesion( 'carrito', array() ) ),
		'banner_texto'     => MX_BANNER_DEFECTO,
	);
	$banner = MX_Banner::primero( 'WHERE t.Activo = 1 ORDER BY t.Actualizado DESC' );
	if ( $banner ) {
		$comun['banner_texto'] = $banner->Texto;
	}
	if ( $u->is_authenticated ) {
		$comun['notificaciones_sin_leer']  = MX_Notificacion::contar( 'WHERE t.Id_usuario = %d AND t.Leida = 0', $u->pk );
		$comun['notificaciones_recientes'] = MX_Notificacion::lista( 'WHERE t.Id_usuario = %d ORDER BY t.Fecha DESC, t.Id_notificacion DESC LIMIT 6', $u->pk );
	}
	$html = MX_Plantilla::dibujar( $plantilla, $datos + $comun );
	status_header( $codigo );
	nocache_headers();
	header( 'Content-Type: text/html; charset=utf-8' );
	header( 'X-Frame-Options: DENY' );
	header( 'X-Content-Type-Options: nosniff' );
	header( 'Referrer-Policy: same-origin' );
	echo $html; // phpcs:ignore -- Las plantillas ya escapan cada valor.
	exit;
}
function mx_404() {
	mx_mostrar( '404.html', array(), 404 );
}

/** Pantalla que se está atendiendo. */
class MX_Ruta {
	public static $url_name  = '';
	public static $namespace = '';
}

/** Busca la pantalla de la dirección pedida. Devuelve [nombre, datos de la ruta, valores] o null. */
function mx_resolver( $camino ) {
	foreach ( mx_rutas() as $nombre => $ruta ) {
		$patron = '#^' . strtr(
			$ruta[0],
			array( '{id}' => '(\d{1,10})', '{accion}' => '(sumar|restar)', '{uid}' => '(\d{1,10})', '{token}' => '([A-Za-z0-9-]{10,64})' )
		) . '$#';
		if ( preg_match( $patron, $camino, $m ) ) {
			array_shift( $m );
			return array( $nombre, $ruta, $m );
		}
	}
	return null;
}

function mx_atender() {
	if ( is_admin() || wp_doing_ajax() || wp_doing_cron() || 'cli' === PHP_SAPI || ! isset( $_SERVER['REQUEST_URI'] ) || ( defined( 'REST_REQUEST' ) && REST_REQUEST ) ) {
		return;
	}
	// Solo la puerta principal de WordPress: wp-login.php, xmlrpc.php, etc. siguen normales.
	if ( 'index.php' !== basename( (string) $_SERVER['SCRIPT_NAME'] ) ) {
		return;
	}
	$camino = (string) wp_parse_url( mx_ruta_actual(), PHP_URL_PATH );
	$base   = mx_base() . '/';
	if ( 0 !== strpos( $camino . '/', $base ) ) {
		return;
	}
	$camino = rawurldecode( substr( $camino, strlen( $base ) ) );
	$camino = 'index.php' === $camino ? '' : $camino;
	// Vistas propias de WordPress en la portada (API, vista previa, entradas...).
	foreach ( array( 'rest_route', 'page_id', 'p', 'post_type', 'preview', 'customize_changeset_uuid', 'feed', 'elementor-preview', 's', 'attachment_id' ) as $propia ) {
		if ( '' === $camino && isset( $_GET[ $propia ] ) ) { // phpcs:ignore
			return;
		}
	}
	$hallada = mx_resolver( $camino );
	if ( ! $hallada && '' !== $camino && '/' !== substr( $camino, -1 ) && mx_resolver( $camino . '/' ) && ! mx_es_post() ) {
		$consulta = wp_parse_url( mx_ruta_actual(), PHP_URL_QUERY );
		mx_ir( $base . $camino . '/' . ( $consulta ? "?$consulta" : '' ) );
	}
	if ( ! $hallada ) {
		return;
	}
	list( $nombre, $ruta, $valores ) = $hallada;
	$partes                          = explode( ':', $nombre );
	MX_Ruta::$url_name               = end( $partes );
	MX_Ruta::$namespace              = count( $partes ) > 1 ? $partes[0] : '';

	mx_iniciar_sesion_php();
	try {
		if ( ! empty( $ruta[2] ) && ! mx_es_post() ) {
			status_header( 405 );
			header( 'Allow: POST' );
			exit;
		}
		if ( mx_es_post() && ! mx_csrf_valido() ) {
			mx_mostrar( '403.html', array(), 403 );
		}
		call_user_func_array( $ruta[1], $valores );
	} catch ( Throwable $e ) {
		error_log( '[MarketExpress] ' . $e->getMessage() . ' en ' . $e->getFile() . ':' . $e->getLine() ); // phpcs:ignore
		MX_Modelo::olvidar();
		mx_mostrar( '500.html', array(), 500 );
	}
	exit;
}
