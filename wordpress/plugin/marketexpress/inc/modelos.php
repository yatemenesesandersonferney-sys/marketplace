<?php
/**
 * Modelos y base de datos. Son las mismas 18 tablas del modelo relacional de
 * MarketExpress, con los mismos campos. La contraseña y la sesión las maneja WordPress:
 * cada Usuario es también un usuario de WordPress con el mismo número.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

function mx_tabla( $nombre ) {
	global $wpdb;
	return $wpdb->prefix . 'mx_' . $nombre;
}

/* ---------------------------------------------------------------------
 * Consultas (siempre con parámetros preparados)
 * ------------------------------------------------------------------ */

/** Reemplaza {tabla} por su nombre real y prepara los valores. */
function mx_sql( $sql, $args = array() ) {
	global $wpdb;
	$sql = preg_replace_callback(
		'/\{([a-z_]+)\}/',
		function ( $m ) {
			return '`' . mx_tabla( $m[1] ) . '`';
		},
		$sql
	);
	return $args ? $wpdb->prepare( $sql, $args ) : $sql; // phpcs:ignore
}
function mx_filas( $sql, ...$args ) {
	global $wpdb;
	return $wpdb->get_results( mx_sql( $sql, $args ), ARRAY_A ); // phpcs:ignore
}
function mx_dato( $sql, ...$args ) {
	global $wpdb;
	return $wpdb->get_var( mx_sql( $sql, $args ) ); // phpcs:ignore
}
/** Ejecuta un cambio y devuelve cuántas filas cambió. */
function mx_ejecutar( $sql, ...$args ) {
	global $wpdb;
	$filas = $wpdb->query( mx_sql( $sql, $args ) ); // phpcs:ignore
	if ( false === $filas ) {
		throw new RuntimeException( 'Error de base de datos: ' . $wpdb->last_error );
	}
	MX_Modelo::olvidar();
	return (int) $filas;
}
/** Todo o nada: si algo falla, no queda nada a medias. */
function mx_transaccion( $funcion ) {
	global $wpdb;
	$wpdb->query( 'START TRANSACTION' );
	try {
		$resultado = $funcion();
		$wpdb->query( 'COMMIT' );
		return $resultado;
	} catch ( Throwable $e ) {
		$wpdb->query( 'ROLLBACK' );
		MX_Modelo::olvidar();
		throw $e;
	}
}

/* ---------------------------------------------------------------------
 * Modelo base
 * ------------------------------------------------------------------ */

abstract class MX_Modelo {
	const TABLA    = '';
	const PK       = 'id';
	const REL      = array(); // campo => Modelo al que apunta.
	const INVERSAS = array(); // nombre => [Modelo, campo, es_uno, orden].
	const ENTEROS  = array();
	const DECIMALES = array();
	const FOTOS    = array(); // Campos que guardan la ruta de una foto pública.
	const RUTAS    = array(); // Campos que guardan un enlace interno.
	const OPCIONES = array(); // campo => [valor => etiqueta].

	private static $cache = array();
	protected $datos      = array();
	protected $extra      = array();
	protected $relaciones = array();

	public function __construct( $fila ) {
		foreach ( $fila as $k => $v ) {
			if ( null !== $v && ( static::PK === $k || isset( static::REL[ $k ] ) || in_array( $k, static::ENTEROS, true ) ) ) {
				$v = (int) $v;
			} elseif ( null !== $v && in_array( $k, static::DECIMALES, true ) ) {
				$v = (float) $v;
			}
			$this->datos[ $k ] = $v;
		}
	}

	public static function olvidar() {
		self::$cache = array();
	}

