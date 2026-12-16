<?php
/**
 * Plugin Name: MarketExpress
 * Description: Marketplace completo con cuentas de Cliente, Vendedor, Repartidor y Administrador: catálogo, carrito, pedidos, entregas con código QR, calificaciones, reclamos, finanzas, notificaciones y reportes.
 * Version: 1.0.0
 * Author: Anderson
 * Requires PHP: 7.4
 * Text Domain: marketexpress
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

define( 'MX_VERSION', '1.0.0' );
define( 'MX_DIR', plugin_dir_path( __FILE__ ) );
define( 'MX_URL', plugin_dir_url( __FILE__ ) );

foreach ( array( 'ayudas', 'plantillas', 'modelos', 'formularios', 'servicios', 'rutas', 'vistas-cliente', 'vistas-operacion', 'vistas-administrador', 'qr-excel', 'instalar' ) as $mx_archivo ) {
	require_once MX_DIR . "inc/$mx_archivo.php";
}

register_activation_hook( __FILE__, 'mx_activar' );

// Atiende las pantallas de MarketExpress; lo demás sigue siendo WordPress normal.
add_action( 'wp_loaded', 'mx_atender' );

/* ---------------------------------------------------------------------
 * Cuentas de MarketExpress dentro de WordPress
 * ------------------------------------------------------------------ */

function mx_tiene_rol_mx( $usuario ) {
	return $usuario instanceof WP_User && array_intersect( array_values( MX_ROLES_WP ), (array) $usuario->roles );
}

// Una cuenta pendiente o bloqueada tampoco entra por wp-login.php.
add_filter(
	'authenticate',
	function ( $usuario ) {
		if ( mx_tiene_rol_mx( $usuario ) ) {
			$cuenta = MX_Usuario::obtener( $usuario->ID );
			if ( ! $cuenta || 'Activo' !== $cuenta->Estado ) {
				return new WP_Error( 'mx_inactiva', 'Esta cuenta no está activa.' );
			}
		}
		return $usuario;
	},
	100
);

// Clientes, vendedores y repartidores usan sus paneles, no el escritorio de WordPress.
add_action(
	'admin_init',
	function () {
		if ( ! wp_doing_ajax() && mx_tiene_rol_mx( wp_get_current_user() ) ) {
			mx_redir( 'inicio_principal' );
		}
	}
);
add_filter(
	'show_admin_bar',
	function ( $mostrar ) {
		return mx_tiene_rol_mx( wp_get_current_user() ) ? false : $mostrar;
	}
);

// Si WordPress borra una cuenta, su historial de pedidos se conserva inactivo.
add_action(
	'deleted_user',
	function ( $id ) {
		mx_ejecutar( "UPDATE {usuario} SET Estado = 'Inactivo' WHERE Id_usuario = %d", $id );
	}
);

/* ---------------------------------------------------------------------
 * Página del plugin en el escritorio de WordPress
 * ------------------------------------------------------------------ */

add_action(
	'admin_menu',
	function () {
		add_menu_page( 'MarketExpress', 'MarketExpress', 'manage_options', 'marketexpress', 'mx_pagina_ajustes', 'dashicons-store', 26 );
	}
);

function mx_pagina_ajustes() {
	if ( ! current_user_can( 'manage_options' ) ) {
		return;
	}
	if ( isset( $_POST['mx_clave'] ) && check_admin_referer( 'mx_ajustes' ) ) {
		$clave = trim( sanitize_text_field( wp_unslash( $_POST['mx_clave'] ) ) );
		if ( strlen( $clave ) < 5 ) {
			echo '<div class="notice notice-error"><p>La clave debe tener al menos 5 caracteres.</p></div>';
		} else {
			update_option( 'mx_clave_admin', $clave, false );
			echo '<div class="notice notice-success"><p>Clave de administración actualizada.</p></div>';
		}
	}
	$conteos = array(
		'Usuarios'  => MX_Usuario::contar(),
		'Tiendas'   => MX_Vendedor::contar(),
		'Productos' => MX_Producto::contar(),
		'Pedidos'   => MX_Pedido::contar(),
	);
	$pantallas = array( 'Tienda' => 'inicio_principal', 'Iniciar sesión' => 'login', 'Crear cuenta' => 'register', 'Panel de administración' => 'administrador:inicio' );
	?>
	<div class="wrap">
		<h1>MarketExpress</h1>
		<p>
			<?php foreach ( $pantallas as $texto => $ruta ) : ?>
				<a class="button" href="<?php echo esc_url( mx_url( $ruta ) ); ?>"><?php echo esc_html( $texto ); ?></a>
			<?php endforeach; ?>
		</p>
		<table class="widefat striped" style="max-width:420px">
			<?php foreach ( $conteos as $texto => $total ) : ?>
				<tr><td><?php echo esc_html( $texto ); ?></td><td><strong><?php echo (int) $total; ?></strong></td></tr>
			<?php endforeach; ?>
		</table>
		<h2>Clave privada de administración</h2>
		<p>Es la clave que pide el escudo rojo. Cámbiala antes de publicar la página en internet.</p>
		<form method="post">
			<?php wp_nonce_field( 'mx_ajustes' ); ?>
			<input type="password" name="mx_clave" class="regular-text" minlength="5" autocomplete="new-password" placeholder="Nueva clave" required>
			<?php submit_button( 'Guardar clave', 'primary', 'submit', false ); ?>
		</form>
	</div>
	<?php
}
