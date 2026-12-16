<?php
/**
 * Panel del vendedor, catálogo de la tienda y panel del repartidor.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/** Serie de los últimos 7 días con el porcentaje frente al día más alto. */
function mx_serie_7_dias( $totales, $extra = array() ) {
	$dias = array();
	for ( $i = 6; $i >= 0; $i-- ) {
		$fecha  = mx_dia( mx_hoy(), -$i );
		$dias[] = array(
			'fecha'    => $fecha,
			'total'    => isset( $totales[ $fecha ] ) ? (float) $totales[ $fecha ] : 0.0,
			'entregas' => isset( $extra[ $fecha ] ) ? (int) $extra[ $fecha ] : 0,
		);
	}
	$maximo = max( array_column( $dias, 'total' ) );
	foreach ( $dias as &$dia ) {
		$dia['porcentaje'] = $maximo ? (int) ( $dia['total'] * 100 / $maximo ) : 0;
	}
	return $dias;
}

/* ---------------------------------------------------------------------
 * Vendedor
 * ------------------------------------------------------------------ */

const MX_DE_LA_TIENDA = 'WHERE t.Id_pedido IN (SELECT d.Id_pedido FROM {detalle_pedido} d INNER JOIN {producto} p ON p.Id_prod = d.Id_producto WHERE p.Id_ven = %d) ';

/** Pedidos que incluyen productos de la tienda; cada uno solo con sus propios productos. */
function mx_pedidos_de_tienda( $id_ven, $resto = '', ...$args ) {
	$pedidos = MX_Pedido::lista( MX_DE_LA_TIENDA . $resto, $id_ven, ...$args );
	foreach ( $pedidos as $pedido ) {
		$pedido->poner( 'mis_detalles', MX_DetallePedido::lista( 'INNER JOIN {producto} p ON p.Id_prod = t.Id_producto WHERE t.Id_pedido = %d AND p.Id_ven = %d', $pedido->pk, $id_ven ) );
	}
	return $pedidos;
}

function mx_v_vendedor() {
	$u        = mx_exigir_rol( 'Vendedor' );
	$id       = $u->pk;
	$de_venta = "FROM {detalle_pedido} d INNER JOIN {producto} p ON p.Id_prod = d.Id_producto INNER JOIN {pedido} o ON o.Id_pedido = d.Id_pedido WHERE p.Id_ven = %d AND o.Estado = 'Entregado' ";
	$por_dia  = array_column( mx_filas( "SELECT o.Fecha, SUM(d.Subtotal) AS total $de_venta AND o.Fecha >= %s GROUP BY o.Fecha", $id, mx_dia( mx_hoy(), -6 ) ), 'total', 'Fecha' );
	$serie    = mx_serie_7_dias( $por_dia );
	mx_mostrar(
		'app_vendedor/inicio.html',
		array(
			'vendedor'              => $u->vendedor,
			'pedidos'               => mx_pedidos_de_tienda( $id, "AND t.Estado NOT IN ('Entregado','Cancelado') ORDER BY t.Fecha DESC, t.Id_pedido DESC LIMIT 8" ),
			'total_ventas'          => (float) mx_dato( "SELECT SUM(d.Subtotal) $de_venta", $id ),
			'ventas_hoy'            => $serie[6]['total'],
			'ventas_semana'         => array_sum( array_column( $serie, 'total' ) ),
			'ventas_7_dias'         => $serie,
			'productos_activos'     => MX_Producto::contar( 'WHERE t.Id_ven = %d AND t.activo = 1 AND t.moderado = 0', $id ),
			'productos_sin_stock'   => MX_Producto::contar( 'WHERE t.Id_ven = %d AND t.activo = 1 AND t.Stock = 0', $id ),
			'calificacion_promedio' => mx_dato( 'SELECT AVG(x.Puntuacion) FROM {puntuacion_producto} x INNER JOIN {producto} p ON p.Id_prod = x.Id_prod WHERE p.Id_ven = %d', $id ),
			'pedidos_pendientes'    => MX_Pedido::contar( MX_DE_LA_TIENDA . "AND t.Estado = 'Pendiente'", $id ),
			'mas_vendidos'          => mx_filas( "SELECT p.Nom AS Id_producto__Nom, SUM(d.Cantidad) AS unidades, SUM(d.Subtotal) AS total $de_venta GROUP BY p.Id_prod, p.Nom ORDER BY unidades DESC LIMIT 5", $id ),
			'etiquetas_estado'      => MX_ETIQUETAS_ESTADO,
		)
	);
}

