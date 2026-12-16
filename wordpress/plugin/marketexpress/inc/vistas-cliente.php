<?php
/**
 * Acceso, registro y todo lo que hace el cliente.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/* ---------------------------------------------------------------------
 * Acceso
 * ------------------------------------------------------------------ */

/** Busca la cuenta por correo o por celular. Un celular repetido no identifica a nadie. */
function mx_buscar_cuenta( $valor ) {
	if ( false !== strpos( $valor, '@' ) ) {
		return MX_Usuario::primero( 'WHERE t.Correo = %s', strtolower( $valor ) );
	}
	try {
		$celular = mx_limpiar_celular( $valor );
	} catch ( MX_Error_Formulario $e ) {
		return null;
	}
	$iguales = MX_Usuario::lista( 'WHERE t.Telefono = %s LIMIT 2', $celular );
	return 1 === count( $iguales ) ? $iguales[0] : null;
}

/** Abre la sesión de WordPress de la cuenta y conserva el carrito y los favoritos. */
function mx_entrar( $usuario ) {
	session_regenerate_id( true );
	unset( $_SESSION['csrf'], $_SESSION['admin_access_granted'], $_SESSION['admin_access_attempts'] );
	wp_set_current_user( $usuario->pk );
	wp_set_auth_cookie( $usuario->pk, true );
	do_action( 'wp_login', get_userdata( $usuario->pk )->user_login, get_userdata( $usuario->pk ) );
}

function mx_v_login() {
	$u = mx_usuario();
	if ( $u->is_authenticated ) {
		if ( 'Activo' === $u->Estado ) {
			mx_redir( MX_DESTINOS[ $u->TD ] );
		}
		mx_cerrar_sesion();
		mx_aviso( 'error', 'Pendiente' === $u->Estado ? 'Tu cuenta está en revisión. Te avisaremos cuando sea aprobada.' : 'Esta cuenta no está activa.' );
	}
	$form = mx_form_login();
	if ( $form->valido() ) {
		$cuenta = mx_buscar_cuenta( $form->limpio['correo'] );
		$wp     = $cuenta ? get_userdata( $cuenta->pk ) : false;
		if ( ! $wp || ! wp_check_password( $form->limpio['contrasena'], $wp->user_pass, $wp->ID ) ) {
			mx_aviso( 'error', 'El correo o la contraseña no son correctos.' );
		} elseif ( 'Pendiente' === $cuenta->Estado ) {
			mx_aviso( 'error', 'Tu cuenta está en revisión. Te avisaremos cuando sea aprobada.' );
		} elseif ( 'Activo' !== $cuenta->Estado ) {
			mx_aviso( 'error', 'Esta cuenta no está activa.' );
		} else {
			mx_entrar( $cuenta );
			mx_aviso( 'success', "¡Bienvenido, {$cuenta->Nombre}!" );
			mx_volver( MX_DESTINOS[ $cuenta->TD ] );
		}
	}
	mx_mostrar( 'app_usuario/login.html', array( 'form' => $form ) );
}

function mx_v_logout() {
	mx_cerrar_sesion();
	mx_aviso( 'success', 'Has cerrado sesión.' );
	mx_redir( 'inicio_principal' );
}

function mx_v_registro() {
	$u = mx_usuario();
	if ( $u->is_authenticated ) {
		mx_redir( MX_DESTINOS[ $u->TD ] );
	}
	$rol = mx_es_post() ? mx_post( 'role', 'cliente' ) : mx_get( 'role', 'cliente' );
	$rol = in_array( $rol, array( 'cliente', 'vendedor', 'repartidor' ), true ) ? $rol : 'cliente';

	$form = mx_form_registro( $rol );
	if ( $form->valido() ) {
		$d = $form->limpio;
		try {
			$cuenta = mx_transaccion(
				function () use ( $d, $rol ) {
					return mx_guardar_registro( $d, $rol );
				}
			);
		} catch ( MX_Error_Formulario $e ) {
			$form->error( 'correo', $e->getMessage() );
			$cuenta = null;
		}
		if ( $cuenta && 'cliente' === $rol ) {
			mx_entrar( $cuenta );
			mx_aviso( 'success', "¡Bienvenido, {$cuenta->Nombre}!" );
			$destino = mx_get( 'next' );
			mx_ir( mx_destino_seguro( $destino ) ? $destino : mx_url( 'inicio_principal' ) );
		}
		if ( $cuenta ) {
			mx_notificar_administradores(
				'Nueva solicitud de ' . ( 'vendedor' === $rol ? 'tienda' : 'repartidor' ),
				"{$cuenta->Nombre} envió sus documentos para verificación.",
				mx_enlace( 'administrador:verificaciones' )
			);
			mx_aviso( 'success', 'Documentos recibidos. En un plazo de 24 horas revisaremos tu cuenta y te avisaremos por correo.' );
			mx_redir( 'usuario:login' );
		}
	}
	mx_mostrar( 'app_usuario/registro.html', array( 'form' => $form, 'selected_role' => $rol ) );
}