	/** Lista de objetos: «SELECT t.* FROM tabla t» + $resto. */
	public static function lista( $resto = '', ...$args ) {
		$objetos = array();
		foreach ( mx_filas( 'SELECT t.* FROM {' . static::TABLA . '} t ' . $resto, ...$args ) as $fila ) {
			$objetos[] = new static( $fila );
		}
		return $objetos;
	}
	public static function primero( $resto = '', ...$args ) {
		$lista = static::lista( $resto . ' LIMIT 1', ...$args );
		return $lista ? $lista[0] : null;
	}
	/** Lee la fila y la bloquea hasta que termine la transacción. */
	public static function primero_bloqueado( $id ) {
		self::olvidar();
		$lista = static::lista( 'WHERE t.`' . static::PK . '` = %d FOR UPDATE', $id );
		return $lista ? $lista[0] : null;
	}
	public static function contar( $resto = '', ...$args ) {
		return (int) mx_dato( 'SELECT COUNT(DISTINCT t.`' . static::PK . '`) FROM {' . static::TABLA . '} t ' . $resto, ...$args );
	}
	public static function obtener( $id ) {
		if ( ! $id ) {
			return null;
		}
		$clave = static::class . ':' . (int) $id;
		if ( ! array_key_exists( $clave, self::$cache ) ) {
			self::$cache[ $clave ] = static::primero( 'WHERE t.`' . static::PK . '` = %d', $id );
		}
		return self::$cache[ $clave ];
	}
	public static function crear( $datos ) {
		global $wpdb;
		if ( false === $wpdb->insert( mx_tabla( static::TABLA ), $datos ) ) {
			throw new RuntimeException( 'No se pudo guardar: ' . $wpdb->last_error );
		}
		$id = isset( $datos[ static::PK ] ) ? $datos[ static::PK ] : $wpdb->insert_id;
		self::olvidar();
		return static::obtener( $id );
	}
	public function guardar( $cambios ) {
		global $wpdb;
		if ( false === $wpdb->update( mx_tabla( static::TABLA ), $cambios, array( static::PK => $this->pk ) ) ) {
			throw new RuntimeException( 'No se pudo guardar: ' . $wpdb->last_error );
		}
		$this->datos      = array_merge( $this->datos, $cambios );
		$this->relaciones = array();
		self::olvidar();
	}
	public function borrar() {
		global $wpdb;
		$wpdb->delete( mx_tabla( static::TABLA ), array( static::PK => $this->pk ) );
		self::olvidar();
	}
	public function poner( $clave, $valor ) {
		$this->extra[ $clave ] = $valor;
		return $this;
	}
	/** Valor guardado tal cual, sin seguir relaciones. */
	public function crudo( $clave ) {
		return isset( $this->datos[ $clave ] ) ? $this->datos[ $clave ] : null;
	}

	public function __isset( $clave ) {
		return null !== $this->__get( $clave );
	}

	public function __get( $clave ) {
		if ( array_key_exists( $clave, $this->extra ) ) {
			return $this->extra[ $clave ];
		}
		if ( 'pk' === $clave ) {
			return $this->datos[ static::PK ];
		}
		if ( method_exists( $this, 'p_' . $clave ) ) {
			return $this->{'p_' . $clave}();
		}
		if ( isset( static::REL[ $clave ] ) ) {
			$modelo = static::REL[ $clave ];
			return $modelo::obtener( $this->crudo( $clave ) );
		}
		if ( isset( static::INVERSAS[ $clave ] ) ) {
			if ( ! array_key_exists( $clave, $this->relaciones ) ) {
				list( $modelo, $campo, $uno, $orden ) = static::INVERSAS[ $clave ];
				$this->relaciones[ $clave ] = $uno
					? $modelo::primero( "WHERE t.`$campo` = %d", $this->pk )
					: $modelo::lista( "WHERE t.`$campo` = %d ORDER BY $orden", $this->pk );
			}
			return $this->relaciones[ $clave ];
		}
		if ( preg_match( '/^get_(.+)_display$/', $clave, $m ) ) {
			$valor = $this->crudo( $m[1] );
			return isset( static::OPCIONES[ $m[1] ][ $valor ] ) ? static::OPCIONES[ $m[1] ][ $valor ] : $valor;
		}
		if ( in_array( $clave, static::FOTOS, true ) ) {
			return empty( $this->datos[ $clave ] ) ? null : new MX_Archivo( $this->datos[ $clave ] );
		}
		if ( in_array( $clave, static::RUTAS, true ) ) {
			return empty( $this->datos[ $clave ] ) ? '' : mx_base() . $this->datos[ $clave ];
		}
		if ( '_id' === substr( $clave, -3 ) && array_key_exists( substr( $clave, 0, -3 ), $this->datos ) ) {
			return $this->datos[ substr( $clave, 0, -3 ) ];
		}
		return isset( $this->datos[ $clave ] ) ? $this->datos[ $clave ] : null;
	}
}

