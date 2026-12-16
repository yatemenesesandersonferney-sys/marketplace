<?php
/**
 * Formularios con las mismas validaciones y mensajes del proyecto original.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

class MX_Error_Formulario extends Exception {}

/** Un campo del formulario, listo para dibujarse en las plantillas. */
class MX_Campo implements IteratorAggregate {
	public $name;
	public $html_name;
	public $label;
	public $help_text;
	public $errors = array();
	public $value;
	public $opciones;
	public $id_for_label;
	public $field;

	public function __construct( $nombre, $def, $valor ) {
		$this->name         = $nombre;
		$this->html_name    = $nombre;
		$this->id_for_label = 'id_' . $nombre;
		$this->label        = isset( $def['label'] ) ? $def['label'] : $nombre;
		$this->help_text    = isset( $def['ayuda'] ) ? $def['ayuda'] : '';
		$this->opciones     = $def;
		$this->value        = $valor;
		$tipo               = $def['tipo'];
		$this->field        = array(
			'required' => ! empty( $def['requerido'] ),
			'widget'   => array( 'input_type' => 'textarea' === $tipo ? null : $tipo ),
		);
	}

	public function __get( $clave ) {
		return null;
	}

	/** Opciones de un grupo de botones de radio. */
	public function getIterator(): Iterator {
		$lista = array();
		foreach ( isset( $this->opciones['opciones'] ) ? $this->opciones['opciones'] : array() as $valor => $texto ) {
			$lista[] = array(
				'choice_label' => $texto,
				'id_for_label' => $this->id_for_label . '_' . count( $lista ),
				'data'         => array(
					'name'     => $this->name,
					'value'    => $valor,
					'selected' => (string) $valor === (string) $this->value,
				),
			);
		}
		return new ArrayIterator( $lista );
	}

	public function html() {
		$d     = $this->opciones;
		$attrs = array( 'name' => $this->name );
		foreach ( array( 'maxlength', 'minlength', 'min', 'step', 'placeholder', 'accept', 'capture', 'rows' ) as $a ) {
			if ( isset( $d[ $a ] ) ) {
				$attrs[ $a ] = $d[ $a ];
			}
		}
		$attrs['id'] = $this->id_for_label;
		if ( $this->field['required'] && 'hidden' !== $d['tipo'] ) {
			$attrs['required'] = '';
		}
		$valor = is_scalar( $this->value ) ? (string) $this->value : '';
		switch ( $d['tipo'] ) {
			case 'textarea':
				return '<textarea cols="40"' . $this->atributos( $attrs ) . ">\n" . esc_textarea( $valor ) . '</textarea>';
			case 'select':
				$html = '<select' . $this->atributos( $attrs ) . '>';
				foreach ( $d['opciones'] as $v => $texto ) {
					$html .= '<option value="' . esc_attr( $v ) . '"' . ( (string) $v === $valor ? ' selected' : '' ) . '>' . esc_html( $texto ) . '</option>';
				}
				return $html . '</select>';
			case 'checkbox':
				return '<input type="checkbox"' . $this->atributos( $attrs ) . ( $this->value ? ' checked' : '' ) . '>';
			case 'password':
			case 'file':
				return '<input type="' . $d['tipo'] . '"' . $this->atributos( $attrs ) . '>';
		}
		$attrs['value'] = $valor;
		return '<input type="' . esc_attr( $d['tipo'] ) . '"' . $this->atributos( $attrs ) . '>';
	}

	private function atributos( $attrs ) {
		$html = '';
		foreach ( $attrs as $k => $v ) {
			$html .= '' === $v && 'value' !== $k ? " $k" : " $k=\"" . esc_attr( $v ) . '"';
		}
		return $html;
	}
}

class MX_Formulario implements IteratorAggregate {
	public $limpio  = array();
	public $errores = array();
	private $defs;
	private $inicial;
	private $enviado;
	private $revision;

