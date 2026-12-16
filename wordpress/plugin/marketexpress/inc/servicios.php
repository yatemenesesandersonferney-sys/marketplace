<?php
/**
 * Reglas de negocio: totales, estados del pedido, cancelaciones, reembolsos y avisos.
 * Todas las pantallas usan estas mismas funciones.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

const MX_IVA               = 0.19;
const MX_COSTO_ENVIO       = 6000;
const MX_ENVIO_GRATIS      = 100000;
const MX_METODOS_PAGO      = array( 'Efectivo', 'Tarjeta', 'Transferencia', 'Nequi' );
const MX_BANNER_DEFECTO    = 'Envío gratis en compras desde $100.000 · Paga en efectivo, tarjeta, transferencia o Nequi';
const MX_ETIQUETAS_ESTADO  = array(
	'Pendiente'  => 'Recibido',
	'Confirmado' => 'Confirmado',
	'Preparando' => 'En preparación',
	'Listo'      => 'Listo para despacho',
	'En_camino'  => 'En camino',
	'Entregado'  => 'Entregado',
	'Cancelado'  => 'Cancelado',
);
/** Cambios que puede hacer el vendedor: estado actual => estados permitidos. */
const MX_CAMBIOS_VENDEDOR  = array(
	'Pendiente'  => array( 'Confirmado', 'Preparando', 'Listo', 'Cancelado' ),
	'Confirmado' => array( 'Preparando', 'Listo', 'Cancelado' ),
	'Preparando' => array( 'Listo' ),
);
/** El administrador puede además cancelar un pedido que aún no salió. */
const MX_CAMBIOS_ADMIN     = array(
	'Pendiente'  => array( 'Confirmado', 'Preparando', 'Listo', 'Cancelado' ),
	'Confirmado' => array( 'Preparando', 'Listo', 'Cancelado' ),
	'Preparando' => array( 'Listo', 'Cancelado' ),
	'Listo'      => array( 'Cancelado' ),
);
const MX_MOTIVOS_NOVEDAD   = array( 'Cliente ausente', 'Dirección no encontrada', 'El cliente rechazó el pedido', 'Paquete dañado', 'Otro' );

function mx_etiqueta_estado( $estado ) {
	$estado = (string) $estado;
	return isset( MX_ETIQUETAS_ESTADO[ $estado ] ) ? MX_ETIQUETAS_ESTADO[ $estado ] : str_replace( '_', ' ', $estado );
}
function mx_puede_cambiar( $cambios, $de, $a ) {
	return isset( $cambios[ $de ] ) && in_array( $a, $cambios[ $de ], true );
}

/** Enlace interno sin la carpeta del sitio: sigue sirviendo si la página cambia de dirección. */
function mx_enlace( $nombre, ...$args ) {
	return substr( mx_url( $nombre, ...$args ), strlen( mx_base() ) );
}

/* ---------------------------------------------------------------------
 * Avisos internos y por correo
 * ------------------------------------------------------------------ */

function mx_notificar( $id_usuario, $titulo, $mensaje, $enlace = '', $correo = false ) {
	MX_Notificacion::crear(
		array(
			'Id_usuario' => $id_usuario,
			'Titulo'     => mb_substr( $titulo, 0, 120 ),
			'Mensaje'    => $mensaje,
			'Enlace'     => $enlace,
			'Fecha'      => mx_ahora(),
			'Leida'      => 0,
		)
	);
	if ( $correo ) {
		$usuario = MX_Usuario::obtener( $id_usuario );
		if ( $usuario && $usuario->Correo ) {
			mx_correo( $usuario->Correo, "MarketExpress · $titulo", $mensaje );
		}
	}
}
function mx_notificar_administradores( $titulo, $mensaje, $enlace = '' ) {
	foreach ( mx_filas( "SELECT Id_usuario FROM {usuario} WHERE TD = 'Administrador' AND Estado = 'Activo'" ) as $fila ) {
		mx_notificar( $fila['Id_usuario'], $titulo, $mensaje, $enlace );
	}
}

/* ---------------------------------------------------------------------
 * Pedidos
 * ------------------------------------------------------------------ */

/** total = subtotal + IVA (19 %) + envío ($6.000; gratis desde $100.000 o si todo tiene envío gratis). */
function mx_calcular_totales( $items ) {
	$subtotal = 0;
	$gratis   = count( $items ) > 0;
	foreach ( $items as $item ) {
		$subtotal += $item['subtotal'];
		$gratis    = $gratis && $item['producto']->envio_gratis;
	}
	$impuestos = round( $subtotal * MX_IVA );
	$envio     = $subtotal >= MX_ENVIO_GRATIS || $gratis ? 0 : MX_COSTO_ENVIO;
	return array(
		'subtotal'           => $subtotal,
		'impuestos'          => $impuestos,
		'costo_envio'        => $envio,
		'total'              => $subtotal + $impuestos + $envio,
		'falta_envio_gratis' => max( MX_ENVIO_GRATIS - $subtotal, 0 ),
		'avance_envio'       => min( (int) ( $subtotal * 100 / MX_ENVIO_GRATIS ), 100 ),
	);
}

