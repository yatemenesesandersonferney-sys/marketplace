<?php
/**
 * Panel de administración: clave de acceso, métricas, usuarios, verificaciones,
 * moderación, disputas, retiros, reportes y banner.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

const MX_MAX_INTENTOS = 5;

function mx_v_acceso_admin() {
	$u = mx_usuario();
	if ( ! $u->is_authenticated ) {
		mx_ir( mx_url( 'usuario:login' ) . '?next=' . rawurlencode( mx_ruta_actual() ) );
	}
	if ( ! $u->puede_entrar_admin || 'Activo' !== $u->Estado ) {
		mx_aviso( 'error', 'Esta sección es exclusiva para administradores.' );
		mx_redir( 'inicio_principal' );
	}
	if ( mx_sesion( 'admin_access_granted' ) ) {
		mx_redir( 'administrador:inicio' );
	}
	$contexto = array( 'next' => mx_es_post() ? mx_post( 'next' ) : mx_get( 'next' ) );
	if ( mx_es_post() ) {
		$intentos = (int) mx_sesion( 'admin_access_attempts', 0 );
		$clave    = mx_clave_admin();
		if ( $intentos < MX_MAX_INTENTOS ) {
			if ( '' !== $clave && hash_equals( $clave, mx_post( 'clave' ) ) ) {
				session_regenerate_id( true );
				$_SESSION['admin_access_granted'] = true;
				unset( $_SESSION['admin_access_attempts'] );
				mx_volver( 'administrador:inicio' );
			}
			$_SESSION['admin_access_attempts'] = ++$intentos;
		}
		if ( $intentos >= MX_MAX_INTENTOS ) {
			mx_aviso( 'error', 'Se alcanzó el límite de 5 intentos. El acceso está bloqueado.' );
			mx_mostrar( 'app_administrador/acceso.html', $contexto, 429 );
		}
		mx_aviso( 'error', 'La clave de administrador no es correcta.' );
	}
	mx_mostrar( 'app_administrador/acceso.html', $contexto );
}

function mx_v_salir_admin() {
	mx_exigir_sesion();
	unset( $_SESSION['admin_access_granted'] );
	mx_aviso( 'success', 'Cerraste el modo administrador.' );
	mx_redir( 'inicio_principal' );
}

/* ---------------------------------------------------------------------
 * Resumen
 * ------------------------------------------------------------------ */

const MX_VENDEDORES_PENDIENTES   = "INNER JOIN {usuario} u ON u.Id_usuario = t.Id_ven WHERE t.verificado = 0 AND u.Estado = 'Pendiente'";
const MX_REPARTIDORES_PENDIENTES = "INNER JOIN {usuario} u ON u.Id_usuario = t.Id_repar WHERE t.Veri = 0 AND u.Estado = 'Pendiente'";