function mx_v_pedidos_vendedor() {
	$u      = mx_exigir_rol( 'Vendedor' );
	$filtro = mx_get( 'estado', 'activos' );
	$orden  = 'ORDER BY t.Fecha DESC, t.Id_pedido DESC LIMIT 100';
	if ( 'activos' === $filtro ) {
		$pedidos = mx_pedidos_de_tienda( $u->pk, "AND t.Estado NOT IN ('Entregado','Cancelado') $orden" );
	} elseif ( isset( MX_ETIQUETAS_ESTADO[ $filtro ] ) ) {
		$pedidos = mx_pedidos_de_tienda( $u->pk, "AND t.Estado = %s $orden", $filtro );
	} else {
		$pedidos = mx_pedidos_de_tienda( $u->pk, $orden );
	}
	$conteos = array_column( mx_filas( 'SELECT t.Estado, COUNT(*) AS total FROM {pedido} t ' . MX_DE_LA_TIENDA . 'GROUP BY t.Estado', $u->pk ), 'total', 'Estado' );
	mx_mostrar(
		'app_vendedor/pedidos.html',
		array( 'vendedor' => $u->vendedor, 'pedidos' => $pedidos, 'filtro' => $filtro, 'conteos' => $conteos, 'etiquetas_estado' => MX_ETIQUETAS_ESTADO )
	);
}

function mx_v_editar_negocio() {
	$u        = mx_exigir_rol( 'Vendedor' );
	$vendedor = $u->vendedor;
	$form     = mx_form_negocio(
		array(
			'nombre_negocio'  => $vendedor->Nom_Nego,
			'direccion'       => $vendedor->Dire_Nego,
			'telefono'        => $u->Telefono,
			'banco'           => $vendedor->banco,
			'cuenta_bancaria' => $vendedor->cuenta_bancaria,
		)
	);
	if ( $form->valido() ) {
		$d       = $form->limpio;
		$cambios = array( 'Nom_Nego' => $d['nombre_negocio'], 'Dire_Nego' => $d['direccion'], 'banco' => $d['banco'], 'cuenta_bancaria' => $d['cuenta_bancaria'] );
		if ( $d['foto_perfil'] ) {
			$cambios['Foto_Perf'] = mx_guardar_foto( $d['foto_perfil'], 'perfiles/negocios' );
		}
		$vendedor->guardar( $cambios );
		$u->guardar( array( 'Telefono' => $d['telefono'] ) );
		mx_aviso( 'success', 'Los datos de tu negocio fueron actualizados.' );
		mx_redir( 'vendedor:inicio' );
	}
	mx_mostrar( 'app_vendedor/editar_negocio.html', array( 'form' => $form, 'vendedor' => $vendedor ) );
}