/* ---------------------------------------------------------------------
 * Modelos
 * ------------------------------------------------------------------ */

class MX_Usuario extends MX_Modelo {
	const TABLA    = 'usuario';
	const PK       = 'Id_usuario';
	const INVERSAS = array(
		'cliente'    => array( 'MX_Cliente', 'Id_clie', true, '' ),
		'vendedor'   => array( 'MX_Vendedor', 'Id_ven', true, '' ),
		'repartidor' => array( 'MX_Repartidor', 'Id_repar', true, '' ),
	);
	public $is_authenticated = true;

	protected function p_es_administrador() {
		return 'Administrador' === $this->crudo( 'TD' );
	}
	/** Igual que en el proyecto original: el escudo rojo le pide la clave privada. */
	protected function p_puede_entrar_admin() {
		return in_array( $this->crudo( 'TD' ), array( 'Administrador', 'Cliente' ), true );
	}
	protected function p_get_short_name() {
		return strtok( (string) $this->crudo( 'Nombre' ), ' ' );
	}
	protected function p_is_authenticated() {
		return true;
	}
}

/** Visitante sin sesión. */
class MX_Anonimo {
	public $is_authenticated   = false;
	public $puede_entrar_admin = false;
	public $TD                 = '';
	public $pk                 = 0;
}

class MX_Cliente extends MX_Modelo {
	const TABLA = 'cliente';
	const PK    = 'Id_clie';
	const REL   = array( 'Id_clie' => 'MX_Usuario' );
	const FOTOS = array( 'Foto_perfil' );
}

class MX_Vendedor extends MX_Modelo {
	const TABLA     = 'vendedor';
	const PK        = 'Id_ven';
	const REL       = array( 'Id_ven' => 'MX_Usuario' );
	const ENTEROS   = array( 'verificado' );
	const DECIMALES = array( 'saldo' );
	const RUTAS     = array( 'rut_foto_url' );
}

class MX_Repartidor extends MX_Modelo {
	const TABLA     = 'repartidor';
	const PK        = 'Id_repar';
	const REL       = array( 'Id_repar' => 'MX_Usuario' );
	const ENTEROS   = array( 'Veri', 'disponible' );
	const DECIMALES = array( 'Gana_Totales' );
	const RUTAS     = array( 'Foto_Docu', 'Foto_Licencia', 'Foto_Soat' );
}

class MX_Banner extends MX_Modelo {
	const TABLA   = 'banner';
	const PK      = 'Id_banner';
	const ENTEROS = array( 'Activo' );
}

class MX_Producto extends MX_Modelo {
	const TABLA      = 'producto';
	const PK         = 'Id_prod';
	const CATEGORIAS = array(
		'Computadores'      => 'Computadores y portátiles',
		'Celulares'         => 'Celulares y tablets',
		'Audio'             => 'Audio y video',
		'Videojuegos'       => 'Videojuegos',
		'Electrodomesticos' => 'Electrodomésticos',
		'Hogar'             => 'Hogar y muebles',
		'Ropa'              => 'Ropa y calzado',
		'Accesorios'        => 'Accesorios',
		'Deportes'          => 'Deportes',
		'Suplementos'       => 'Suplementos',
		'Belleza'           => 'Belleza y cuidado personal',
		'Juguetes'          => 'Juguetes y bebés',
		'Libros'            => 'Libros y papelería',
		'Mascotas'          => 'Mascotas',
		'Herramientas'      => 'Herramientas y ferretería',
		'Mercado'           => 'Mercado y bebidas',
	);
	const REL        = array( 'Id_ven' => 'MX_Vendedor' );
	const ENTEROS    = array( 'Stock', 'activo', 'mas_vendido', 'envio_gratis', 'moderado' );
	const DECIMALES  = array( 'Prec', 'promedio' );
	const FOTOS      = array( 'Foto_url' );
	const OPCIONES   = array( 'categoria' => self::CATEGORIAS );
	const INVERSAS   = array(
		'reportes' => array( 'MX_ReporteProducto', 'Id_prod', false, 't.Fecha DESC' ),
	);
	/** Lo que un cliente puede ver: publicado, sin moderar y de una tienda verificada y activa. */
	const VISIBLES = 'INNER JOIN {vendedor} v ON v.Id_ven = t.Id_ven INNER JOIN {usuario} u ON u.Id_usuario = v.Id_ven
		WHERE t.activo = 1 AND t.moderado = 0 AND v.verificado = 1 AND u.Estado = \'Activo\' ';