function mx_v_admin() {
	mx_exigir_rol( 'Administrador' );
	$hoy    = mx_hoy();
	$pagos  = "FROM {pago} g INNER JOIN {pedido} o ON o.Id_pago = g.Id_Pago WHERE g.Estado = 'Aprobado' AND o.Estado <> 'Cancelado' ";
	$ventas = array_column( mx_filas( "SELECT g.Fec, SUM(g.Val) AS total $pagos AND g.Fec >= %s GROUP BY g.Fec", mx_dia( $hoy, -6 ) ), 'total', 'Fec' );
	$ranking = array();
	foreach ( mx_filas(
		"SELECT t.*, COUNT(e.Id_Envio) AS entregas, (SELECT AVG(c.Puntuacion) FROM {calificacion} c WHERE c.Id_repartidor = t.Id_repar) AS promedio
		FROM {repartidor} t INNER JOIN {envio} e ON e.Id_Repartidor = t.Id_repar AND e.Estado_envio = 'Entregado' GROUP BY t.Id_repar ORDER BY entregas DESC LIMIT 5"
	) as $fila ) {
		$ranking[] = new MX_Repartidor( $fila );
	}
	$pendientes = MX_RetiroDinero::lista( "WHERE t.estado = 'Pendiente' ORDER BY t.fecha DESC, t.id DESC" );
	mx_mostrar(
		'app_administrador/inicio.html',
		array(
			'ventas_totales'          => (float) mx_dato( "SELECT SUM(g.Val) $pagos" ),
			'ventas_hoy'              => isset( $ventas[ $hoy ] ) ? (float) $ventas[ $hoy ] : 0,
			'pedidos_hoy'             => MX_Pedido::contar( 'WHERE t.Fecha = %s', $hoy ),
			'ticket_promedio'         => (float) mx_dato( "SELECT AVG(g.Val) $pagos" ),
			'usuarios_activos'        => MX_Usuario::contar( "WHERE t.Estado = 'Activo'" ),
			'ventas_7_dias'           => mx_serie_7_dias( $ventas ),
			'pedidos'                 => MX_Pedido::lista( 'ORDER BY t.Fecha DESC, t.Id_pedido DESC LIMIT 8' ),
			'vendedores_pendientes'   => MX_Vendedor::contar( MX_VENDEDORES_PENDIENTES ),
			'repartidores_pendientes' => MX_Repartidor::contar( MX_REPARTIDORES_PENDIENTES ),
			'retiros_pendientes'      => count( $pendientes ),
			'retiros_pendientes_list' => array_slice( $pendientes, 0, 5 ),
			'reportes_abiertos'       => MX_ReporteProducto::contar( "WHERE t.Estado = 'Abierto'" ),
			'reclamos_abiertos'       => MX_Reclamo::contar( "WHERE t.Estado = 'Abierto'" ),
			'novedades'               => MX_Envio::contar( "WHERE t.Estado_envio = 'Novedad'" ),
			'ranking_vendedores'      => mx_filas(
				"SELECT v.Nom_Nego AS Id_producto__Id_ven__Nom_Nego, SUM(d.Subtotal) AS total, COUNT(DISTINCT d.Id_pedido) AS pedidos FROM {detalle_pedido} d
				INNER JOIN {pedido} o ON o.Id_pedido = d.Id_pedido INNER JOIN {producto} p ON p.Id_prod = d.Id_producto INNER JOIN {vendedor} v ON v.Id_ven = p.Id_ven
				WHERE o.Estado = 'Entregado' GROUP BY v.Id_ven, v.Nom_Nego ORDER BY total DESC LIMIT 5"
			),
			'ranking_repartidores'    => $ranking,
			'etiquetas_estado'        => MX_ETIQUETAS_ESTADO,
		)
	);
}

function mx_v_admin_banner() {
	mx_exigir_rol( 'Administrador' );
	$banner = MX_Banner::primero( 'ORDER BY t.Actualizado DESC' );
	if ( mx_es_post() ) {
		$texto = mb_substr( trim( preg_replace( '/\s+/u', ' ', mx_post( 'texto' ) ) ), 0, 160 );
		if ( '' === $texto ) {
			mx_aviso( 'error', 'Escribe el mensaje del banner.' );
		} else {
			$datos = array( 'Texto' => $texto, 'Activo' => 'si' === mx_post( 'activo' ) ? 1 : 0, 'Actualizado' => mx_ahora() );
			if ( $banner ) {
				$banner->guardar( $datos );
			} else {
				MX_Banner::crear( $datos );
			}
			mx_aviso( 'success', 'Banner actualizado.' );
			mx_redir( 'administrador:banner' );
		}
	}
	mx_mostrar( 'app_administrador/banner.html', array( 'banner' => $banner ) );
}

/* ---------------------------------------------------------------------
 * Usuarios
 * ------------------------------------------------------------------ */

/** Una página de resultados con la forma que esperan las plantillas. */
class MX_Pagina implements IteratorAggregate {
	public $number;
	public $paginator;
	private $items;
	public function __construct( $items, $numero, $total, $por_pagina ) {
		$this->items     = $items;
		$this->number    = $numero;
		$this->paginator = array( 'count' => $total, 'num_pages' => max( 1, (int) ceil( $total / $por_pagina ) ) );
	}
	public function has_previous() {
		return $this->number > 1;
	}
	public function has_next() {
		return $this->number < $this->paginator['num_pages'];
	}
	public function has_other_pages() {
		return $this->paginator['num_pages'] > 1;
	}
	public function previous_page_number() {
		return $this->number - 1;
	}
	public function next_page_number() {
		return $this->number + 1;
	}
	public function getIterator(): Iterator {
		return new ArrayIterator( $this->items );
	}
}