/** Finanzas: saldo, retiros y solicitud de un retiro nuevo. */
function mx_v_retiro() {
	$u    = mx_exigir_rol( 'Vendedor' );
	$id   = $u->pk;
	$form = mx_form_retiro();
	if ( $form->valido() ) {
		$monto = $form->limpio['monto'];
		$hecho = mx_transaccion(
			function () use ( $form, $id, $monto ) {
				$vendedor = MX_Vendedor::primero_bloqueado( $id );
				if ( '' === (string) $vendedor->cuenta_bancaria ) {
					$form->error( null, 'Vincula una cuenta bancaria en «Mi negocio» antes de retirar.' );
					return false;
				}
				if ( $monto > $vendedor->saldo ) {
					$form->error( 'monto', 'El monto supera tu saldo disponible.' );
					return false;
				}
				mx_ejecutar( 'UPDATE {vendedor} SET saldo = saldo - %f WHERE Id_ven = %d', $monto, $id );
				MX_RetiroDinero::crear( array( 'vendedor' => $id, 'monto' => $monto, 'fecha' => mx_hoy() ) );
				mx_notificar_administradores( 'Solicitud de retiro', "{$vendedor->Nom_Nego} solicitó retirar " . mx_cop( $monto ) . '.', mx_enlace( 'administrador:retiros' ) );
				return true;
			}
		);
		if ( $hecho ) {
			mx_aviso( 'success', 'Retiro en proceso.' );
			mx_redir( 'vendedor:solicitar_retiro' );
		}
	}
	$suma = function ( $estado ) use ( $id ) {
		return (float) mx_dato( 'SELECT SUM(monto) FROM {retiro_dinero} WHERE vendedor = %d AND estado = %s', $id, $estado );
	};
	mx_mostrar(
		'app_vendedor/retiro.html',
		array(
			'form'          => $form,
			'vendedor'      => MX_Vendedor::obtener( $id ),
			'retiros'       => MX_RetiroDinero::lista( 'WHERE t.vendedor = %d ORDER BY t.fecha DESC, t.id DESC LIMIT 20', $id ),
			'total_vendido' => (float) mx_dato( "SELECT SUM(d.Subtotal) FROM {detalle_pedido} d INNER JOIN {producto} p ON p.Id_prod = d.Id_producto INNER JOIN {pedido} o ON o.Id_pedido = d.Id_pedido WHERE p.Id_ven = %d AND o.Estado = 'Entregado'", $id ),
			'en_proceso'    => $suma( 'Pendiente' ),
			'retirado'      => $suma( 'Aprobado' ),
		)
	);
}

/** Pedido de la tienda o página 404. */
function mx_pedido_de_tienda( $id, $id_ven ) {
	$pedidos = mx_pedidos_de_tienda( $id_ven, 'AND t.Id_pedido = %d', $id );
	if ( ! $pedidos ) {
		mx_404();
	}
	return $pedidos[0];
}

function mx_v_marcar_pedido( $id ) {
	$u      = mx_exigir_rol( 'Vendedor' );
	$pedido = mx_pedido_de_tienda( $id, $u->pk );
	$nuevo  = mx_post( 'estado', 'Listo' );
	if ( ! mx_puede_cambiar( MX_CAMBIOS_VENDEDOR, $pedido->Estado, $nuevo ) ) {
		mx_aviso( 'error', 'El pedido no puede avanzar desde su estado actual.' );
	} elseif ( count( mx_vendedores_del_pedido( $pedido->pk ) ) > 1 ) {
		mx_aviso( 'error', 'Este pedido incluye varios vendedores y requiere coordinación administrativa.' );
	} else {
		mx_cambiar_estado( $pedido, $nuevo, 'Cancelado' === $nuevo ? 'El vendedor no pudo atender el pedido.' : '' );
		if ( 'Listo' === $nuevo ) {
			mx_avisar_repartidores( $pedido->pk );
		}
		$mensajes = array(
			'Confirmado' => 'Pedido confirmado. Ya puedes prepararlo.',
			'Preparando' => 'El pedido está en preparación.',
			'Listo'      => 'El pedido está listo para despacho.',
			'Cancelado'  => 'El pedido fue cancelado y el stock se restableció.',
		);
		mx_aviso( 'success', $mensajes[ $nuevo ] );
	}
	mx_volver( 'vendedor:inicio' );
}

function mx_avisar_repartidores( $id_pedido ) {
	foreach ( MX_Repartidor::lista( "INNER JOIN {usuario} u ON u.Id_usuario = t.Id_repar WHERE t.disponible = 1 AND t.Veri = 1 AND u.Estado = 'Activo' LIMIT 50" ) as $repartidor ) {
		mx_notificar( $repartidor->pk, 'Nuevo pedido disponible', "El pedido #$id_pedido está listo para recoger.", mx_enlace( 'repartidor:inicio' ) );
	}
}