	/**
	 * @param array         $defs     Campos del formulario.
	 * @param array         $inicial  Valores iniciales.
	 * @param callable|null $revision Revisión final: recibe el formulario.
	 */
	public function __construct( $defs, $inicial = array(), $revision = null ) {
		$this->defs     = $defs;
		$this->inicial  = $inicial;
		$this->revision = $revision;
		$this->enviado  = mx_es_post();
	}

	public function error( $campo, $texto ) {
		$this->errores[ null === $campo ? '__all__' : $campo ][] = $texto;
		if ( null !== $campo ) {
			unset( $this->limpio[ $campo ] );
		}
	}

	public function tiene( $campo ) {
		return isset( $this->defs[ $campo ] );
	}

	/** Valida los datos enviados. */
	public function valido() {
		if ( ! $this->enviado ) {
			return false;
		}
		foreach ( $this->defs as $nombre => $def ) {
			try {
				$this->limpio[ $nombre ] = $this->limpiar( $nombre, $def );
			} catch ( MX_Error_Formulario $e ) {
				$this->error( $nombre, $e->getMessage() );
			}
		}
		if ( $this->revision ) {
			call_user_func( $this->revision, $this );
		}
		return ! $this->errores;
	}

	private function limpiar( $nombre, $def ) {
		$requerido = ! empty( $def['requerido'] );
		if ( 'checkbox' === $def['tipo'] ) {
			return isset( $_POST[ $nombre ] ) ? 1 : 0; // phpcs:ignore
		}
		if ( 'file' === $def['tipo'] ) {
			$archivo = isset( $_FILES[ $nombre ] ) && is_string( $_FILES[ $nombre ]['name'] ) ? $_FILES[ $nombre ] : null; // phpcs:ignore
			if ( ! $archivo || UPLOAD_ERR_NO_FILE === $archivo['error'] ) {
				if ( $requerido ) {
					throw new MX_Error_Formulario( 'Este campo es obligatorio.' );
				}
				return null;
			}
			$error = mx_error_imagen( $archivo );
			if ( $error ) {
				throw new MX_Error_Formulario( $error );
			}
			return $archivo;
		}
		// La contraseña se toma tal cual; los demás textos, sin espacios a los lados.
		$valor = 'password' === $def['tipo']
			? ( isset( $_POST[ $nombre ] ) && is_string( $_POST[ $nombre ] ) ? wp_unslash( $_POST[ $nombre ] ) : '' ) // phpcs:ignore
			: mx_post( $nombre );
		if ( '' === $valor ) {
			if ( $requerido ) {
				throw new MX_Error_Formulario( 'Este campo es obligatorio.' );
			}
			return 'number' === $def['tipo'] ? null : '';
		}
		$largo = mb_strlen( $valor );
		if ( isset( $def['maxlength'] ) && $largo > $def['maxlength'] ) {
			throw new MX_Error_Formulario( sprintf( 'Asegúrese de que este valor tenga como máximo %d caracteres (tiene %d).', $def['maxlength'], $largo ) );
		}
		if ( isset( $def['minlength'] ) && $largo < $def['minlength'] ) {
			throw new MX_Error_Formulario( sprintf( 'Asegúrese de que este valor tenga como mínimo %d caracteres (tiene %d).', $def['minlength'], $largo ) );
		}
		if ( isset( $def['opciones'] ) && ! array_key_exists( $valor, $def['opciones'] ) ) {
			throw new MX_Error_Formulario( 'Seleccione una opción válida.' );
		}
		if ( 'email' === $def['tipo'] && ! is_email( $valor ) ) {
			throw new MX_Error_Formulario( 'Introduzca una dirección de correo electrónico válida.' );
		}
		if ( 'number' === $def['tipo'] ) {
			$valor = str_replace( ',', '.', $valor );
			if ( ! is_numeric( $valor ) || ! is_finite( (float) $valor ) ) {
				throw new MX_Error_Formulario( 'Introduzca un número.' );
			}
			if ( ! empty( $def['entero'] ) ) {
				if ( (float) $valor != (int) $valor ) { // phpcs:ignore
					throw new MX_Error_Formulario( 'Introduzca un número entero.' );
				}
				$valor = (int) $valor;
			} else {
				$valor = (float) $valor;
			}
		}
		return isset( $def['limpiar'] ) ? call_user_func( $def['limpiar'], $valor ) : $valor;
	}