function mx_v_admin_usuarios() {
	global $wpdb;
	mx_exigir_rol( 'Administrador' );
	$query  = mx_get( 'q' );
	$tipo   = mx_get( 'tipo' );
	$estado = mx_get( 'estado' );
	$donde  = 'WHERE 1 = %d ';
	$args   = array( 1 );
	if ( '' !== $query ) {
		$like   = '%' . $wpdb->esc_like( $query ) . '%';
		$donde .= 'AND (t.Nombre LIKE %s OR t.Correo LIKE %s OR t.Telefono LIKE %s) ';
		array_push( $args, $like, $like, $like );
	}
	if ( in_array( $tipo, array( 'Cliente', 'Vendedor', 'Repartidor', 'Administrador' ), true ) ) {
		$donde .= 'AND t.TD = %s ';
		$args[] = $tipo;
	}
	if ( in_array( $estado, array( 'Activo', 'Inactivo', 'Bloqueado', 'Pendiente' ), true ) ) {
		$donde .= 'AND t.Estado = %s ';
		$args[] = $estado;
	}
	$total  = MX_Usuario::contar( $donde, ...$args );
	$numero = max( 1, min( (int) mx_get( 'pagina', '1' ), max( 1, (int) ceil( $total / 25 ) ) ) );
	$lista  = MX_Usuario::lista( $donde . 'ORDER BY t.Id_usuario DESC LIMIT 25 OFFSET ' . ( ( $numero - 1 ) * 25 ), ...$args );
	mx_mostrar( 'app_administrador/usuarios.html', array( 'pagina' => new MX_Pagina( $lista, $numero, $total, 25 ), 'query' => $query, 'tipo' => $tipo, 'estado' => $estado ) );
}

function mx_obtener_o_404( $modelo, $id ) {
	$objeto = $modelo::obtener( $id );
	if ( ! $objeto ) {
		mx_404();
	}
	return $objeto;
}

function mx_v_admin_estado_usuario( $id ) {
	$u       = mx_exigir_rol( 'Administrador' );
	$usuario = mx_obtener_o_404( 'MX_Usuario', $id );
	$estado  = mx_post( 'estado' );
	$motivo  = mx_post( 'motivo' );
	if ( ! in_array( $estado, array( 'Activo', 'Inactivo', 'Bloqueado', 'Pendiente' ), true ) ) {
		mx_aviso( 'error', 'El estado solicitado no es válido.' );
	} elseif ( $usuario->pk === $u->pk && 'Activo' !== $estado ) {
		mx_aviso( 'error', 'No puedes desactivar tu propia cuenta.' );
	} elseif ( 'Bloqueado' === $estado && mb_strlen( $motivo ) < 5 ) {
		mx_aviso( 'error', 'Escribe el motivo del bloqueo.' );
	} else {
		$usuario->guardar( array( 'Estado' => $estado, 'Motivo_bloqueo' => 'Bloqueado' === $estado ? $motivo : '' ) );
		if ( in_array( $estado, array( 'Bloqueado', 'Inactivo' ), true ) ) {
			WP_Session_Tokens::get_instance( $usuario->pk )->destroy_all(); // Cierra sus sesiones abiertas.
		}
		if ( 'Bloqueado' === $estado ) {
			mx_notificar( $usuario->pk, 'Tu cuenta fue suspendida', "Suspendimos tu cuenta de MarketExpress. Motivo: $motivo. Si crees que es un error, responde a este correo.", '', true );
		} elseif ( 'Activo' === $estado ) {
			mx_notificar( $usuario->pk, 'Tu cuenta está activa', 'Ya puedes usar MarketExpress con normalidad.' );
		}
		mx_aviso( 'success', "Estado actualizado para {$usuario->Nombre}." );
	}
	mx_volver( 'administrador:usuarios' );
}

/* ---------------------------------------------------------------------
 * Verificaciones
 * ------------------------------------------------------------------ */

function mx_v_admin_verificaciones() {
	mx_exigir_rol( 'Administrador' );
	mx_mostrar(
		'app_administrador/verificaciones.html',
		array( 'vendedores' => MX_Vendedor::lista( MX_VENDEDORES_PENDIENTES ), 'repartidores' => MX_Repartidor::lista( MX_REPARTIDORES_PENDIENTES ) )
	);
}