/** Etiqueta de envío con el código del paquete en QR. */
function mx_v_etiqueta( $id ) {
	$u      = mx_exigir_rol( 'Vendedor' );
	$pedido = mx_pedido_de_tienda( $id, $u->pk );
	if ( in_array( $pedido->Estado, array( 'Pendiente', 'Cancelado' ), true ) ) {
		mx_aviso( 'error', 'Confirma el pedido antes de imprimir la etiqueta.' );
		mx_redir( 'vendedor:pedidos' );
	}
	$codigo   = $pedido->envio->Codigo_paquete;
	$unidades = 0;
	foreach ( $pedido->mis_detalles as $detalle ) {
		$unidades += $detalle->Cantidad;
	}
	mx_mostrar(
		'app_vendedor/etiqueta.html',
		array(
			'vendedor' => $u->vendedor,
			'pedido'   => $pedido,
			'codigo'   => $codigo,
			'qr_svg'   => new MX_Seguro( mx_qr_svg( "MX|{$pedido->pk}|$codigo" ) ),
			'unidades' => $unidades,
		)
	);
}

/* ---------------------------------------------------------------------
 * Productos de la tienda
 * ------------------------------------------------------------------ */

function mx_v_productos() {
	global $wpdb;
	$u      = mx_exigir_rol( 'Vendedor' );
	$query  = mx_get( 'q' );
	$estado = mx_get( 'estado' );
	$donde  = 'WHERE t.Id_ven = %d ';
	$args   = array( $u->pk );
	if ( '' !== $query ) {
		$donde .= 'AND t.Nom LIKE %s ';
		$args[] = '%' . $wpdb->esc_like( $query ) . '%';
	}
	$filtros = array( 'publicados' => 'AND t.activo = 1 AND t.moderado = 0 ', 'pausados' => 'AND t.activo = 0 ', 'sin_stock' => 'AND t.Stock = 0 ' );
	$donde  .= isset( $filtros[ $estado ] ) ? $filtros[ $estado ] : '';
	mx_mostrar(
		'app_producto/inicio.html',
		array( 'vendedor' => $u->vendedor, 'productos' => MX_Producto::lista( $donde . 'ORDER BY t.activo DESC, t.Nom', ...$args ), 'query' => $query, 'estado' => $estado )
	);
}

/** Producto de la tienda en sesión o página 404. */
function mx_producto_propio( $id, $u ) {
	$producto = MX_Producto::primero( 'WHERE t.Id_prod = %d AND t.Id_ven = %d', $id, $u->pk );
	if ( ! $producto ) {
		mx_404();
	}
	return $producto;
}

function mx_datos_producto( $form ) {
	$datos = $form->limpio;
	$foto  = $datos['Foto_url'];
	unset( $datos['Foto_url'] );
	if ( $foto ) {
		$datos['Foto_url'] = mx_guardar_foto( $foto, 'productos' );
	}
	return $datos;
}

function mx_v_publicar_producto() {
	$u    = mx_exigir_rol( 'Vendedor' );
	$form = mx_form_producto();
	if ( $form->valido() ) {
		MX_Producto::crear( mx_datos_producto( $form ) + array( 'Id_ven' => $u->pk, 'Fec_regis' => mx_hoy(), 'Meto_pago_preferido' => 'Efectivo' ) );
		mx_aviso( 'success', 'Producto publicado exitosamente.' );
		mx_redir( 'producto:inicio' );
	}
	mx_mostrar( 'app_producto/formulario.html', array( 'form' => $form, 'titulo' => 'Agregar producto' ) );
}