	public function campo( $nombre ) {
		if ( ! isset( $this->defs[ $nombre ] ) ) {
			return null;
		}
		$def   = $this->defs[ $nombre ];
		$valor = isset( $this->inicial[ $nombre ] ) ? $this->inicial[ $nombre ] : null;
		if ( $this->enviado && 'file' !== $def['tipo'] ) {
			$valor = 'checkbox' === $def['tipo'] ? isset( $_POST[ $nombre ] ) : mx_post( $nombre ); // phpcs:ignore
		}
		$campo         = new MX_Campo( $nombre, $def, $valor );
		$campo->errors = isset( $this->errores[ $nombre ] ) ? $this->errores[ $nombre ] : array();
		return $campo;
	}

	public function __get( $clave ) {
		if ( 'non_field_errors' === $clave ) {
			return isset( $this->errores['__all__'] ) ? $this->errores['__all__'] : array();
		}
		return $this->campo( $clave );
	}

	public function getIterator(): Iterator {
		return new ArrayIterator( array_map( array( $this, 'campo' ), array_keys( $this->defs ) ) );
	}
}

/* ---------------------------------------------------------------------
 * Reglas compartidas
 * ------------------------------------------------------------------ */

/** Deja el celular colombiano en diez dígitos. */
function mx_limpiar_celular( $valor ) {
	$digitos = preg_replace( '/\D/', '', $valor );
	if ( 12 === strlen( $digitos ) && 0 === strpos( $digitos, '57' ) ) {
		$digitos = substr( $digitos, 2 );
	}
	if ( 10 !== strlen( $digitos ) || '3' !== $digitos[0] ) {
		throw new MX_Error_Formulario( 'Ingresa un celular colombiano válido, por ejemplo 300 000 0000.' );
	}
	return $digitos;
}

/** Las mismas cuatro reglas de contraseña del proyecto original. Devuelve los errores. */
function mx_errores_contrasena( $clave, $correo = '', $nombre = '' ) {
	$errores = array();
	$baja    = mb_strtolower( $clave );
	foreach ( array( 'correo' => $correo, 'nombre' => $nombre ) as $etiqueta => $dato ) {
		$dato = mb_strtolower( $dato );
		foreach ( array_merge( preg_split( '/\W+/u', $dato, -1, PREG_SPLIT_NO_EMPTY ), array( $dato ) ) as $parte ) {
			similar_text( $baja, $parte, $porcentaje );
			if ( mb_strlen( $parte ) > 2 && $porcentaje >= 70 ) {
				$errores[] = "La contraseña es demasiado similar a tu $etiqueta.";
				break;
			}
		}
	}
	if ( mb_strlen( $clave ) < 8 ) {
		$errores[] = 'Esta contraseña es demasiado corta. Debe contener al menos 8 caracteres.';
	}
	$comunes = function_exists( 'gzfile' ) ? gzfile( MX_DIR . 'datos/claves-comunes.txt.gz', 0 ) : array();
	if ( in_array( $baja, array_map( 'trim', (array) $comunes ), true ) ) {
		$errores[] = 'Esta contraseña es demasiado común.';
	}
	if ( ctype_digit( $clave ) ) {
		$errores[] = 'Esta contraseña es completamente numérica.';
	}
	return $errores;
}