/** Guarda la cuenta y el perfil según el rol. Tiendas y repartidores quedan pendientes. */
function mx_guardar_registro( $d, $rol ) {
	$cuenta = mx_crear_usuario(
		array(
			'Nombre'   => 'vendedor' === $rol ? $d['nombre_negocio'] : $d['nombre'],
			'Correo'   => $d['correo'],
			'Telefono' => $d['telefono'],
			'TD'       => ucfirst( $rol ),
			'Estado'   => 'cliente' === $rol ? 'Activo' : 'Pendiente',
		),
		$d['contrasena']
	);
	if ( 'cliente' === $rol ) {
		MX_Cliente::crear( array( 'Id_clie' => $cuenta->pk, 'Dire' => $d['direccion'] ) );
		return $cuenta;
	}
	$foto      = empty( $d['foto_perfil'] ) ? '' : mx_guardar_foto( $d['foto_perfil'], 'perfiles' );
	$documento = function ( $campo ) use ( $d ) {
		if ( empty( $d[ $campo ] ) ) {
			return '';
		}
		$uuid = mx_guardar_documento( $d[ $campo ] );
		if ( ! $uuid ) {
			throw new RuntimeException( 'No se pudo guardar el documento de verificación.' );
		}
		return mx_enlace( 'usuario:archivo_privado', $uuid );
	};
	if ( 'vendedor' === $rol ) {
		MX_Vendedor::crear(
			array(
				'Id_ven'       => $cuenta->pk,
				'Nom_Nego'     => $d['nombre_negocio'],
				'Dire_Nego'    => mb_substr( "{$d['calle']} {$d['numero']}, {$d['ciudad']}", 0, 200 ),
				'Foto_Perf'    => $foto,
				'nit_rut'      => $d['nit_rut'],
				'rut_foto_url' => $documento( 'rut_imagen' ),
				'verificado'   => 0,
			)
		);
	} else {
		MX_Repartidor::crear(
			array(
				'Id_repar'      => $cuenta->pk,
				'Tipo_Vehi'     => ucfirst( $d['tipo_vehiculo'] ),
				'Num_Lice'      => $d['placa'] ? $d['placa'] : 'N/A',
				'Foto_Docu'     => $documento( 'documento_imagen' ),
				'Foto_Licencia' => $documento( 'licencia_imagen' ),
				'Foto_Soat'     => $documento( 'soat_imagen' ),
				'Foto_Perfil'   => $foto,
				'Veri'          => 0,
				'Gana_Totales'  => 0,
				'disponible'    => 0,
			)
		);
	}
	return $cuenta;
}

/** Entrega un documento de verificación solo a un administrador. */
function mx_v_archivo_privado( $token ) {
	mx_exigir_rol( 'Administrador' );
	if ( wp_is_uuid( $token ) ) {
		foreach ( array( 'jpg' => 'jpeg', 'jpeg' => 'jpeg', 'png' => 'png', 'webp' => 'webp' ) as $ext => $tipo ) {
			$ruta = mx_dir_privado() . "verificacion/$token.$ext";
			if ( is_file( $ruta ) ) {
				nocache_headers();
				header( "Content-Type: image/$tipo" );
				header( 'X-Content-Type-Options: nosniff' );
				header( 'Content-Length: ' . filesize( $ruta ) );
				readfile( $ruta ); // phpcs:ignore
				exit;
			}
		}
	}
	mx_404();
}

function mx_v_recuperar() {
	$form = mx_form_recuperar();
	if ( $form->valido() ) {
		$cuenta = MX_Usuario::primero( 'WHERE t.Correo = %s', strtolower( $form->limpio['correo'] ) );
		$clave  = $cuenta ? get_password_reset_key( get_userdata( $cuenta->pk ) ) : null;
		if ( $cuenta && ! is_wp_error( $clave ) ) {
			$enlace = home_url( mx_enlace( 'usuario:restablecer', $cuenta->pk, $clave ) );
			mx_correo( $cuenta->Correo, 'Recupera tu contraseña de MarketExpress', "Para crear una nueva contraseña, visita este enlace: $enlace" );
		}
		mx_aviso( 'success', '✓ Revisa tu correo para continuar.' );
		mx_redir( 'usuario:recuperar' );
	}
	mx_mostrar( 'app_usuario/recuperar.html', array( 'form' => $form ) );
}

function mx_v_restablecer( $uid, $token ) {
	$wp = get_userdata( (int) $uid );
	$wp = $wp && MX_Usuario::obtener( $uid ) ? check_password_reset_key( $token, $wp->user_login ) : null;
	if ( ! $wp || is_wp_error( $wp ) ) {
		mx_aviso( 'error', 'El enlace no es válido o ya venció.' );
		mx_redir( 'usuario:recuperar' );
	}
	$form = mx_form_restablecer();
	if ( $form->valido() ) {
		reset_password( $wp, $form->limpio['contrasena'] );
		mx_aviso( 'success', 'Tu contraseña fue actualizada.' );
		mx_redir( 'usuario:login' );
	}
	mx_mostrar( 'app_usuario/recuperar_confirmar.html', array( 'form' => $form ) );
}