function mx_codigo( $letras ) {
	$codigo = '';
	for ( $i = 0; $i < 6; $i++ ) {
		$codigo .= $letras[ random_int( 0, strlen( $letras ) - 1 ) ];
	}
	return $codigo;
}
function mx_codigo_entrega() {
	return mx_codigo( '0123456789' );
}
function mx_codigo_paquete() {
	return mx_codigo( 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789' );
}

function mx_vendedores_del_pedido( $id_pedido ) {
	return MX_Vendedor::lista(
		'WHERE t.Id_ven IN (SELECT p.Id_ven FROM {producto} p INNER JOIN {detalle_pedido} d ON d.Id_producto = p.Id_prod WHERE d.Id_pedido = %d)',
		$id_pedido
	);
}

/** Aplica el cambio de estado y avisa al cliente. La transición se valida antes. */
function mx_cambiar_estado( $pedido, $nuevo, $motivo = '' ) {
	if ( 'Cancelado' === $nuevo ) {
		mx_cancelar_pedido( $pedido->pk, $motivo );
		return;
	}
	$pedido->guardar( array( 'Estado' => $nuevo ) );
	$etiqueta = mx_etiqueta_estado( $nuevo );
	mx_notificar(
		$pedido->crudo( 'Id_clie' ),
		"Pedido #{$pedido->pk}: $etiqueta",
		"Tu pedido #{$pedido->pk} cambió a «{$etiqueta}».",
		mx_enlace( 'cliente:seguimiento_pedido', $pedido->pk )
	);
}

/** Cancela el pedido, devuelve las unidades al inventario y anula el pago. */
function mx_cancelar_pedido( $id, $motivo = '' ) {
	mx_transaccion(
		function () use ( $id, $motivo ) {
			$pedido = MX_Pedido::primero_bloqueado( $id );
			if ( 'Cancelado' === $pedido->Estado ) {
				return;
			}
			foreach ( $pedido->detalles as $detalle ) {
				mx_ejecutar( 'UPDATE {producto} SET Stock = Stock + %d WHERE Id_prod = %d', $detalle->Cantidad, $detalle->crudo( 'Id_producto' ) );
			}
			$pedido->guardar( array( 'Estado' => 'Cancelado' ) + ( $motivo ? array( 'Motivo_novedad' => $motivo ) : array() ) );
			mx_ejecutar( "UPDATE {pago} SET Estado = 'Anulado' WHERE Id_Pago = %d", $pedido->crudo( 'Id_pago' ) );
			mx_notificar(
				$pedido->crudo( 'Id_clie' ),
				"Pedido #$id cancelado",
				"Tu pedido #$id fue cancelado." . ( $motivo ? " Motivo: $motivo" : '' ),
				mx_enlace( 'cliente:seguimiento_pedido', $id )
			);
			foreach ( mx_vendedores_del_pedido( $id ) as $vendedor ) {
				mx_notificar( $vendedor->pk, "Pedido #$id cancelado", "El pedido #$id fue cancelado y las unidades volvieron a tu inventario.", mx_enlace( 'vendedor:pedidos' ) );
			}
		}
	);
}

/** Ventas de un pedido agrupadas por tienda. */
function mx_ventas_por_vendedor( $id_pedido ) {
	return mx_filas( 'SELECT p.Id_ven, SUM(d.Subtotal) AS total FROM {detalle_pedido} d INNER JOIN {producto} p ON p.Id_prod = d.Id_producto WHERE d.Id_pedido = %d GROUP BY p.Id_ven', $id_pedido );
}

/** Marca el pago como reembolsado y descuenta la venta del saldo de cada vendedor. */
function mx_reembolsar_pedido( $pedido ) {
	$cambio = mx_ejecutar( "UPDATE {pago} SET Estado = 'Reembolsado' WHERE Id_Pago = %d AND Estado <> 'Reembolsado'", $pedido->crudo( 'Id_pago' ) );
	if ( $cambio && 'Entregado' === $pedido->Estado ) {
		foreach ( mx_ventas_por_vendedor( $pedido->pk ) as $venta ) {
			mx_ejecutar( 'UPDATE {vendedor} SET saldo = saldo - %f WHERE Id_ven = %d', $venta['total'], $venta['Id_ven'] );
		}
	}
}

/* ---------------------------------------------------------------------
 * Cuentas: el Usuario de MarketExpress es también usuario de WordPress
 * ------------------------------------------------------------------ */

const MX_ROLES_WP = array(
	'Cliente'    => 'mx_cliente',
	'Vendedor'   => 'mx_vendedor',
	'Repartidor' => 'mx_repartidor',
);

/** Crea la cuenta en WordPress (contraseña cifrada y sesión) y en la tabla Usuario. */
function mx_crear_usuario( $datos, $clave ) {
	$login = strlen( $datos['Correo'] ) <= 60 ? $datos['Correo'] : 'mx_' . md5( $datos['Correo'] );
	$id    = wp_insert_user(
		array(
			'user_login'           => $login,
			'user_email'           => $datos['Correo'],
			'user_pass'            => $clave,
			'display_name'         => $datos['Nombre'],
			'role'                 => MX_ROLES_WP[ $datos['TD'] ],
			'show_admin_bar_front' => 'false',
		)
	);
	if ( is_wp_error( $id ) ) {
		throw new MX_Error_Formulario( 'Ya existe una cuenta con este correo.' );
	}
	return MX_Usuario::crear( array( 'Id_usuario' => $id, 'Fecha_registro' => mx_hoy() ) + $datos );
}