function mx_campo_imagen( $etiqueta, $requerido = false ) {
	return array( 'tipo' => 'file', 'label' => $etiqueta, 'requerido' => $requerido, 'accept' => '.jpg,.jpeg,.png,.webp' );
}
function mx_campo_celular() {
	return array( 'tipo' => 'text', 'label' => 'Teléfono', 'requerido' => true, 'maxlength' => 20, 'placeholder' => '300 000 0000', 'limpiar' => 'mx_limpiar_celular' );
}

/* ---------------------------------------------------------------------
 * Formularios del sistema
 * ------------------------------------------------------------------ */

function mx_form_registro( $rol ) {
	$texto  = function ( $etiqueta, $max, $ejemplo ) {
		return array( 'tipo' => 'text', 'label' => $etiqueta, 'requerido' => true, 'maxlength' => $max, 'placeholder' => $ejemplo );
	};
	$todos  = array(
		'role'             => array( 'tipo' => 'hidden', 'label' => 'Tipo de cuenta', 'requerido' => true, 'opciones' => array( 'cliente' => 'Cliente', 'vendedor' => 'Vendedor', 'repartidor' => 'Repartidor' ) ),
		'nombre'           => $texto( 'Nombre completo', 100, 'Nombre y apellido' ),
		'nombre_negocio'   => $texto( 'Nombre del negocio', 100, 'Nombre de tu tienda' ),
		'nit_rut'          => $texto( 'NIT o RUT', 30, '900123456-7' ) + array(
			'ayuda'   => 'Número que aparece en el documento que vas a adjuntar.',
			'limpiar' => function ( $valor ) {
				$valor = preg_replace( '/[^0-9-]/', '', $valor );
				if ( strlen( preg_replace( '/\D/', '', $valor ) ) < 6 ) {
					throw new MX_Error_Formulario( 'Ingresa un NIT o RUT válido.' );
				}
				return $valor;
			},
		),
		'calle'            => $texto( 'Calle', 150, 'Calle 10' ),
		'numero'           => $texto( 'Número', 20, '12-34' ),
		'ciudad'           => $texto( 'Ciudad', 80, 'Popayán' ),
		'telefono'         => mx_campo_celular(),
		'correo'           => array(
			'tipo'        => 'email',
			'label'       => 'Correo electrónico',
			'requerido'   => true,
			'maxlength'   => 100,
			'placeholder' => 'tu@correo.com',
			'limpiar'     => function ( $valor ) {
				$valor = strtolower( $valor );
				if ( MX_Usuario::contar( 'WHERE t.Correo = %s', $valor ) || email_exists( $valor ) || username_exists( $valor ) ) {
					throw new MX_Error_Formulario( 'Ya existe una cuenta con este correo.' );
				}
				return $valor;
			},
		),
		'contrasena'       => array( 'tipo' => 'password', 'label' => 'Contraseña', 'requerido' => true, 'minlength' => 8, 'placeholder' => 'Mínimo 8 caracteres' ),
		'direccion'        => $texto( 'Dirección de entrega', 200, 'Calle 5 # 10-20, barrio' ),
		'foto_perfil'      => mx_campo_imagen( 'Foto de perfil' ),
		'rut_imagen'       => mx_campo_imagen( 'Foto del RUT/NIT', true ),
		'documento_imagen' => mx_campo_imagen( 'Foto de documento de identidad', true ),
		'tipo_vehiculo'    => array( 'tipo' => 'select', 'label' => 'Tipo de vehículo', 'requerido' => true, 'opciones' => array( '' => 'Selecciona un vehículo', 'moto' => 'Moto', 'bicicleta' => 'Bicicleta', 'carro' => 'Carro' ) ),
		'placa'            => array( 'tipo' => 'text', 'label' => 'Placa', 'maxlength' => 20, 'placeholder' => 'ABC12D' ),
		'licencia_imagen'  => mx_campo_imagen( 'Foto de la licencia de conducción' ),
		'soat_imagen'      => mx_campo_imagen( 'Foto del SOAT' ),
	);
	$por_rol = array(
		'cliente'    => array( 'role', 'nombre', 'telefono', 'correo', 'contrasena', 'direccion' ),
		'vendedor'   => array( 'role', 'nombre_negocio', 'nit_rut', 'calle', 'numero', 'ciudad', 'telefono', 'correo', 'contrasena', 'foto_perfil', 'rut_imagen' ),
		'repartidor' => array( 'role', 'nombre', 'telefono', 'correo', 'contrasena', 'foto_perfil', 'documento_imagen', 'tipo_vehiculo', 'placa', 'licencia_imagen', 'soat_imagen' ),
	);
	$campos = array_intersect_key( $todos, array_flip( $por_rol[ $rol ] ) );
	return new MX_Formulario( $campos, array( 'role' => $rol ), 'mx_revisar_registro' );
}