	public static function visible( $id ) {
		return self::primero( self::VISIBLES . 'AND t.Id_prod = %d', $id );
	}
}

class MX_ReporteProducto extends MX_Modelo {
	const TABLA    = 'reporte_producto';
	const PK       = 'Id_reporte';
	const REL      = array( 'Id_prod' => 'MX_Producto', 'Id_clie' => 'MX_Cliente' );
	const MOTIVOS  = array(
		'Prohibido' => 'Contenido prohibido',
		'Falso'     => 'Producto falso o engañoso',
		'Precio'    => 'Precio abusivo',
		'Otro'      => 'Otro motivo',
	);
	const OPCIONES = array( 'Motivo' => self::MOTIVOS );
}

class MX_Pago extends MX_Modelo {
	const TABLA     = 'pago';
	const PK        = 'Id_Pago';
	const DECIMALES = array( 'Val' );
	const INVERSAS  = array( 'pedido' => array( 'MX_Pedido', 'Id_pago', true, '' ) );
}

class MX_Pedido extends MX_Modelo {
	const TABLA     = 'pedido';
	const PK        = 'Id_pedido';
	const REL       = array( 'Id_clie' => 'MX_Cliente', 'Id_pago' => 'MX_Pago' );
	const DECIMALES = array( 'Total' );
	const FOTOS     = array( 'Foto_entrega' );
	const ESTADOS   = array( 'Pendiente', 'Confirmado', 'Preparando', 'Listo', 'En_camino', 'Entregado', 'Cancelado' );
	const INVERSAS  = array(
		'detalles'       => array( 'MX_DetallePedido', 'Id_pedido', false, 't.Id_detalle' ),
		'envio'          => array( 'MX_Envio', 'Id_Pedido', true, '' ),
		'reclamo'        => array( 'MX_Reclamo', 'Id_pedido', true, '' ),
		'calificaciones' => array( 'MX_Calificacion', 'Id_pedido', false, 't.Id_calificacion' ),
	);

	protected function p_cancelable() {
		return in_array( $this->crudo( 'Estado' ), array( 'Pendiente', 'Confirmado' ), true );
	}
	protected function p_espera_confirmacion_cliente() {
		return 'Entregado' === $this->crudo( 'Estado' ) && ! $this->crudo( 'Fecha_confirmacion_cliente' ) && ! $this->reclamo;
	}
}

class MX_Reclamo extends MX_Modelo {
	const TABLA    = 'reclamo';
	const PK       = 'Id_reclamo';
	const REL      = array( 'Id_pedido' => 'MX_Pedido' );
	const MOTIVOS  = array(
		'No_entregado' => 'No recibí el pedido',
		'Defectuoso'   => 'Producto defectuoso o dañado',
		'Incompleto'   => 'Pedido incompleto',
		'Otro'         => 'Otro motivo',
	);
	const OPCIONES = array( 'Motivo' => self::MOTIVOS );
}

class MX_DetallePedido extends MX_Modelo {
	const TABLA     = 'detalle_pedido';
	const PK        = 'Id_detalle';
	const REL       = array( 'Id_pedido' => 'MX_Pedido', 'Id_producto' => 'MX_Producto' );
	const ENTEROS   = array( 'Cantidad' );
	const DECIMALES = array( 'Precio_unitario', 'Subtotal' );
}

class MX_Envio extends MX_Modelo {
	const TABLA     = 'envio';
	const PK        = 'Id_Envio';
	const REL       = array( 'Id_Pedido' => 'MX_Pedido', 'Id_Repartidor' => 'MX_Repartidor' );
	const ENTEROS   = array( 'Intentos' );
	const DECIMALES = array( 'Distancia_km', 'Costo_Envio' );
	const ESTADOS   = array(
		'Sin_asignar'         => 'Sin asignar',
		'Repartidor_asignado' => 'Repartidor asignado',
		'Recogido'            => 'Recogido',
		'En_camino'           => 'En camino',
		'Entregado'           => 'Entregado',
		'Novedad'             => 'Novedad',
	);
	const OPCIONES  = array( 'Estado_envio' => self::ESTADOS );
}