function mx_v_editar_producto( $id ) {
	$producto = mx_producto_propio( $id, mx_exigir_rol( 'Vendedor' ) );
	$inicial  = array();
	foreach ( array( 'Nom', 'Prec', 'Stock', 'Desc_text', 'categoria', 'mas_vendido', 'envio_gratis' ) as $campo ) {
		$inicial[ $campo ] = $producto->crudo( $campo );
	}
	$form = mx_form_producto( $inicial );
	if ( $form->valido() ) {
		$producto->guardar( mx_datos_producto( $form ) );
		mx_aviso( 'success', 'Producto actualizado.' );
		mx_redir( 'producto:inicio' );
	}
	mx_mostrar( 'app_producto/formulario.html', array( 'form' => $form, 'titulo' => 'Editar producto', 'producto' => $producto ) );
}

function mx_v_cambiar_publicacion( $id ) {
	$producto = mx_producto_propio( $id, mx_exigir_rol( 'Vendedor' ) );
	if ( $producto->moderado ) {
		mx_aviso( 'error', 'Esta publicación fue pausada por moderación y no se puede reactivar.' );
	} else {
		$activo = $producto->activo ? 0 : 1;
		$producto->guardar( array( 'activo' => $activo ) );
		mx_aviso( 'success', 'El producto quedó ' . ( $activo ? 'publicado' : 'pausado' ) . '.' );
	}
	mx_redir( 'producto:inicio' );
}

function mx_v_eliminar_producto( $id ) {
	$producto = mx_producto_propio( $id, mx_exigir_rol( 'Vendedor' ) );
	if ( MX_DetallePedido::contar( 'WHERE t.Id_producto = %d', $producto->pk ) ) {
		$producto->guardar( array( 'activo' => 0 ) );
		mx_aviso( 'success', 'El producto fue archivado para conservar el historial de pedidos.' );
	} else {
		$producto->borrar();
		mx_aviso( 'success', 'El producto fue eliminado.' );
	}
	mx_redir( 'producto:inicio' );
}

/* ---------------------------------------------------------------------
 * Repartidor
 * ------------------------------------------------------------------ */

function mx_navegar( $direccion ) {
	return 'https://www.google.com/maps/dir/?api=1&destination=' . urlencode( $direccion );
}

function mx_v_repartidor() {
	$u  = mx_exigir_rol( 'Repartidor' );
	$id = $u->pk;

	$poner_tienda = function ( $envio ) {
		$tiendas = mx_vendedores_del_pedido( $envio->crudo( 'Id_Pedido' ) );
		$envio->poner( 'tienda', $tiendas ? $tiendas[0] : null );
		return $envio->tienda;
	};
	$envios = MX_Envio::lista( "WHERE t.Id_Repartidor = %d AND t.Estado_envio IN ('Repartidor_asignado','Recogido','En_camino','Novedad') ORDER BY t.Id_Envio DESC", $id );
	foreach ( $envios as $envio ) {
		$tienda = $poner_tienda( $envio );
		$envio->poner( 'navegar_tienda', $tienda ? mx_navegar( $tienda->Dire_Nego ) : '' );
		$envio->poner( 'navegar_cliente', mx_navegar( $envio->Direccion_Entrega ) );
		$envio->poner( 'unidades', (int) mx_dato( 'SELECT SUM(Cantidad) FROM {detalle_pedido} WHERE Id_pedido = %d', $envio->crudo( 'Id_Pedido' ) ) );
	}
	$disponibles = MX_Envio::lista( "INNER JOIN {pedido} p ON p.Id_pedido = t.Id_Pedido WHERE t.Id_Repartidor IS NULL AND t.Estado_envio = 'Sin_asignar' AND p.Estado = 'Listo' ORDER BY t.Id_Envio" );
	array_map( $poner_tienda, $disponibles );

	$hoy       = mx_hoy();
	$lunes     = mx_dia( $hoy, 1 - (int) mx_fecha( $hoy, 'N' ) );
	$entregado = "FROM {envio} t WHERE t.Id_Repartidor = %d AND t.Estado_envio = 'Entregado' ";
	$filas     = mx_filas( "SELECT DATE(t.Fecha_entrega) AS dia, SUM(t.Costo_Envio) AS total, COUNT(*) AS cantidad $entregado AND DATE(t.Fecha_entrega) >= %s GROUP BY dia", $id, mx_dia( $hoy, -6 ) );
	$historial = MX_Envio::lista( "WHERE t.Id_Repartidor = %d AND t.Estado_envio = 'Entregado' ORDER BY t.Fecha_entrega DESC, t.Id_Envio DESC LIMIT 15", $id );
	foreach ( $historial as $envio ) {
		$envio->poner( 'dia', $envio->Fecha_entrega );
	}
	mx_mostrar(
		'app_repartidor/inicio.html',
		array(
			'repartidor'         => $u->repartidor,
			'envios'             => $envios,
			'disponibles'        => $disponibles,
			'historial_entregas' => $historial,
			'ganancias_hoy'      => (float) mx_dato( "SELECT SUM(t.Costo_Envio) $entregado AND DATE(t.Fecha_entrega) = %s", $id, $hoy ),
			'ganancias_semana'   => (float) mx_dato( "SELECT SUM(t.Costo_Envio) $entregado AND DATE(t.Fecha_entrega) >= %s", $id, $lunes ),
			'entregas_totales'   => (int) mx_dato( "SELECT COUNT(*) $entregado", $id ),
			'calificacion'       => mx_dato( 'SELECT AVG(Puntuacion) FROM {calificacion} WHERE Id_repartidor = %d', $id ),
			'ultimos_7_dias'     => mx_serie_7_dias( array_column( $filas, 'total', 'dia' ), array_column( $filas, 'cantidad', 'dia' ) ),
			'motivos_novedad'    => MX_MOTIVOS_NOVEDAD,
		)
	);
}

