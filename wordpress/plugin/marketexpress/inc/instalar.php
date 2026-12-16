<?php
/**
 * Instalación: tablas, roles de WordPress, enlaces y catálogo de demostración.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

function mx_activar() {
	mx_crear_tablas();
	foreach ( MX_ROLES_WP as $nombre => $rol ) {
		add_role( $rol, "$nombre (MarketExpress)", array( 'read' => true ) );
	}
	mx_registrar_administradores();
	mx_preparar_privado();
	// Las plantillas y los datos no se abren directamente desde el navegador.
	foreach ( array( 'plantillas', 'datos', 'inc' ) as $carpeta ) {
		if ( ! is_file( MX_DIR . "$carpeta/.htaccess" ) ) {
			file_put_contents( MX_DIR . "$carpeta/.htaccess", "Require all denied\n" ); // phpcs:ignore
		}
	}
	mx_sembrar_catalogo();
	mx_activar_enlaces();
}

/** Los administradores de WordPress también son administradores de MarketExpress. */
function mx_registrar_administradores() {
	foreach ( get_users( array( 'role' => 'administrator' ) ) as $wp ) {
		if ( ! MX_Usuario::obtener( $wp->ID ) ) {
			MX_Usuario::crear(
				array(
					'Id_usuario'     => $wp->ID,
					'Nombre'         => $wp->display_name,
					'Correo'         => strtolower( $wp->user_email ),
					'Fecha_registro' => substr( $wp->user_registered, 0, 10 ),
					'TD'             => 'Administrador',
					'Estado'         => 'Activo',
				)
			);
			mx_ejecutar( "INSERT IGNORE INTO {administrador} (Id_admin, Nivel_Acceso) VALUES (%d, 'Total')", $wp->ID );
		}
	}
}

/** Dos tiendas de demostración con productos de las 16 categorías. Se puede repetir sin duplicar. */
function mx_sembrar_catalogo() {
	$tiendas = json_decode( file_get_contents( MX_DIR . 'datos/catalogo.json' ), true ); // phpcs:ignore
	$destino = mx_dir_medios() . 'productos/catalogo/';
	wp_mkdir_p( $destino );
	foreach ( $tiendas as $tienda ) {
		$cuenta = MX_Usuario::primero( 'WHERE t.Correo = %s', $tienda['correo'] );
		if ( ! $cuenta ) {
			$cuenta = mx_crear_usuario(
				array( 'Nombre' => 'Catálogo de demostración', 'Correo' => $tienda['correo'], 'Telefono' => $tienda['telefono'], 'TD' => 'Vendedor', 'Estado' => 'Activo' ),
				wp_generate_password( 40, true, true ) // Nadie la conoce: la cuenta es solo para mostrar productos.
			);
			MX_Vendedor::crear( array( 'Id_ven' => $cuenta->pk, 'Nom_Nego' => $tienda['tienda'], 'Dire_Nego' => 'Bogotá, Colombia', 'verificado' => 1 ) );
		}
		foreach ( $tienda['productos'] as $p ) {
			if ( MX_Producto::contar( 'WHERE t.Id_ven = %d AND t.Nom = %s', $cuenta->pk, $p['Nom'] ) ) {
				continue;
			}
			$foto = $p['foto'];
			unset( $p['foto'] );
			if ( $foto && ( is_file( $destino . $foto ) || copy( MX_DIR . 'datos/fotos/' . $foto, $destino . $foto ) ) ) {
				$p['Foto_url'] = 'productos/catalogo/' . $foto;
			}
			MX_Producto::crear( $p + array( 'Id_ven' => $cuenta->pk, 'Fec_regis' => mx_hoy(), 'Meto_pago_preferido' => 'Efectivo' ) );
		}
	}
}

/** Enlaces limpios (/login/, /vendedor/...): necesita las reglas de WordPress en .htaccess. */
function mx_activar_enlaces() {
	global $wp_rewrite;
	if ( ! get_option( 'permalink_structure' ) ) {
		$wp_rewrite->set_permalink_structure( '/%postname%/' );
	}
	flush_rewrite_rules( false );
	require_once ABSPATH . 'wp-admin/includes/misc.php';
	insert_with_markers( ABSPATH . '.htaccess', 'WordPress', explode( "\n", $wp_rewrite->mod_rewrite_rules() ) );
}