class MX_Calificacion extends MX_Modelo {
	const TABLA   = 'calificacion';
	const PK      = 'Id_calificacion';
	const REL     = array( 'Id_pedido' => 'MX_Pedido', 'Id_cliente' => 'MX_Cliente', 'Id_repartidor' => 'MX_Repartidor' );
	const ENTEROS = array( 'Puntuacion' );
}

class MX_OpinionProducto extends MX_Modelo {
	const TABLA = 'opinion_producto';
	const PK    = 'Id_opinion';
	const REL   = array( 'Id_prod' => 'MX_Producto', 'Id_clie' => 'MX_Cliente' );
}

class MX_Notificacion extends MX_Modelo {
	const TABLA   = 'notificacion';
	const PK      = 'Id_notificacion';
	const REL     = array( 'Id_usuario' => 'MX_Usuario' );
	const ENTEROS = array( 'Leida' );
}

class MX_RetiroDinero extends MX_Modelo {
	const TABLA     = 'retiro_dinero';
	const PK        = 'id';
	const DECIMALES = array( 'monto' );
	const REL       = array( 'vendedor' => 'MX_Vendedor' );
}

/* ---------------------------------------------------------------------
 * Creación de las tablas
 * ------------------------------------------------------------------ */

function mx_crear_tablas() {
	global $wpdb;
	$fin    = ') ENGINE=InnoDB ' . $wpdb->get_charset_collate();
	$tablas = array(
		'usuario'             => "Id_usuario BIGINT UNSIGNED NOT NULL PRIMARY KEY, Nombre VARCHAR(100) NOT NULL, Correo VARCHAR(100) NOT NULL,
			Telefono VARCHAR(20) NOT NULL DEFAULT '', Fecha_registro DATE NOT NULL,
			Estado ENUM('Activo','Inactivo','Bloqueado','Pendiente') NOT NULL DEFAULT 'Activo', Genero VARCHAR(20) NOT NULL DEFAULT '',
			TD ENUM('Cliente','Vendedor','Repartidor','Administrador') NOT NULL DEFAULT 'Cliente', Motivo_bloqueo TEXT NULL,
			UNIQUE KEY uq_correo (Correo), KEY ix_telefono (Telefono)",
		'cliente'             => "Id_clie BIGINT UNSIGNED NOT NULL PRIMARY KEY, Dire VARCHAR(200) NOT NULL, Foto_perfil VARCHAR(255) NOT NULL DEFAULT '',
			FOREIGN KEY (Id_clie) REFERENCES {usuario} (Id_usuario)",
		'vendedor'            => "Id_ven BIGINT UNSIGNED NOT NULL PRIMARY KEY, Nom_Nego VARCHAR(100) NOT NULL, Dire_Nego VARCHAR(200) NOT NULL,
			Foto_Perf VARCHAR(255) NOT NULL DEFAULT '', verificado TINYINT(1) NOT NULL DEFAULT 0, nit_rut VARCHAR(30) NOT NULL DEFAULT '',
			rut_foto_url VARCHAR(255) NOT NULL DEFAULT '', saldo DOUBLE NOT NULL DEFAULT 0, banco VARCHAR(60) NOT NULL DEFAULT '',
			cuenta_bancaria VARCHAR(30) NOT NULL DEFAULT '', FOREIGN KEY (Id_ven) REFERENCES {usuario} (Id_usuario)",
		'repartidor'          => "Id_repar BIGINT UNSIGNED NOT NULL PRIMARY KEY, Tipo_Vehi VARCHAR(50) NOT NULL, Num_Lice VARCHAR(50) NOT NULL,
			Foto_Docu VARCHAR(255) NOT NULL DEFAULT '', Foto_Vehi VARCHAR(255) NOT NULL DEFAULT '', Foto_Perfil VARCHAR(255) NOT NULL DEFAULT '',
			Foto_Licencia VARCHAR(255) NOT NULL DEFAULT '', Foto_Soat VARCHAR(255) NOT NULL DEFAULT '', Veri TINYINT(1) NOT NULL DEFAULT 0,
			Gana_Totales DOUBLE NOT NULL DEFAULT 0, disponible TINYINT(1) NOT NULL DEFAULT 1, FOREIGN KEY (Id_repar) REFERENCES {usuario} (Id_usuario)",
		'administrador'       => "Id_admin BIGINT UNSIGNED NOT NULL PRIMARY KEY, Nivel_Acceso VARCHAR(50) NOT NULL,
			FOREIGN KEY (Id_admin) REFERENCES {usuario} (Id_usuario)",
		'banner'              => 'Id_banner INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY, Texto VARCHAR(160) NOT NULL, Activo TINYINT(1) NOT NULL DEFAULT 1, Actualizado DATETIME NOT NULL',
		'producto'            => "Id_prod INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY, Nom VARCHAR(100) NOT NULL, Prec DOUBLE NOT NULL, Stock INT NOT NULL,
			Desc_text TEXT NOT NULL, Foto_url VARCHAR(255) NOT NULL DEFAULT '', Fec_regis DATE NOT NULL, Meto_pago_preferido VARCHAR(50) NOT NULL DEFAULT 'Efectivo',
			Id_ven BIGINT UNSIGNED NOT NULL, activo TINYINT(1) NOT NULL DEFAULT 1, categoria VARCHAR(30) NOT NULL DEFAULT 'Accesorios',
			mas_vendido TINYINT(1) NOT NULL DEFAULT 0, envio_gratis TINYINT(1) NOT NULL DEFAULT 0, moderado TINYINT(1) NOT NULL DEFAULT 0, motivo_moderacion TEXT NULL,
			KEY ix_categoria (categoria), FOREIGN KEY (Id_ven) REFERENCES {vendedor} (Id_ven)",
		'reporte_producto'    => "Id_reporte INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY, Id_prod INT UNSIGNED NOT NULL, Id_clie BIGINT UNSIGNED NOT NULL,
			Motivo VARCHAR(12) NOT NULL, Detalle TEXT NULL, Fecha DATETIME NOT NULL, Estado VARCHAR(12) NOT NULL DEFAULT 'Abierto',
			UNIQUE KEY uq_reporte_producto_cliente (Id_prod, Id_clie), FOREIGN KEY (Id_prod) REFERENCES {producto} (Id_prod) ON DELETE CASCADE,
			FOREIGN KEY (Id_clie) REFERENCES {cliente} (Id_clie) ON DELETE CASCADE",
		'pago'                => "Id_Pago INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY, Met VARCHAR(50) NOT NULL, Fec DATE NOT NULL, Val DOUBLE NOT NULL,
			Estado VARCHAR(12) NOT NULL DEFAULT 'Aprobado'",
		'pedido'              => "Id_pedido INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY, Fecha DATE NOT NULL, Total DOUBLE NOT NULL,
			Estado ENUM('Pendiente','Confirmado','Preparando','Listo','En_camino','Entregado','Cancelado') NOT NULL, Id_clie BIGINT UNSIGNED NOT NULL,
			Id_pago INT UNSIGNED NOT NULL, Codigo_entrega VARCHAR(6) NOT NULL DEFAULT '', Foto_entrega VARCHAR(255) NOT NULL DEFAULT '', Motivo_novedad TEXT NULL,
			Fecha_confirmacion_cliente DATETIME NULL, UNIQUE KEY uq_pago (Id_pago), FOREIGN KEY (Id_clie) REFERENCES {cliente} (Id_clie),
			FOREIGN KEY (Id_pago) REFERENCES {pago} (Id_Pago)",
		'reclamo'             => "Id_reclamo INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY, Id_pedido INT UNSIGNED NOT NULL, Motivo VARCHAR(14) NOT NULL,
			Descripcion TEXT NOT NULL, Fecha DATETIME NOT NULL, Estado VARCHAR(12) NOT NULL DEFAULT 'Abierto', Respuesta TEXT NULL,
			UNIQUE KEY uq_reclamo_pedido (Id_pedido), FOREIGN KEY (Id_pedido) REFERENCES {pedido} (Id_pedido)",
		'detalle_pedido'      => 'Id_detalle INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY, Id_pedido INT UNSIGNED NOT NULL, Id_producto INT UNSIGNED NOT NULL,
			Cantidad INT NOT NULL, Precio_unitario DOUBLE NOT NULL, Subtotal DOUBLE NOT NULL, FOREIGN KEY (Id_pedido) REFERENCES {pedido} (Id_pedido),
			FOREIGN KEY (Id_producto) REFERENCES {producto} (Id_prod)',
		'envio'               => "Id_Envio INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY, Distancia_km DOUBLE NOT NULL DEFAULT 0, Costo_Envio DOUBLE NOT NULL,
			Direccion_Entrega VARCHAR(200) NOT NULL, Id_Pedido INT UNSIGNED NOT NULL, Id_Repartidor BIGINT UNSIGNED NULL,
			Estado_envio VARCHAR(24) NOT NULL DEFAULT 'Sin_asignar', Codigo_paquete VARCHAR(8) NOT NULL DEFAULT '', Intentos SMALLINT UNSIGNED NOT NULL DEFAULT 0,
			Fecha_entrega DATETIME NULL, UNIQUE KEY uq_envio_pedido (Id_Pedido), FOREIGN KEY (Id_Pedido) REFERENCES {pedido} (Id_pedido),
			FOREIGN KEY (Id_Repartidor) REFERENCES {repartidor} (Id_repar)",
		'calificacion'        => 'Id_calificacion INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY, Puntuacion INT NOT NULL, Comentario TEXT NOT NULL, Fecha DATE NOT NULL,
			Id_pedido INT UNSIGNED NOT NULL, Id_cliente BIGINT UNSIGNED NOT NULL, Id_repartidor BIGINT UNSIGNED NOT NULL,
			FOREIGN KEY (Id_pedido) REFERENCES {pedido} (Id_pedido), FOREIGN KEY (Id_cliente) REFERENCES {cliente} (Id_clie),
			FOREIGN KEY (Id_repartidor) REFERENCES {repartidor} (Id_repar)',
		'opinion_producto'    => 'Id_opinion INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY, Comentario TEXT NOT NULL, Fecha DATE NOT NULL, Id_prod INT UNSIGNED NOT NULL,
			Id_clie BIGINT UNSIGNED NOT NULL, FOREIGN KEY (Id_prod) REFERENCES {producto} (Id_prod) ON DELETE CASCADE,
			FOREIGN KEY (Id_clie) REFERENCES {cliente} (Id_clie) ON DELETE CASCADE',
		'puntuacion_producto' => 'Id_puntuacion INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY, Puntuacion INT NOT NULL CHECK (Puntuacion BETWEEN 1 AND 5), Fecha DATE NOT NULL,
			Id_prod INT UNSIGNED NOT NULL, Id_clie BIGINT UNSIGNED NOT NULL, UNIQUE KEY uq_puntuacion_producto_cliente (Id_prod, Id_clie),
			FOREIGN KEY (Id_prod) REFERENCES {producto} (Id_prod) ON DELETE CASCADE, FOREIGN KEY (Id_clie) REFERENCES {cliente} (Id_clie) ON DELETE CASCADE',
		'notificacion'        => "Id_notificacion INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY, Id_usuario BIGINT UNSIGNED NOT NULL, Titulo VARCHAR(120) NOT NULL,
			Mensaje TEXT NOT NULL, Enlace VARCHAR(255) NOT NULL DEFAULT '', Fecha DATETIME NOT NULL, Leida TINYINT(1) NOT NULL DEFAULT 0,
			KEY ix_notificacion_usuario (Id_usuario, Leida), FOREIGN KEY (Id_usuario) REFERENCES {usuario} (Id_usuario) ON DELETE CASCADE",
		'retiro_dinero'       => "id INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY, vendedor BIGINT UNSIGNED NOT NULL, monto DOUBLE NOT NULL, fecha DATE NOT NULL,
			estado VARCHAR(10) NOT NULL DEFAULT 'Pendiente', FOREIGN KEY (vendedor) REFERENCES {vendedor} (Id_ven)",
	);
	foreach ( $tablas as $nombre => $columnas ) {
		$sql = mx_sql( 'CREATE TABLE IF NOT EXISTS {' . $nombre . "} ($columnas" ) . $fin;
		if ( false === $wpdb->query( $sql ) ) { // phpcs:ignore
			throw new RuntimeException( "No se pudo crear la tabla $nombre: " . $wpdb->last_error );
		}
	}
	return array_keys( $tablas );
}