function mx_revisar_registro( $form ) {
	$d = $form->limpio;
	if ( isset( $d['contrasena'] ) ) {
		foreach ( mx_errores_contrasena( $d['contrasena'], mx_post( 'correo' ), mx_post( 'nombre', mx_post( 'nombre_negocio' ) ) ) as $error ) {
			$form->error( 'contrasena', $error );
		}
	}
	if ( isset( $d['tipo_vehiculo'] ) && in_array( $d['tipo_vehiculo'], array( 'moto', 'carro' ), true ) ) {
		if ( empty( $d['placa'] ) && empty( $form->errores['placa'] ) ) {
			$form->error( 'placa', 'La placa es obligatoria para este vehículo.' );
		}
		foreach ( array( 'licencia_imagen', 'soat_imagen' ) as $campo ) {
			if ( empty( $d[ $campo ] ) && empty( $form->errores[ $campo ] ) ) {
				$form->error( $campo, 'Este documento es obligatorio para motos y carros.' );
			}
		}
	}
}

function mx_form_login() {
	return new MX_Formulario(
		array(
			'correo'     => array( 'tipo' => 'text', 'label' => 'Correo o celular', 'requerido' => true, 'maxlength' => 100 ),
			'contrasena' => array( 'tipo' => 'password', 'label' => 'Contraseña', 'requerido' => true ),
		)
	);
}

function mx_form_recuperar() {
	return new MX_Formulario( array( 'correo' => array( 'tipo' => 'email', 'label' => 'Correo electrónico', 'requerido' => true, 'maxlength' => 100 ) ) );
}

function mx_form_restablecer() {
	return new MX_Formulario(
		array(
			'contrasena' => array( 'tipo' => 'password', 'label' => 'Nueva contraseña', 'requerido' => true, 'minlength' => 8 ),
			'confirmar'  => array( 'tipo' => 'password', 'label' => 'Confirmar contraseña', 'requerido' => true, 'minlength' => 8 ),
		),
		array(),
		function ( $form ) {
			$d = $form->limpio;
			if ( ( isset( $d['contrasena'] ) ? $d['contrasena'] : null ) !== ( isset( $d['confirmar'] ) ? $d['confirmar'] : null ) ) {
				$form->error( 'confirmar', 'Las contraseñas no coinciden.' );
			}
		}
	);
}

function mx_form_perfil_cliente( $cliente, $usuario ) {
	return new MX_Formulario(
		array(
			'telefono'    => mx_campo_celular(),
			'Dire'        => array( 'tipo' => 'text', 'label' => 'Dirección de entrega', 'requerido' => true, 'maxlength' => 200 ),
			'Foto_perfil' => mx_campo_imagen( 'Foto de perfil' ),
		),
		array( 'telefono' => $usuario->Telefono, 'Dire' => $cliente->Dire )
	);
}