/* ---------------------------------------------------------------------
 * Catálogo
 * ------------------------------------------------------------------ */

function mx_favoritos() {
	return array_map( 'intval', mx_sesion( 'favoritos', array() ) );
}

function mx_v_catalogo() {
	global $wpdb;
	$query     = mx_get( 'q' );
	$categoria = mx_get( 'categoria' );
	$filtro    = mx_get( 'filtro' );
	$favoritos = mx_favoritos();
	$solo_fav  = '1' === mx_get( 'favoritos' );
	$columnas  = '(SELECT AVG(x.Puntuacion) FROM {puntuacion_producto} x WHERE x.Id_prod = t.Id_prod) AS promedio';
	$buscar    = function ( $resto, $args = array() ) use ( $columnas ) {
		return array_map(
			function ( $fila ) {
				return new MX_Producto( $fila );
			},
			mx_filas( "SELECT t.*, $columnas FROM {producto} t " . MX_Producto::VISIBLES . 'AND t.Stock > 0 ' . $resto, ...$args )
		);
	};

	$donde = '';
	$args  = array();
	if ( '' !== $query ) {
		$donde .= 'AND t.Nom LIKE %s ';
		$args[] = '%' . $wpdb->esc_like( $query ) . '%';
	}
	if ( isset( MX_Producto::CATEGORIAS[ $categoria ] ) ) {
		$donde .= 'AND t.categoria = %s ';
		$args[] = $categoria;
	}
	if ( $solo_fav ) {
		$donde .= 'AND t.Id_prod IN (' . implode( ',', $favoritos ? $favoritos : array( 0 ) ) . ') ';
	}
	if ( 'mas_vendido' === $filtro ) {
		$donde .= 'AND t.mas_vendido = 1 ';
	} elseif ( 'envio_gratis' === $filtro ) {
		$donde .= 'AND t.envio_gratis = 1 ';
	}
	$orden   = 'recomendado' === $filtro ? 'ORDER BY t.mas_vendido DESC, t.Nom' : 'ORDER BY t.mas_vendido DESC, t.Id_prod DESC';
	$portada = '' === $query && '' === $categoria && '' === $filtro && ! $solo_fav;

	$categorias = array();
	foreach ( MX_Producto::CATEGORIAS as $valor => $texto ) {
		$categorias[] = array( $valor, $texto );
	}
	mx_mostrar(
		'app_cliente/inicio.html',
		array(
			'productos'        => $buscar( $donde . $orden, $args ),
			'favoritos'        => $favoritos,
			'solo_favoritos'   => $solo_fav,
			'query'            => $query,
			'categoria_actual' => $categoria,
			'filtro_actual'    => $filtro,
			'categorias'       => $categorias,
			'portada'          => $portada,
			'mas_vendidos'     => $portada ? $buscar( 'AND t.mas_vendido = 1 ORDER BY t.Id_prod DESC LIMIT 10' ) : array(),
			'envio_gratis'     => $portada ? $buscar( 'AND t.envio_gratis = 1 ORDER BY t.Id_prod DESC LIMIT 10' ) : array(),
		)
	);
}

function mx_json( $datos ) {
	nocache_headers();
	wp_send_json( $datos );
}

/** Autocompletado del buscador: hasta 8 productos. */
function mx_v_sugerencias() {
	global $wpdb;
	$query      = mx_get( 'q' );
	$resultados = array();
	if ( mb_strlen( $query ) >= 2 ) {
		$like = '%' . $wpdb->esc_like( $query ) . '%';
		foreach ( MX_Producto::lista( MX_Producto::VISIBLES . 'AND t.Stock > 0 AND (t.Nom LIKE %s OR t.categoria LIKE %s) ORDER BY t.mas_vendido DESC, t.Nom LIMIT 8', $like, $like ) as $p ) {
			$resultados[] = array(
				'nombre'    => $p->Nom,
				'categoria' => $p->get_categoria_display,
				'precio'    => $p->Prec,
				'url'       => mx_url( 'cliente:detalle_producto', $p->pk ),
			);
		}
	}
	mx_json( array( 'resultados' => $resultados ) );
}

/** Producto visible para el cliente o página 404. */
function mx_producto_visible( $id ) {
	$producto = MX_Producto::visible( $id );
	if ( ! $producto ) {
		mx_404();
	}
	return $producto;
}

function mx_v_favorito( $id ) {
	$producto  = mx_producto_visible( $id );
	$favoritos = mx_favoritos();
	$agregado  = ! in_array( $producto->pk, $favoritos, true );
	$favoritos = $agregado ? array_merge( $favoritos, array( $producto->pk ) ) : array_values( array_diff( $favoritos, array( $producto->pk ) ) );

	$_SESSION['favoritos'] = $favoritos;
	if ( isset( $_SERVER['HTTP_ACCEPT'] ) && 'application/json' === $_SERVER['HTTP_ACCEPT'] ) {
		mx_json( array( 'favorito' => $agregado, 'total' => count( $favoritos ) ) );
	}
	mx_volver( 'inicio_principal' );
}