function mx_v_editar_perfil_repartidor() {
	$u          = mx_exigir_rol( 'Repartidor' );
	$repartidor = $u->repartidor;
	$form       = mx_form_perfil_repartidor(
		array(
			'nombre'        => $u->Nombre,
			'telefono'      => $u->Telefono,
			'tipo_vehiculo' => $repartidor->Tipo_Vehi,
			'placa'         => 'N/A' === $repartidor->Num_Lice ? '' : $repartidor->Num_Lice,
		)
	);
	if ( $form->valido() ) {
		$d       = $form->limpio;
		$cambios = array( 'Tipo_Vehi' => $d['tipo_vehiculo'], 'Num_Lice' => $d['placa'] ? $d['placa'] : 'N/A' );
		if ( $d['foto_perfil'] ) {
			$cambios['Foto_Perfil'] = mx_guardar_foto( $d['foto_perfil'], 'perfiles/repartidores' );
		}
		$repartidor->guardar( $cambios );
		$u->guardar( array( 'Nombre' => $d['nombre'], 'Telefono' => $d['telefono'] ) );
		wp_update_user( array( 'ID' => $u->pk, 'display_name' => $d['nombre'] ) );
		mx_aviso( 'success', 'Tu perfil fue actualizado.' );
		mx_redir( 'repartidor:inicio' );
	}
	mx_mostrar( 'app_repartidor/editar_perfil.html', array( 'form' => $form, 'repartidor' => $repartidor ) );
}

function mx_v_disponibilidad() {
	$u          = mx_exigir_rol( 'Repartidor' );
	$disponible = 'si' === mx_post( 'disponible' );
	$u->repartidor->guardar( array( 'disponible' => $disponible ? 1 : 0 ) );
	mx_aviso( 'success', 'Tu estado ahora es: ' . ( $disponible ? 'disponible' : 'no disponible' ) . '.' );
	mx_redir( 'repartidor:inicio' );
}