/** Aprueba o rechaza una tienda o un repartidor y le avisa por correo. */
function mx_verificar( $perfil, $campo, $bien, $mal ) {
	$aprobado = 'si' === mx_post( 'verificado' );
	$perfil->guardar( array( $campo => $aprobado ? 1 : 0 ) );
	MX_Usuario::obtener( $perfil->pk )->guardar( array( 'Estado' => $aprobado ? 'Activo' : 'Inactivo' ) );
	if ( $aprobado ) {
		mx_notificar( $perfil->pk, $bien[0], $bien[1], mx_enlace( $bien[2] ), true );
	} else {
		$motivo = mx_post( 'motivo' );
		mx_notificar( $perfil->pk, $mal[0], $mal[1] . 'Motivo: ' . ( '' === $motivo ? 'Los documentos no son legibles.' : $motivo ), '', true );
	}
}
function mx_v_admin_verificar_vendedor( $id ) {
	mx_exigir_rol( 'Administrador' );
	$vendedor = mx_obtener_o_404( 'MX_Vendedor', $id );
	mx_verificar(
		$vendedor,
		'verificado',
		array( 'Tu tienda fue verificada', "¡Bienvenido! {$vendedor->Nom_Nego} ya puede publicar productos.", 'producto:publicar' ),
		array( 'No pudimos verificar tu tienda', 'Revisamos tus documentos y no fue posible aprobarlos. ' )
	);
	mx_aviso( 'success', 'Verificación del vendedor actualizada.' );
	mx_volver( 'administrador:verificaciones' );
}
function mx_v_admin_verificar_repartidor( $id ) {
	mx_exigir_rol( 'Administrador' );
	mx_verificar(
		mx_obtener_o_404( 'MX_Repartidor', $id ),
		'Veri',
		array( 'Ya puedes recibir rutas', 'Aprobamos tus documentos. Activa tu disponibilidad para recibir pedidos.', 'repartidor:inicio' ),
		array( 'No pudimos aprobar tus documentos', '' )
	);
	mx_aviso( 'success', 'Verificación del repartidor actualizada.' );
	mx_volver( 'administrador:verificaciones' );
}

/* ---------------------------------------------------------------------
 * Moderación
 * ------------------------------------------------------------------ */

function mx_v_admin_moderacion() {
	mx_exigir_rol( 'Administrador' );
	$reportados = array();
	foreach ( mx_filas( "SELECT t.*, COUNT(r.Id_reporte) AS total_reportes FROM {producto} t INNER JOIN {reporte_producto} r ON r.Id_prod = t.Id_prod AND r.Estado = 'Abierto' GROUP BY t.Id_prod ORDER BY total_reportes DESC" ) as $fila ) {
		$reportados[] = new MX_Producto( $fila );
	}
	$motivos = array();
	foreach ( MX_ReporteProducto::MOTIVOS as $valor => $texto ) {
		$motivos[] = array( $valor, $texto );
	}
	mx_mostrar( 'app_administrador/moderacion.html', array( 'productos_reportados' => $reportados, 'moderados' => MX_Producto::lista( 'WHERE t.moderado = 1' ), 'motivos' => $motivos ) );
}

function mx_v_admin_moderar( $id ) {
	mx_exigir_rol( 'Administrador' );
	$producto = mx_obtener_o_404( 'MX_Producto', $id );
	$vendedor = $producto->crudo( 'Id_ven' );
	$cerrar   = function ( $estado ) use ( $producto ) {
		mx_ejecutar( "UPDATE {reporte_producto} SET Estado = %s WHERE Id_prod = %d AND Estado = 'Abierto'", $estado, $producto->pk );
	};
	switch ( mx_post( 'accion' ) ) {
		case 'pausar':
			$causa = mx_post( 'causa' );
			if ( '' === $causa ) {
				mx_aviso( 'error', 'Selecciona la causa de la pausa.' );
				break;
			}
			$producto->guardar( array( 'moderado' => 1, 'activo' => 0, 'motivo_moderacion' => $causa ) );
			$cerrar( 'Pausado' );
			mx_notificar( $vendedor, 'Publicación pausada', "Pausamos «{$producto->Nom}» por incumplir las políticas: $causa.", mx_enlace( 'producto:inicio' ), true );
			mx_aviso( 'success', "«{$producto->Nom}» fue retirado del catálogo." );
			break;
		case 'descartar':
			$cerrar( 'Descartado' );
			mx_aviso( 'success', 'Reportes descartados.' );
			break;
		case 'restaurar':
			$producto->guardar( array( 'moderado' => 0, 'motivo_moderacion' => '' ) );
			mx_notificar( $vendedor, 'Publicación habilitada', "«{$producto->Nom}» ya puede publicarse de nuevo.", mx_enlace( 'producto:inicio' ) );
			mx_aviso( 'success', 'La publicación puede volver a activarse.' );
			break;
	}
	mx_redir( 'administrador:moderacion' );
}