function mx_cliente_compro( $u, $id_producto ) {
	return 'Cliente' === $u->TD && (bool) mx_dato(
		"SELECT COUNT(*) FROM {detalle_pedido} d INNER JOIN {pedido} p ON p.Id_pedido = d.Id_pedido WHERE d.Id_producto = %d AND p.Id_clie = %d AND p.Estado <> 'Cancelado'",
		$id_producto,
		$u->pk
	);
}

function mx_v_detalle_producto( $id ) {
	$producto  = mx_producto_visible( $id );
	$u         = mx_usuario();
	$opiniones = MX_OpinionProducto::lista( 'WHERE t.Id_prod = %d ORDER BY t.Fecha DESC, t.Id_opinion DESC', $id );
	$estrellas = array();
	foreach ( mx_filas( 'SELECT Id_clie, Puntuacion FROM {puntuacion_producto} WHERE Id_prod = %d', $id ) as $fila ) {
		$estrellas[ (int) $fila['Id_clie'] ] = (int) $fila['Puntuacion'];
	}
	foreach ( $opiniones as $opinion ) {
		$autor = $opinion->crudo( 'Id_clie' );
		$opinion->poner( 'estrellas', isset( $estrellas[ $autor ] ) ? $estrellas[ $autor ] : null );
	}
	$total  = count( $estrellas );
	$conteo = array_count_values( $estrellas );
	$barras = array();
	foreach ( array( 5, 4, 3, 2, 1 ) as $n ) {
		$cuantas  = isset( $conteo[ $n ] ) ? $conteo[ $n ] : 0;
		$barras[] = array( 'estrellas' => $n, 'total' => $cuantas, 'porcentaje' => $total ? (int) ( $cuantas * 100 / $total ) : 0 );
	}
	$mia     = isset( $estrellas[ $u->pk ] ) ? $estrellas[ $u->pk ] : null;
	$carrito = mx_sesion( 'carrito', array() );
	mx_mostrar(
		'app_cliente/detalle.html',
		array(
			'producto'           => $producto,
			'opiniones'          => $opiniones,
			'promedio'           => $total ? array_sum( $estrellas ) / $total : null,
			'total_puntuaciones' => $total,
			'barras'             => $barras,
			'form'               => mx_form_opinion( null !== $mia ),
			'reporte_form'       => mx_form_reporte(),
			'puede_opinar'       => mx_cliente_compro( $u, $id ),
			'mi_puntuacion'      => $mia,
			'relacionados'       => MX_Producto::lista( MX_Producto::VISIBLES . 'AND t.categoria = %s AND t.Stock > 0 AND t.Id_prod <> %d LIMIT 4', $producto->categoria, $id ),
			'en_carrito'         => isset( $carrito[ $producto->pk ] ) ? (int) $carrito[ $producto->pk ] : 0,
		)
	);
}

/** Estrellas una sola vez por producto; comentarios, los que quiera. Solo quien compró. */
function mx_v_opinar_producto( $id ) {
	$u        = mx_exigir_rol( 'Cliente' );
	$producto = mx_producto_visible( $id );
	if ( ! mx_cliente_compro( $u, $id ) ) {
		mx_aviso( 'error', 'Puedes opinar sobre productos de tus pedidos.' );
		mx_redir( 'cliente:detalle_producto', $id );
	}
	$form = mx_form_opinion( (bool) mx_dato( 'SELECT COUNT(*) FROM {puntuacion_producto} WHERE Id_prod = %d AND Id_clie = %d', $id, $u->pk ) );
	if ( $form->valido() ) {
		if ( ! empty( $form->limpio['Puntuacion'] ) ) {
			mx_ejecutar( 'INSERT IGNORE INTO {puntuacion_producto} (Puntuacion, Fecha, Id_prod, Id_clie) VALUES (%d, %s, %d, %d)', $form->limpio['Puntuacion'], mx_hoy(), $producto->pk, $u->pk );
		}
		if ( '' !== $form->limpio['Comentario'] ) {
			MX_OpinionProducto::crear( array( 'Comentario' => $form->limpio['Comentario'], 'Fecha' => mx_hoy(), 'Id_prod' => $producto->pk, 'Id_clie' => $u->pk ) );
		}
		mx_aviso( 'success', 'Gracias por tu opinión.' );
	} else {
		$errores = $form->non_field_errors;
		mx_aviso( 'error', $errores ? $errores[0] : 'Revisa tu opinión.' );
	}
	mx_redir( 'cliente:detalle_producto', $id );
}