/** La actualización condicional garantiza que solo un repartidor se quede con la ruta. */
function mx_v_aceptar_envio( $id ) {
	$u          = mx_exigir_rol( 'Repartidor' );
	$repartidor = $u->repartidor;
	if ( ! $repartidor->disponible || ! $repartidor->Veri ) {
		mx_aviso( 'error', 'Debes estar disponible y verificado para aceptar rutas.' );
		mx_redir( 'repartidor:inicio' );
	}
	$asignado = mx_ejecutar(
		"UPDATE {envio} t INNER JOIN {pedido} p ON p.Id_pedido = t.Id_Pedido SET t.Id_Repartidor = %d, t.Estado_envio = 'Repartidor_asignado'
		WHERE t.Id_Envio = %d AND t.Id_Repartidor IS NULL AND t.Estado_envio = 'Sin_asignar' AND p.Estado = 'Listo'",
		$u->pk,
		$id
	);
	if ( ! $asignado ) {
		mx_aviso( 'error', 'Este pedido ya fue aceptado o no está disponible.' );
		mx_redir( 'repartidor:inicio' );
	}
	$pedido = MX_Envio::obtener( $id )->Id_Pedido;
	mx_notificar( $pedido->crudo( 'Id_clie' ), 'Repartidor asignado', "{$u->Nombre} recogerá tu pedido #{$pedido->pk}.", mx_enlace( 'cliente:seguimiento_pedido', $pedido->pk ) );
	foreach ( mx_vendedores_del_pedido( $pedido->pk ) as $vendedor ) {
		mx_notificar( $vendedor->pk, 'Repartidor en camino a tu tienda', "{$u->Nombre} recogerá el pedido #{$pedido->pk}. Ten lista la etiqueta.", mx_enlace( 'vendedor:pedidos' ) );
	}
	mx_aviso( 'success', "Aceptaste la ruta del pedido #{$pedido->pk}." );
	mx_redir( 'repartidor:inicio' );
}