/* ---------------------------------------------------------------------
 * Disputas y retiros
 * ------------------------------------------------------------------ */

function mx_v_admin_disputas() {
	mx_exigir_rol( 'Administrador' );
	$estado  = mx_get( 'estado', 'Abierto' );
	$estados = array( 'Abierto', 'Reembolsado', 'Rechazado' );
	$lista   = in_array( $estado, $estados, true )
		? MX_Reclamo::lista( 'WHERE t.Estado = %s ORDER BY t.Fecha DESC', $estado )
		: MX_Reclamo::lista( 'ORDER BY t.Fecha DESC' );
	mx_mostrar(
		'app_administrador/disputas.html',
		array( 'reclamos' => $lista, 'estado' => $estado, 'estados' => array_map( null, $estados, $estados ) )
	);
}

function mx_v_admin_resolver_reclamo( $id ) {
	mx_exigir_rol( 'Administrador' );
	mx_obtener_o_404( 'MX_Reclamo', $id );
	$decision  = mx_post( 'decision' );
	$respuesta = mx_post( 'respuesta' );
	if ( ! in_array( $decision, array( 'reembolsar', 'rechazar' ), true ) ) {
		mx_aviso( 'error', 'La decisión no es válida.' );
		mx_redir( 'administrador:disputas' );
	}
	if ( 'rechazar' === $decision && '' === $respuesta ) {
		mx_aviso( 'error', 'Explica al cliente por qué se rechaza el reclamo.' );
		mx_redir( 'administrador:disputas' );
	}
	$pedido = mx_transaccion(
		function () use ( $id, $decision, $respuesta ) {
			$reclamo = MX_Reclamo::primero_bloqueado( $id );
			if ( 'Abierto' !== $reclamo->Estado ) {
				return null;
			}
			$pedido = $reclamo->Id_pedido;
			if ( 'reembolsar' === $decision ) {
				mx_reembolsar_pedido( $pedido );
			}
			$reclamo->guardar( array( 'Estado' => 'reembolsar' === $decision ? 'Reembolsado' : 'Rechazado', 'Respuesta' => $respuesta ) );
			return $pedido;
		}
	);
	if ( ! $pedido ) {
		mx_aviso( 'error', 'Este reclamo ya fue resuelto.' );
		mx_redir( 'administrador:disputas' );
	}
	$enlace = mx_enlace( 'cliente:seguimiento_pedido', $pedido->pk );
	if ( 'reembolsar' === $decision ) {
		mx_notificar( $pedido->crudo( 'Id_clie' ), 'Reembolso aprobado', "Aprobamos el reembolso del pedido #{$pedido->pk}. El dinero se devolverá por el mismo medio de pago.", $enlace, true );
	} else {
		mx_notificar( $pedido->crudo( 'Id_clie' ), 'Respuesta a tu reclamo', "Revisamos el pedido #{$pedido->pk}: $respuesta", $enlace, true );
	}
	mx_aviso( 'success', 'El reclamo fue cerrado.' );
	mx_redir( 'administrador:disputas' );
}

function mx_v_admin_retiros() {
	mx_exigir_rol( 'Administrador' );
	mx_mostrar(
		'app_administrador/retiros.html',
		array(
			'pendientes' => MX_RetiroDinero::lista( "WHERE t.estado = 'Pendiente' ORDER BY t.fecha DESC, t.id DESC" ),
			'resueltos'  => MX_RetiroDinero::lista( "WHERE t.estado <> 'Pendiente' ORDER BY t.fecha DESC, t.id DESC LIMIT 30" ),
		)
	);
}