function mx_v_reportar_producto( $id ) {
	$u        = mx_exigir_rol( 'Cliente' );
	$producto = mx_producto_visible( $id );
	$form     = mx_form_reporte();
	if ( ! $form->valido() ) {
		mx_aviso( 'error', 'Selecciona el motivo del reporte.' );
	} else {
		$nuevo = mx_ejecutar( 'INSERT IGNORE INTO {reporte_producto} (Id_prod, Id_clie, Motivo, Detalle, Fecha) VALUES (%d, %d, %s, %s, %s)', $producto->pk, $u->pk, $form->limpio['Motivo'], $form->limpio['Detalle'], mx_ahora() );
		if ( $nuevo ) {
			mx_notificar_administradores( 'Publicación reportada', "«{$producto->Nom}» fue reportado por un cliente.", mx_enlace( 'administrador:moderacion' ) );
			mx_aviso( 'success', 'Gracias. Revisaremos esta publicación.' );
		} else {
			mx_aviso( 'info', 'Ya habías reportado esta publicación.' );
		}
	}
	mx_redir( 'cliente:detalle_producto', $id );
}

/* ---------------------------------------------------------------------
 * Carrito y pago
 * ------------------------------------------------------------------ */

function mx_items_carrito( $bloquear = false ) {
	$carrito = array_filter( array_map( 'intval', mx_sesion( 'carrito', array() ) ) );
	if ( ! $carrito ) {
		return array();
	}
	$ids       = implode( ',', array_map( 'intval', array_keys( $carrito ) ) );
	$productos = array();
	foreach ( MX_Producto::lista( MX_Producto::VISIBLES . "AND t.Id_prod IN ($ids) ORDER BY t.Id_prod" . ( $bloquear ? ' FOR UPDATE' : '' ) ) as $p ) {
		$productos[ $p->pk ] = $p;
	}
	$items = array();
	foreach ( $carrito as $id => $cantidad ) {
		if ( isset( $productos[ $id ] ) && $cantidad > 0 ) {
			$items[] = array( 'producto' => $productos[ $id ], 'cantidad' => $cantidad, 'subtotal' => $productos[ $id ]->Prec * $cantidad );
		}
	}
	return $items;
}

function mx_v_agregar_carrito( $id ) {
	mx_exigir_rol( 'Cliente' );
	$producto = mx_producto_visible( $id );
	$actual   = isset( $_SESSION['carrito'][ $producto->pk ] ) ? (int) $_SESSION['carrito'][ $producto->pk ] : 0;
	if ( $producto->Stock <= $actual ) {
		mx_aviso( 'error', 'No hay más unidades disponibles.' );
	} else {
		$_SESSION['carrito'][ $producto->pk ] = $actual + 1;
		mx_aviso( 'success', "{$producto->Nom} se agregó al carrito." );
	}
	mx_volver( 'cliente:detalle_producto', $id );
}

function mx_v_carrito() {
	mx_exigir_rol( 'Cliente' );
	$items   = mx_items_carrito();
	$carrito = array();
	foreach ( $items as $item ) {
		$carrito[ $item['producto']->pk ] = $item['cantidad'];
	}
	$_SESSION['carrito'] = $carrito;
	mx_mostrar( 'app_cliente/carrito.html', array( 'items' => $items ) + mx_calcular_totales( $items ) );
}

function mx_v_cambiar_cantidad( $id, $accion ) {
	mx_exigir_rol( 'Cliente' );
	$producto = mx_producto_visible( $id );
	$cantidad = isset( $_SESSION['carrito'][ $producto->pk ] ) ? (int) $_SESSION['carrito'][ $producto->pk ] : 0;
	if ( 'sumar' === $accion ) {
		if ( $cantidad >= $producto->Stock ) {
			mx_aviso( 'error', 'No hay más unidades disponibles.' );
		} else {
			$_SESSION['carrito'][ $producto->pk ] = $cantidad + 1;
		}
	} elseif ( $cantidad <= 1 ) {
		unset( $_SESSION['carrito'][ $producto->pk ] );
	} else {
		$_SESSION['carrito'][ $producto->pk ] = $cantidad - 1;
	}
	mx_redir( 'cliente:carrito' );
}

function mx_v_eliminar_carrito( $id ) {
	mx_exigir_rol( 'Cliente' );
	unset( $_SESSION['carrito'][ (int) $id ] );
	mx_aviso( 'success', 'Producto eliminado del carrito.' );
	mx_redir( 'cliente:carrito' );
}

function mx_v_checkout() {
	$u     = mx_exigir_rol( 'Cliente' );
	$items = mx_items_carrito();
	if ( ! $items ) {
		mx_aviso( 'error', 'Agrega productos antes de realizar el pedido.' );
		mx_redir( 'cliente:inicio' );
	}
	mx_mostrar( 'app_cliente/checkout.html', array( 'items' => $items, 'metodos_pago' => MX_METODOS_PAGO, 'direccion' => $u->cliente->Dire ) + mx_calcular_totales( $items ) );
}