/** Recogida con código del paquete, entrega con código del cliente, novedades y reintentos. */
function mx_v_estado_envio( $id ) {
	$u        = mx_exigir_rol( 'Repartidor' );
	$accion   = mx_post( 'accion' );
	$acciones = array( // acción => [estados de origen, estado del envío, estado del pedido].
		'recogido'   => array( array( 'Repartidor_asignado' ), 'En_camino', 'En_camino' ),
		'en_camino'  => array( array( 'Recogido' ), 'En_camino', 'En_camino' ),
		'entregado'  => array( array( 'En_camino' ), 'Entregado', 'Entregado' ),
		'novedad'    => array( array( 'Recogido', 'En_camino' ), 'Novedad', null ),
		'reintentar' => array( array( 'Novedad' ), 'En_camino', null ),
	);
	$no_toca  = 'La acción no corresponde al estado actual del envío.';
	if ( ! isset( $acciones[ $accion ] ) ) {
		mx_aviso( 'error', $no_toca );
		mx_redir( 'repartidor:inicio' );
	}
	list( $origenes, $estado_envio, $estado_pedido ) = $acciones[ $accion ];

	try {
		$envio = mx_transaccion(
			function () use ( $id, $u, $accion, $origenes, $estado_envio, $estado_pedido, $no_toca ) {
				$envio = MX_Envio::primero_bloqueado( $id );
				if ( ! $envio || $envio->crudo( 'Id_Repartidor' ) !== $u->pk || ! in_array( $envio->Estado_envio, $origenes, true ) ) {
					throw new MX_Error_Formulario( $no_toca );
				}
				$pedido      = $envio->Id_Pedido;
				$para_envio  = array( 'Estado_envio' => $estado_envio );
				$para_pedido = $estado_pedido ? array( 'Estado' => $estado_pedido ) : array();

				if ( 'recogido' === $accion ) {
					// El QR trae «MX|pedido|código»; se acepta escaneado o digitado.
					$partes = explode( '|', strtoupper( mx_post( 'codigo_paquete' ) ) );
					if ( $envio->Codigo_paquete && end( $partes ) !== $envio->Codigo_paquete ) {
						throw new MX_Error_Formulario( 'El código del paquete no coincide con la etiqueta.' );
					}
				} elseif ( 'entregado' === $accion ) {
					if ( ! hash_equals( (string) $pedido->Codigo_entrega, mx_post( 'codigo_entrega' ) ) ) {
						throw new MX_Error_Formulario( 'El código de entrega no es correcto. Pídeselo al cliente.' );
					}
					$foto = isset( $_FILES['foto_entrega'] ) ? $_FILES['foto_entrega'] : null; // phpcs:ignore
					if ( $foto && UPLOAD_ERR_NO_FILE !== $foto['error'] ) {
						$error = mx_error_imagen( $foto );
						if ( $error ) {
							throw new MX_Error_Formulario( $error );
						}
						$para_pedido['Foto_entrega'] = mx_guardar_foto( $foto, 'entregas' );
					}
					$para_envio['Fecha_entrega'] = mx_ahora();
				} elseif ( 'novedad' === $accion ) {
					$motivo = mx_post( 'motivo' );
					if ( ! in_array( $motivo, MX_MOTIVOS_NOVEDAD, true ) ) {
						throw new MX_Error_Formulario( 'Selecciona el motivo de la novedad.' );
					}
					$para_pedido['Motivo_novedad'] = trim( "$motivo. " . mb_substr( mx_post( 'detalle' ), 0, 300 ) );
					$para_envio['Intentos']        = $envio->Intentos + 1;
				}
				$envio->guardar( $para_envio );
				if ( $para_pedido ) {
					$pedido->guardar( $para_pedido );
				}
				if ( 'entregado' === $accion ) {
					// Los saldos se suman una sola vez: la fila del envío está bloqueada.
					mx_ejecutar( 'UPDATE {repartidor} SET Gana_Totales = Gana_Totales + %f WHERE Id_repar = %d', $envio->Costo_Envio, $u->pk );
					foreach ( mx_ventas_por_vendedor( $pedido->pk ) as $venta ) {
						mx_ejecutar( 'UPDATE {vendedor} SET saldo = saldo + %f WHERE Id_ven = %d', $venta['total'], $venta['Id_ven'] );
					}
				}
				return MX_Envio::obtener( $id );
			}
		);
	} catch ( MX_Error_Formulario $e ) {
		mx_aviso( 'error', $e->getMessage() );
		mx_redir( 'repartidor:inicio' );
	}

	$pedido  = $envio->Id_Pedido;
	$cliente = $pedido->crudo( 'Id_clie' );
	$enlace  = mx_enlace( 'cliente:seguimiento_pedido', $pedido->pk );
	if ( 'recogido' === $accion || 'en_camino' === $accion ) {
		mx_notificar( $cliente, 'Tu pedido va en camino', "El pedido #{$pedido->pk} salió hacia tu dirección.", $enlace );
		mx_aviso( 'success', 'Paquete verificado. Ya puedes navegar hacia el cliente.' );
	} elseif ( 'entregado' === $accion ) {
		mx_notificar( $cliente, 'Pedido entregado', "Entregamos tu pedido #{$pedido->pk}. ¡Califica tu experiencia!", $enlace, true );
		foreach ( mx_vendedores_del_pedido( $pedido->pk ) as $vendedor ) {
			mx_notificar( $vendedor->pk, "Pedido #{$pedido->pk} entregado", 'La venta ya se sumó a tu saldo disponible.', mx_enlace( 'vendedor:solicitar_retiro' ) );
		}
		mx_aviso( 'success', 'Entrega completada.' );
	} elseif ( 'novedad' === $accion ) {
		mx_notificar( $cliente, 'Novedad en tu entrega', "No pudimos entregar el pedido #{$pedido->pk}: {$pedido->Motivo_novedad} Programaremos un nuevo intento.", $enlace );
		mx_notificar_administradores( "Novedad en el pedido #{$pedido->pk}", "{$u->Nombre}: {$pedido->Motivo_novedad} (intento {$envio->Intentos}).", mx_enlace( 'envio:inicio' ) );
		mx_aviso( 'success', 'Novedad reportada. Soporte y el cliente fueron notificados.' );
	} else {
		mx_aviso( 'success', 'Reintento de entrega en curso.' );
	}
	mx_redir( 'repartidor:inicio' );
}