function mx_v_admin_resolver_retiro( $id ) {
	mx_exigir_rol( 'Administrador' );
	$retiro = mx_obtener_o_404( 'MX_RetiroDinero', $id );
	$estado = mx_post( 'estado' );
	if ( ! in_array( $estado, array( 'Aprobado', 'Rechazado' ), true ) ) {
		mx_aviso( 'error', 'La resolución solicitada no es válida.' );
		mx_volver( 'administrador:retiros' );
	}
	$hecho = mx_transaccion(
		function () use ( $retiro, $estado ) {
			$cambio = mx_ejecutar( "UPDATE {retiro_dinero} SET estado = %s WHERE id = %d AND estado = 'Pendiente'", $estado, $retiro->pk );
			if ( $cambio && 'Rechazado' === $estado ) {
				mx_ejecutar( 'UPDATE {vendedor} SET saldo = saldo + %f WHERE Id_ven = %d', $retiro->monto, $retiro->crudo( 'vendedor' ) );
			}
			return $cambio;
		}
	);
	if ( ! $hecho ) {
		mx_aviso( 'error', 'Este retiro ya fue resuelto.' );
	} else {
		$texto = strtolower( $estado );
		mx_notificar( $retiro->crudo( 'vendedor' ), "Retiro $texto", 'Tu solicitud de retiro por ' . mx_cop( $retiro->monto ) . " fue $texto.", mx_enlace( 'vendedor:solicitar_retiro' ) );
		mx_aviso( 'success', 'La solicitud de retiro fue resuelta.' );
	}
	mx_volver( 'administrador:retiros' );
}

/* ---------------------------------------------------------------------
 * Operación: pedidos, envíos, pagos y calificaciones
 * ------------------------------------------------------------------ */

function mx_v_admin_pedidos() {
	mx_exigir_rol( 'Administrador' );
	$estado = mx_get( 'estado' );
	$orden  = 'ORDER BY t.Fecha DESC, t.Id_pedido DESC';
	mx_mostrar(
		'app_pedido/inicio.html',
		array(
			'pedidos' => in_array( $estado, MX_Pedido::ESTADOS, true ) ? MX_Pedido::lista( "WHERE t.Estado = %s $orden", $estado ) : MX_Pedido::lista( $orden ),
			'estados' => array_map( null, MX_Pedido::ESTADOS, MX_Pedido::ESTADOS ),
		)
	);
}

function mx_v_admin_detalle_pedido( $id ) {
	mx_exigir_rol( 'Administrador' );
	$pedido   = mx_obtener_o_404( 'MX_Pedido', $id );
	$permitido = isset( MX_CAMBIOS_ADMIN[ $pedido->Estado ] ) ? MX_CAMBIOS_ADMIN[ $pedido->Estado ] : array();
	mx_mostrar(
		'app_detalle_pedido/inicio.html',
		array(
			'pedido'   => $pedido,
			'detalles' => $pedido->detalles,
			'acciones' => array_values( array_intersect( array( 'Confirmado', 'Preparando', 'Listo', 'Cancelado' ), $permitido ) ),
		)
	);
}

function mx_v_admin_estado_pedido( $id ) {
	mx_exigir_rol( 'Administrador' );
	$pedido = mx_obtener_o_404( 'MX_Pedido', $id );
	$nuevo  = mx_post( 'estado' );
	if ( ! mx_puede_cambiar( MX_CAMBIOS_ADMIN, $pedido->Estado, $nuevo ) ) {
		mx_aviso( 'error', 'El cambio solicitado no es válido para el estado actual.' );
	} else {
		mx_cambiar_estado( $pedido, $nuevo, 'Cancelado por administración.' );
		mx_aviso( 'success', "Pedido #{$pedido->pk} actualizado a $nuevo." );
	}
	mx_volver( 'administrador:inicio' );
}

function mx_v_admin_envios() {
	mx_exigir_rol( 'Administrador' );
	$estado  = mx_get( 'estado' );
	$orden   = 'ORDER BY t.Id_Envio DESC LIMIT 200';
	$estados = array();
	foreach ( MX_Envio::ESTADOS as $valor => $texto ) {
		$estados[] = array( $valor, $texto );
	}
	mx_mostrar(
		'app_envio/inicio.html',
		array(
			'envios'  => isset( MX_Envio::ESTADOS[ $estado ] ) ? MX_Envio::lista( "WHERE t.Estado_envio = %s $orden", $estado ) : MX_Envio::lista( $orden ),
			'estado'  => $estado,
			'estados' => $estados,
		)
	);
}

function mx_v_admin_pagos() {
	mx_exigir_rol( 'Administrador' );
	mx_mostrar( 'app_pago/inicio.html', array( 'pagos' => MX_Pago::lista( 'ORDER BY t.Fec DESC, t.Id_Pago DESC' ) ) );
}