/** Crea el pedido: vuelve a revisar el stock con las filas bloqueadas y lo descuenta. */
function mx_v_confirmar_pago() {
	$u      = mx_exigir_rol( 'Cliente' );
	$metodo = mx_post( 'metodo_pago' );
	if ( ! in_array( $metodo, MX_METODOS_PAGO, true ) ) {
		mx_aviso( 'error', 'Selecciona un medio de pago válido.' );
		mx_redir( 'cliente:checkout' );
	}
	try {
		$id = mx_transaccion(
			function () use ( $u, $metodo ) {
				$items = mx_items_carrito( true );
				if ( ! $items ) {
					throw new MX_Error_Formulario( 'El carrito está vacío.', 1 );
				}
				foreach ( $items as $item ) {
					if ( $item['cantidad'] > $item['producto']->Stock ) {
						throw new MX_Error_Formulario( "No hay suficientes unidades de {$item['producto']->Nom}.", 2 );
					}
				}
				$totales = mx_calcular_totales( $items );
				$pago    = MX_Pago::crear( array( 'Met' => $metodo, 'Fec' => mx_hoy(), 'Val' => $totales['total'] ) );
				$pedido  = MX_Pedido::crear(
					array(
						'Fecha'          => mx_hoy(),
						'Total'          => $totales['total'],
						'Estado'         => 'Pendiente',
						'Id_clie'        => $u->pk,
						'Id_pago'        => $pago->pk,
						'Codigo_entrega' => mx_codigo_entrega(),
					)
				);
				foreach ( $items as $item ) {
					MX_DetallePedido::crear(
						array(
							'Id_pedido'       => $pedido->pk,
							'Id_producto'     => $item['producto']->pk,
							'Cantidad'        => $item['cantidad'],
							'Precio_unitario' => $item['producto']->Prec,
							'Subtotal'        => $item['subtotal'],
						)
					);
					mx_ejecutar( 'UPDATE {producto} SET Stock = Stock - %d WHERE Id_prod = %d', $item['cantidad'], $item['producto']->pk );
				}
				MX_Envio::crear(
					array(
						'Distancia_km'      => 0,
						'Costo_Envio'       => $totales['costo_envio'],
						'Direccion_Entrega' => $u->cliente->Dire,
						'Id_Pedido'         => $pedido->pk,
						'Codigo_paquete'    => mx_codigo_paquete(),
					)
				);
				foreach ( mx_vendedores_del_pedido( $pedido->pk ) as $vendedor ) {
					mx_notificar( $vendedor->pk, "Nuevo pedido #{$pedido->pk}", "{$u->Nombre} compró productos de tu tienda. Confírmalo para empezar a prepararlo.", mx_enlace( 'vendedor:pedidos' ) );
				}
				return $pedido->pk;
			}
		);
	} catch ( MX_Error_Formulario $e ) {
		mx_aviso( 'error', $e->getMessage() );
		mx_redir( 1 === $e->getCode() ? 'cliente:inicio' : 'cliente:carrito' );
	}
	$_SESSION['carrito'] = array();
	mx_aviso( 'success', 'Pedido confirmado.' );
	mx_redir( 'cliente:pedido_confirmado', $id );
}

/* ---------------------------------------------------------------------
 * Pedidos del cliente
 * ------------------------------------------------------------------ */

/** Pedido propio del cliente o página 404. */
function mx_pedido_propio( $id, $u ) {
	$pedido = MX_Pedido::primero( 'WHERE t.Id_pedido = %d AND t.Id_clie = %d', $id, $u->pk );
	if ( ! $pedido ) {
		mx_404();
	}
	return $pedido;
}
function mx_mapa( $direccion ) {
	return 'https://www.google.com/maps/search/?api=1&query=' . urlencode( $direccion );
}

function mx_v_mis_pedidos() {
	$u      = mx_exigir_rol( 'Cliente' );
	$filtro = mx_get( 'filtro' );
	$donde  = array(
		'activos'    => "AND t.Estado NOT IN ('Entregado','Cancelado')",
		'entregados' => "AND t.Estado = 'Entregado'",
		'cancelados' => "AND t.Estado = 'Cancelado'",
	);
	$extra      = isset( $donde[ $filtro ] ) ? $donde[ $filtro ] : '';
	$calificados = array_map( 'intval', array_column( mx_filas( 'SELECT DISTINCT Id_pedido FROM {calificacion} WHERE Id_cliente = %d', $u->pk ), 'Id_pedido' ) );
	mx_mostrar(
		'app_cliente/pedidos.html',
		array(
			'pedidos'          => MX_Pedido::lista( "WHERE t.Id_clie = %d $extra ORDER BY t.Fecha DESC, t.Id_pedido DESC", $u->pk ),
			'filtro'           => $filtro,
			'calificados'      => $calificados,
			'etiquetas_estado' => MX_ETIQUETAS_ESTADO,
		)
	);
}

function mx_v_pedido_confirmado( $id ) {
	$pedido = mx_pedido_propio( $id, mx_exigir_rol( 'Cliente' ) );
	mx_mostrar( 'app_cliente/pedido_confirmado.html', array( 'pedido' => $pedido, 'mapa_url' => mx_mapa( $pedido->envio->Direccion_Entrega ) ) );
}