function mx_form_opinion( $ya_puntuo ) {
	$campos = array(
		'Puntuacion' => array( 'tipo' => 'radio', 'label' => 'Calificación', 'opciones' => array( 1 => '1', 2 => '2', 3 => '3', 4 => '4', 5 => '5' ) ),
		'Comentario' => array( 'tipo' => 'textarea', 'label' => 'Tu comentario', 'rows' => 4 ),
	);
	if ( $ya_puntuo ) {
		unset( $campos['Puntuacion'] ); // Las estrellas se dan una sola vez.
	}
	return new MX_Formulario(
		$campos,
		array(),
		function ( $form ) {
			if ( empty( $form->limpio['Puntuacion'] ) && empty( $form->limpio['Comentario'] ) ) {
				$form->error( null, $form->tiene( 'Puntuacion' ) ? 'Elige tus estrellas o escribe un comentario.' : 'Escribe un comentario.' );
			}
		}
	);
}

function mx_form_reporte() {
	return new MX_Formulario(
		array(
			'Motivo'  => array( 'tipo' => 'select', 'label' => 'Motivo', 'requerido' => true, 'opciones' => array( '' => '---------' ) + MX_ReporteProducto::MOTIVOS ),
			'Detalle' => array( 'tipo' => 'textarea', 'label' => 'Detalle (opcional)', 'rows' => 3 ),
		)
	);
}

function mx_form_reclamo( $motivo = null ) {
	return new MX_Formulario(
		array(
			'Motivo'      => array( 'tipo' => 'select', 'label' => '¿Qué pasó?', 'requerido' => true, 'opciones' => array( '' => '---------' ) + MX_Reclamo::MOTIVOS ),
			'Descripcion' => array( 'tipo' => 'textarea', 'label' => 'Cuéntanos los detalles', 'requerido' => true, 'rows' => 4 ),
		),
		array( 'Motivo' => $motivo )
	);
}

function mx_form_calificacion() {
	return new MX_Formulario(
		array(
			'Puntuacion' => array( 'tipo' => 'radio', 'label' => 'Puntuación (1 a 5)', 'requerido' => true, 'opciones' => array( 1 => '1', 2 => '2', 3 => '3', 4 => '4', 5 => '5' ) ),
			'Comentario' => array( 'tipo' => 'textarea', 'label' => 'Comentario', 'requerido' => true, 'rows' => 4 ),
		)
	);
}

function mx_form_negocio( $inicial ) {
	$bancos = array( '' => 'Selecciona tu banco' );
	foreach ( array( 'Bancolombia', 'Banco de Bogotá', 'Davivienda', 'BBVA', 'Banco Agrario', 'Nequi', 'Daviplata' ) as $banco ) {
		$bancos[ $banco ] = $banco;
	}
	return new MX_Formulario(
		array(
			'nombre_negocio'  => array( 'tipo' => 'text', 'label' => 'Nombre del negocio', 'requerido' => true, 'maxlength' => 100 ),
			'direccion'       => array( 'tipo' => 'text', 'label' => 'Dirección', 'requerido' => true, 'maxlength' => 200 ),
			'telefono'        => mx_campo_celular(),
			'foto_perfil'     => mx_campo_imagen( 'Foto del negocio' ),
			'banco'           => array( 'tipo' => 'select', 'label' => 'Banco', 'opciones' => $bancos ),
			'cuenta_bancaria' => array(
				'tipo'      => 'text',
				'label'     => 'Número de cuenta',
				'maxlength' => 30,
				'ayuda'     => 'Aquí recibirás el dinero de tus retiros.',
				'limpiar'   => function ( $valor ) {
					$cuenta = preg_replace( '/\D/', '', $valor );
					if ( '' !== $cuenta && ( strlen( $cuenta ) < 6 || strlen( $cuenta ) > 20 ) ) {
						throw new MX_Error_Formulario( 'El número de cuenta debe tener entre 6 y 20 dígitos.' );
					}
					return $cuenta;
				},
			),
		),
		$inicial,
		function ( $form ) {
			if ( ! empty( $form->limpio['cuenta_bancaria'] ) && empty( $form->limpio['banco'] ) ) {
				$form->error( 'banco', 'Selecciona el banco de la cuenta.' );
			}
		}
	);
}