function mx_v_calificaciones() {
	mx_exigir_rol( 'Administrador' );
	mx_mostrar( 'app_calificacion/inicio.html', array( 'calificaciones' => MX_Calificacion::lista( 'ORDER BY t.Fecha DESC, t.Id_calificacion DESC' ) ) );
}

/* ---------------------------------------------------------------------
 * Reportes
 * ------------------------------------------------------------------ */

/** Rango pedido en la dirección; por defecto, del primer día del mes a hoy. */
function mx_rango_fechas() {
	$leer = function ( $clave, $defecto ) {
		$valor = mx_get( $clave );
		$fecha = DateTime::createFromFormat( '!Y-m-d', $valor );
		return $fecha && $fecha->format( 'Y-m-d' ) === $valor ? $valor : $defecto;
	};
	$desde = $leer( 'desde', substr( mx_hoy(), 0, 8 ) . '01' );
	$hasta = $leer( 'hasta', mx_hoy() );
	return $desde > $hasta ? array( $hasta, $desde ) : array( $desde, $hasta );
}

function mx_datos_reporte( $desde, $hasta ) {
	$filas = mx_filas(
		"SELECT o.Id_pedido AS pedido, o.Fecha AS fecha, u.Nombre AS cliente, o.Estado AS estado, g.Met AS metodo, g.Estado AS pago, o.Total AS total,
			(SELECT SUM(d.Subtotal) FROM {detalle_pedido} d WHERE d.Id_pedido = o.Id_pedido) AS subtotal, COALESCE(e.Costo_Envio, 0) AS envio
		FROM {pedido} o INNER JOIN {usuario} u ON u.Id_usuario = o.Id_clie INNER JOIN {pago} g ON g.Id_Pago = o.Id_pago LEFT JOIN {envio} e ON e.Id_Pedido = o.Id_pedido
		WHERE o.Fecha BETWEEN %s AND %s AND o.Estado <> 'Cancelado' ORDER BY o.Fecha, o.Id_pedido",
		$desde,
		$hasta
	);
	foreach ( $filas as &$fila ) {
		$fila['estado'] = mx_etiqueta_estado( $fila['estado'] );
		foreach ( array( 'subtotal', 'envio', 'total' ) as $campo ) {
			$fila[ $campo ] = (float) $fila[ $campo ];
		}
		$fila['iva'] = round( $fila['subtotal'] * MX_IVA );
	}
	return $filas;
}

function mx_v_admin_reportes() {
	mx_exigir_rol( 'Administrador' );
	list( $desde, $hasta ) = mx_rango_fechas();
	$filas   = mx_datos_reporte( $desde, $hasta );
	$resumen = array( 'pedidos' => count( $filas ) );
	foreach ( array( 'subtotal', 'iva', 'envio', 'total' ) as $campo ) {
		$resumen[ $campo ] = array_sum( array_column( $filas, $campo ) );
	}
	mx_mostrar(
		'app_administrador/reportes.html',
		array(
			'desde'        => $desde,
			'hasta'        => $hasta,
			'filas'        => array_slice( $filas, 0, 50 ),
			'resumen'      => $resumen,
			'por_vendedor' => mx_filas(
				"SELECT v.Nom_Nego AS Id_producto__Id_ven__Nom_Nego, SUM(d.Subtotal) AS total, SUM(d.Cantidad) AS unidades FROM {detalle_pedido} d
				INNER JOIN {pedido} o ON o.Id_pedido = d.Id_pedido INNER JOIN {producto} p ON p.Id_prod = d.Id_producto INNER JOIN {vendedor} v ON v.Id_ven = p.Id_ven
				WHERE o.Fecha BETWEEN %s AND %s AND o.Estado <> 'Cancelado' GROUP BY v.Id_ven, v.Nom_Nego ORDER BY total DESC",
				$desde,
				$hasta
			),
		)
	);
}

function mx_v_admin_exportar() {
	mx_exigir_rol( 'Administrador' );
	list( $desde, $hasta ) = mx_rango_fechas();
	$excel = mx_excel_ventas( $desde, $hasta, mx_datos_reporte( $desde, $hasta ) );
	nocache_headers();
	header( 'Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' );
	header( 'Content-Disposition: attachment; filename="ventas_' . str_replace( '-', '', $desde ) . '_' . str_replace( '-', '', $hasta ) . '.xlsx"' );
	header( 'Content-Length: ' . strlen( $excel ) );
	echo $excel; // phpcs:ignore
	exit;
}