function mx_v_seguimiento( $id ) {
	$pedido = mx_pedido_propio( $id, mx_exigir_rol( 'Cliente' ) );
	$pasos  = array( 'Pendiente', 'Confirmado', 'Listo', 'En_camino', 'Entregado' );
	// «Preparando» comparte paso con «Confirmado» en la línea de tiempo.
	$actual = array_search( 'Preparando' === $pedido->Estado ? 'Confirmado' : $pedido->Estado, $pasos, true );
	$actual = false === $actual ? -1 : $actual;
	$recibido = (bool) $pedido->Fecha_confirmacion_cliente;
	$linea    = array();
	foreach ( $pasos as $i => $estado ) {
		$linea[] = array(
			'estado'     => $estado,
			'etiqueta'   => mx_etiqueta_estado( $estado ),
			'completado' => $actual >= $i,
			'actual'     => $actual === $i && ! ( $recibido && 'Entregado' === $estado ),
		);
	}
	$linea[] = array( 'estado' => 'Recibido', 'etiqueta' => 'Recibido por ti', 'completado' => $recibido, 'actual' => $recibido );
	$reclamo = $pedido->reclamo;
	mx_mostrar(
		'app_cliente/seguimiento.html',
		array(
			'pedido'          => $pedido,
			'mapa_url'        => mx_mapa( $pedido->envio->Direccion_Entrega ),
			'linea_tiempo'    => $linea,
			'etiqueta_estado' => mx_etiqueta_estado( $pedido->Estado ),
			'repartidor'      => $pedido->envio->Id_Repartidor,
			'reclamo'         => $reclamo,
			'reclamo_form'    => mx_form_reclamo( $pedido->espera_confirmacion_cliente ? 'No_entregado' : null ),
			'puede_reclamar'  => ! $reclamo && in_array( $pedido->Estado, array( 'Entregado', 'En_camino' ), true ),
			'calificado'      => count( $pedido->calificaciones ) > 0,
		)
	);
}

function mx_v_cancelar_pedido( $id ) {
	$pedido = mx_pedido_propio( $id, mx_exigir_rol( 'Cliente' ) );
	if ( ! $pedido->cancelable ) {
		mx_aviso( 'error', 'Este pedido ya está en preparación y no se puede cancelar.' );
	} else {
		mx_cancelar_pedido( $pedido->pk, 'Cancelado por el cliente.' );
		mx_aviso( 'success', "Cancelaste el pedido #{$pedido->pk}." );
	}
	mx_redir( 'cliente:seguimiento_pedido', $id );
}

function mx_v_confirmar_recibido( $id ) {
	$u      = mx_exigir_rol( 'Cliente' );
	$pedido = mx_pedido_propio( $id, $u );
	$hecho  = $pedido->espera_confirmacion_cliente
		? mx_ejecutar( "UPDATE {pedido} SET Fecha_confirmacion_cliente = %s WHERE Id_pedido = %d AND Estado = 'Entregado' AND Fecha_confirmacion_cliente IS NULL", mx_ahora(), $pedido->pk )
		: 0;
	if ( ! $hecho ) {
		mx_aviso( 'error', 'Este pedido no está esperando tu confirmación.' );
		mx_redir( 'cliente:seguimiento_pedido', $id );
	}
	$repartidor = $pedido->envio->crudo( 'Id_Repartidor' );
	if ( $repartidor ) {
		mx_notificar( $repartidor, "Pedido #{$pedido->pk} recibido", "{$u->Nombre} confirmó que recibió el pedido #{$pedido->pk}.", mx_enlace( 'repartidor:inicio' ) );
	}
	mx_aviso( 'success', 'Gracias por confirmar que recibiste tu pedido.' );
	if ( $repartidor && ! $pedido->calificaciones ) {
		mx_redir( 'calificacion:crear', $id );
	}
	mx_redir( 'cliente:seguimiento_pedido', $id );
}

function mx_v_abrir_reclamo( $id ) {
	$u      = mx_exigir_rol( 'Cliente' );
	$pedido = mx_pedido_propio( $id, $u );
	if ( $pedido->reclamo || ! in_array( $pedido->Estado, array( 'Entregado', 'En_camino' ), true ) ) {
		mx_aviso( 'error', 'No puedes abrir un reclamo para este pedido.' );
		mx_redir( 'cliente:seguimiento_pedido', $id );
	}
	$form = mx_form_reclamo();
	if ( $form->valido() ) {
		$reclamo = MX_Reclamo::crear( array( 'Id_pedido' => $pedido->pk, 'Motivo' => $form->limpio['Motivo'], 'Descripcion' => $form->limpio['Descripcion'], 'Fecha' => mx_ahora() ) );
		mx_notificar_administradores( "Nuevo reclamo · pedido #{$pedido->pk}", "{$u->Nombre}: {$reclamo->get_Motivo_display}.", mx_enlace( 'administrador:disputas' ) );
		mx_aviso( 'success', 'Recibimos tu reclamo. Te responderemos pronto.' );
	} else {
		mx_aviso( 'error', 'Describe el problema para poder revisarlo.' );
	}
	mx_redir( 'cliente:seguimiento_pedido', $id );
}