function mx_form_retiro() {
	return new MX_Formulario(
		array(
			'monto' => array(
				'tipo'      => 'number',
				'label'     => 'Monto a retirar',
				'requerido' => true,
				'min'       => 1,
				'step'      => '0.01',
				'limpiar'   => function ( $valor ) {
					if ( $valor < 1 ) {
						throw new MX_Error_Formulario( 'Asegúrese de que este valor es mayor o igual a 1.' );
					}
					return round( $valor, 2 );
				},
			),
		)
	);
}

function mx_form_producto( $inicial = array() ) {
	return new MX_Formulario(
		array(
			'Nom'          => array( 'tipo' => 'text', 'label' => 'Nombre', 'requerido' => true, 'maxlength' => 100, 'limpiar' => function ( $v ) {
				return preg_replace( '/\s+/u', ' ', $v );
			} ),
			'Prec'         => array( 'tipo' => 'number', 'label' => 'Precio', 'requerido' => true, 'min' => 100, 'step' => 100, 'ayuda' => 'Precio en pesos colombianos, sin IVA.', 'limpiar' => function ( $v ) {
				if ( $v < 100 ) {
					throw new MX_Error_Formulario( 'El precio mínimo es $100.' );
				}
				return $v;
			} ),
			'Stock'        => array( 'tipo' => 'number', 'label' => 'Existencias', 'requerido' => true, 'entero' => true, 'min' => 0, 'limpiar' => function ( $v ) {
				if ( $v < 0 ) {
					throw new MX_Error_Formulario( 'Las existencias no pueden ser negativas.' );
				}
				return $v;
			} ),
			'Desc_text'    => array( 'tipo' => 'textarea', 'label' => 'Descripción', 'requerido' => true, 'rows' => 5 ),
			'Foto_url'     => array( 'tipo' => 'file', 'label' => 'Foto del producto', 'accept' => 'image/*', 'capture' => 'environment', 'ayuda' => 'JPG, PNG o WEBP de hasta 5 MB.' ),
			'categoria'    => array( 'tipo' => 'select', 'label' => 'Categoría', 'requerido' => true, 'opciones' => MX_Producto::CATEGORIAS ),
			'mas_vendido'  => array( 'tipo' => 'checkbox', 'label' => 'Más vendido' ),
			'envio_gratis' => array( 'tipo' => 'checkbox', 'label' => 'Envío gratis' ),
		),
		$inicial + array( 'categoria' => 'Accesorios' )
	);
}

function mx_form_perfil_repartidor( $inicial ) {
	return new MX_Formulario(
		array(
			'nombre'        => array( 'tipo' => 'text', 'label' => 'Nombre completo', 'requerido' => true, 'maxlength' => 100 ),
			'telefono'      => mx_campo_celular(),
			'tipo_vehiculo' => array( 'tipo' => 'select', 'label' => 'Tipo de vehículo', 'requerido' => true, 'opciones' => array( 'Moto' => 'Moto', 'Bicicleta' => 'Bicicleta', 'Carro' => 'Carro' ) ),
			'placa'         => array( 'tipo' => 'text', 'label' => 'Placa', 'maxlength' => 50 ),
			'foto_perfil'   => mx_campo_imagen( 'Foto de perfil' ),
		),
		$inicial,
		function ( $form ) {
			$d = $form->limpio;
			if ( isset( $d['tipo_vehiculo'] ) && in_array( $d['tipo_vehiculo'], array( 'Moto', 'Carro' ), true ) && empty( $d['placa'] ) ) {
				$form->error( 'placa', 'La placa es obligatoria para este vehículo.' );
			}
		}
	);
}