/** Calificación del repartidor: una por pedido entregado. */
function mx_v_calificar( $id ) {
	$u      = mx_exigir_rol( 'Cliente' );
	$pedido = mx_pedido_propio( $id, $u );
	if ( 'Entregado' !== $pedido->Estado ) {
		mx_404();
	}
	$repartidor = $pedido->envio->Id_Repartidor;
	if ( ! $repartidor ) {
		mx_aviso( 'error', 'Este pedido no tiene un repartidor asignado.' );
		mx_redir( 'cliente:pedidos' );
	}
	if ( $pedido->calificaciones ) {
		mx_aviso( 'info', 'Ya calificaste este pedido.' );
		mx_redir( 'cliente:pedidos' );
	}
	$form = mx_form_calificacion();
	if ( $form->valido() ) {
		MX_Calificacion::crear(
			array(
				'Puntuacion'    => (int) $form->limpio['Puntuacion'],
				'Comentario'    => $form->limpio['Comentario'],
				'Fecha'         => mx_hoy(),
				'Id_pedido'     => $pedido->pk,
				'Id_cliente'    => $u->pk,
				'Id_repartidor' => $repartidor->pk,
			)
		);
		mx_aviso( 'success', 'Gracias por calificar tu entrega.' );
		mx_redir( 'cliente:pedidos' );
	}
	mx_mostrar( 'app_calificacion/formulario.html', array( 'form' => $form, 'pedido' => $pedido, 'repartidor' => $repartidor ) );
}

/* ---------------------------------------------------------------------
 * Perfil y notificaciones
 * ------------------------------------------------------------------ */

function mx_v_mi_perfil() {
	$u = mx_exigir_rol( 'Cliente' );
	mx_mostrar(
		'app_cliente/perfil.html',
		array(
			'cliente'         => $u->cliente,
			'usuario'         => $u,
			'total_pedidos'   => MX_Pedido::contar( 'WHERE t.Id_clie = %d', $u->pk ),
			'pedidos_activos' => MX_Pedido::contar( "WHERE t.Id_clie = %d AND t.Estado NOT IN ('Entregado','Cancelado')", $u->pk ),
			'total_opiniones' => MX_OpinionProducto::contar( 'WHERE t.Id_clie = %d', $u->pk ),
		)
	);
}

function mx_v_editar_perfil_cliente() {
	$u       = mx_exigir_rol( 'Cliente' );
	$cliente = $u->cliente;
	$form    = mx_form_perfil_cliente( $cliente, $u );
	if ( $form->valido() ) {
		$cambios = array( 'Dire' => $form->limpio['Dire'] );
		if ( $form->limpio['Foto_perfil'] ) {
			$cambios['Foto_perfil'] = mx_guardar_foto( $form->limpio['Foto_perfil'], 'perfiles' );
		}
		$cliente->guardar( $cambios );
		$u->guardar( array( 'Telefono' => $form->limpio['telefono'] ) );
		mx_aviso( 'success', 'Perfil actualizado.' );
		mx_redir( 'cliente:perfil' );
	}
	mx_mostrar( 'app_cliente/editar_perfil.html', array( 'form' => $form, 'cliente' => $cliente ) );
}

function mx_v_notificaciones() {
	$u     = mx_exigir_sesion();
	$bases = array( 'Vendedor' => 'app_vendedor/base.html', 'Repartidor' => 'app_repartidor/base.html', 'Administrador' => 'app_administrador/base.html' );
	$base  = isset( $bases[ $u->TD ] ) ? $bases[ $u->TD ] : 'app_cliente/base.html';
	if ( 'Administrador' === $u->TD && ! mx_sesion( 'admin_access_granted' ) ) {
		$base = 'app_cliente/base.html';
	}
	mx_mostrar(
		'app_notificacion/lista.html',
		array( 'notificaciones' => MX_Notificacion::lista( 'WHERE t.Id_usuario = %d ORDER BY t.Fecha DESC, t.Id_notificacion DESC LIMIT 50', $u->pk ), 'base' => $base )
	);
}

function mx_v_abrir_notificacion( $id ) {
	$u     = mx_exigir_sesion();
	$aviso = MX_Notificacion::primero( 'WHERE t.Id_notificacion = %d AND t.Id_usuario = %d', $id, $u->pk );
	if ( ! $aviso ) {
		mx_404();
	}
	if ( ! $aviso->Leida ) {
		$aviso->guardar( array( 'Leida' => 1 ) );
	}
	$destino = mx_base() . $aviso->Enlace;
	mx_ir( $aviso->Enlace && mx_destino_seguro( $destino ) ? $destino : mx_url( 'notificacion:lista' ) );
}

function mx_v_marcar_leidas() {
	$u = mx_exigir_sesion();
	mx_ejecutar( 'UPDATE {notificacion} SET Leida = 1 WHERE Id_usuario = %d AND Leida = 0', $u->pk );
	mx_redir( 'notificacion:lista' );
}
