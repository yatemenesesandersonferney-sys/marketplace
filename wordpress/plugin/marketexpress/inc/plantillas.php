<?php
/**
 * Motor de plantillas: muestra en WordPress las mismas plantillas .html del proyecto
 * MarketExpress original (herencia, bloques, condiciones, ciclos y filtros).
 * Todo lo que se imprime con {{ }} se escapa automáticamente.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/** Texto HTML ya seguro: no se vuelve a escapar. */
class MX_Seguro {
	private $html;
	public function __construct( $html ) {
		$this->html = (string) $html;
	}
	public function __toString() {
		return $this->html;
	}
}

/** Lee un atributo de un arreglo, modelo u objeto (como el punto en las plantillas). */
function mx_attr( $objeto, $clave ) {
	if ( null === $objeto ) {
		return null;
	}
	if ( is_array( $objeto ) ) {
		if ( array_key_exists( $clave, $objeto ) ) {
			return $objeto[ $clave ];
		}
		return 'all' === $clave ? $objeto : null; // pedido.detalles.all
	}
	if ( is_object( $objeto ) ) {
		if ( method_exists( $objeto, '__get' ) ) {
			return $objeto->$clave;
		}
		if ( isset( $objeto->$clave ) ) {
			return $objeto->$clave;
		}
		if ( method_exists( $objeto, $clave ) ) {
			return $objeto->$clave();
		}
	}
	return null;
}

function mx_verdadero( $valor ) {
	if ( is_array( $valor ) ) {
		return count( $valor ) > 0;
	}
	if ( $valor instanceof Countable ) {
		return count( $valor ) > 0;
	}
	if ( is_string( $valor ) ) {
		return '' !== $valor;
	}
	if ( $valor instanceof MX_Seguro ) {
		return '' !== (string) $valor;
	}
	return (bool) $valor;
}

function mx_texto( $valor ) {
	if ( null === $valor || false === $valor && ! is_bool( $valor ) ) {
		return '';
	}
	if ( is_bool( $valor ) ) {
		return $valor ? 'True' : 'False';
	}
	if ( is_float( $valor ) ) {
		return str_replace( '.', ',', (string) $valor );
	}
	if ( is_array( $valor ) ) {
		return '';
	}
	return (string) $valor;
}

function mx_escapar( $valor ) {
	if ( $valor instanceof MX_Seguro ) {
		return (string) $valor;
	}
	if ( is_object( $valor ) && $valor instanceof MX_Campo ) {
		return $valor->html();
	}
	return htmlspecialchars( mx_texto( $valor ), ENT_QUOTES, 'UTF-8' );
}

class MX_Plantilla {
	private static $cache = array();
	private $bloques      = array();

	/** Dibuja una plantilla con su contexto. */
	public static function dibujar( $nombre, $contexto ) {
		$motor = new self();
		return $motor->render_archivo( $nombre, $contexto );
	}

	private static function nodos( $nombre ) {
		if ( ! isset( self::$cache[ $nombre ] ) ) {
			// Solo nombres de plantillas propias: sin rutas hacia afuera.
			if ( ! preg_match( '#^[a-z0-9_]+(/[a-z0-9_]+)*\.html$#i', $nombre ) ) {
				throw new RuntimeException( 'Plantilla no válida.' );
			}
			$ruta = MX_DIR . 'plantillas/' . $nombre;
			if ( ! is_file( $ruta ) ) {
				throw new RuntimeException( "No existe la plantilla $nombre" );
			}
			$partes = preg_split( '/(\{%.*?%\}|\{\{.*?\}\}|\{#.*?#\})/s', file_get_contents( $ruta ), -1, PREG_SPLIT_DELIM_CAPTURE );
			$pos    = 0;
			self::$cache[ $nombre ] = self::analizar( $partes, $pos, array() );
		}
		return self::$cache[ $nombre ];
	}

	/** Convierte los trozos de texto en un árbol de nodos. */
	private static function analizar( $partes, &$pos, $hasta ) {
		$nodos = array();
		$total = count( $partes );
		while ( $pos < $total ) {
			$parte = $partes[ $pos++ ];
			if ( '' === $parte || 0 === strpos( $parte, '{#' ) ) {
				continue;
			}
			if ( 0 === strpos( $parte, '{{' ) ) {
				$nodos[] = array( 'var', trim( substr( $parte, 2, -2 ) ) );
				continue;
			}
			if ( 0 !== strpos( $parte, '{%' ) ) {
				$nodos[] = array( 'texto', $parte );
				continue;
			}
			$contenido = trim( substr( $parte, 2, -2 ) );
			$args      = self::separar( $contenido );
			$etiqueta  = array_shift( $args );
			if ( in_array( $etiqueta, $hasta, true ) ) {
				$pos--;
				return $nodos;
			}
			switch ( $etiqueta ) {
				case 'load':
					break;
				case 'if':
					$ramas = array();
					$cond  = $args;
					while ( true ) {
						$cuerpo  = self::analizar( $partes, $pos, array( 'elif', 'else', 'endif' ) );
						$ramas[] = array( $cond, $cuerpo );
						$cierre  = self::separar( trim( substr( $partes[ $pos++ ], 2, -2 ) ) );
						$tipo    = array_shift( $cierre );
						if ( 'elif' === $tipo ) {
							$cond = $cierre;
						} elseif ( 'else' === $tipo ) {
							$cond = null;
						} else {
							break;
						}
					}
					$nodos[] = array( 'if', $ramas );
					break;
				case 'for':
					$al_reves = 'reversed' === end( $args );
					if ( $al_reves ) {
						array_pop( $args );
					}
					$en      = array_search( 'in', $args, true );
					$vars    = array_map( 'trim', explode( ',', implode( '', array_slice( $args, 0, $en ) ) ) );
					$fuente  = $args[ $en + 1 ];
					$cuerpo  = self::analizar( $partes, $pos, array( 'empty', 'endfor' ) );
					$vacio   = array();
					$cierre  = trim( substr( $partes[ $pos++ ], 2, -2 ) );
					if ( 'empty' === $cierre ) {
						$vacio = self::analizar( $partes, $pos, array( 'endfor' ) );
						$pos++;
					}
					$nodos[] = array( 'for', $vars, $fuente, $al_reves, $cuerpo, $vacio );
					break;
				case 'with':
					$asignaciones = array();
					foreach ( $args as $arg ) {
						list( $k, $v )      = explode( '=', $arg, 2 );
						$asignaciones[ $k ] = $v;
					}
					$cuerpo = self::analizar( $partes, $pos, array( 'endwith' ) );
					$pos++;
					$nodos[] = array( 'with', $asignaciones, $cuerpo );
					break;
				case 'block':
					$cuerpo = self::analizar( $partes, $pos, array( 'endblock' ) );
					$pos++;
					$nodos[] = array( 'block', $args[0], $cuerpo );
					break;
				default:
					$nodos[] = array( 'etiqueta', $etiqueta, $args );
			}
		}
		return $nodos;
	}

	/** Separa por espacios respetando las comillas. */
	private static function separar( $texto ) {
		preg_match_all( '/(?:[^\s"\']|"[^"]*"|\'[^\']*\')+/', $texto, $m );
		return $m[0];
	}

	private function reunir_bloques( $nodos ) {
		foreach ( $nodos as $nodo ) {
			if ( 'block' === $nodo[0] ) {
				if ( ! isset( $this->bloques[ $nodo[1] ] ) ) {
					$this->bloques[ $nodo[1] ] = $nodo[2];
				}
				$this->reunir_bloques( $nodo[2] );
			} elseif ( 'with' === $nodo[0] ) {
				$this->reunir_bloques( $nodo[2] );
			} elseif ( 'if' === $nodo[0] ) {
				foreach ( $nodo[1] as $rama ) {
					$this->reunir_bloques( $rama[1] );
				}
			}
		}
	}

	private function render_archivo( $nombre, $ctx ) {
		while ( true ) {
			$nodos = self::nodos( $nombre );
			$this->reunir_bloques( $nodos );
			$padre = null;
			foreach ( $nodos as $nodo ) {
				if ( 'etiqueta' === $nodo[0] && 'extends' === $nodo[1] ) {
					$padre = self::expresion( $nodo[2][0], $ctx );
					break;
				}
			}
			if ( null === $padre ) {
				return $this->render( $nodos, $ctx );
			}
			$nombre = (string) $padre;
		}
	}

	private function render( $nodos, $ctx ) {
		$salida = '';
		foreach ( $nodos as $nodo ) {
			switch ( $nodo[0] ) {
				case 'texto':
					$salida .= $nodo[1];
					break;
				case 'var':
					$salida .= mx_escapar( self::expresion( $nodo[1], $ctx ) );
					break;
				case 'if':
					foreach ( $nodo[1] as $rama ) {
						if ( null === $rama[0] || self::condicion( $rama[0], $ctx ) ) {
							$salida .= $this->render( $rama[1], $ctx );
							break;
						}
					}
					break;
				case 'for':
					$salida .= $this->render_for( $nodo, $ctx );
					break;
				case 'with':
					$nuevo = $ctx;
					foreach ( $nodo[1] as $k => $v ) {
						$nuevo[ $k ] = self::expresion( $v, $ctx );
					}
					$salida .= $this->render( $nodo[2], $nuevo );
					break;
				case 'block':
					$salida .= $this->render( isset( $this->bloques[ $nodo[1] ] ) ? $this->bloques[ $nodo[1] ] : $nodo[2], $ctx );
					break;
				case 'etiqueta':
					$salida .= $this->render_etiqueta( $nodo[1], $nodo[2], $ctx );
					break;
			}
		}
		return $salida;
	}

	private function render_for( $nodo, $ctx ) {
		list( , $vars, $fuente, $al_reves, $cuerpo, $vacio ) = $nodo;
		$lista = self::expresion( $fuente, $ctx );
		if ( is_string( $lista ) ) {
			$lista = '' === $lista ? array() : mb_str_split( $lista );
		} elseif ( $lista instanceof Traversable ) {
			$lista = iterator_to_array( $lista, false );
		}
		if ( ! is_array( $lista ) || ! $lista ) {
			return $this->render( $vacio, $ctx );
		}
		$lista = array_values( $lista );
		if ( $al_reves ) {
			$lista = array_reverse( $lista );
		}
		$salida = '';
		$total  = count( $lista );
		foreach ( $lista as $i => $item ) {
			$local = $ctx;
			if ( 1 === count( $vars ) ) {
				$local[ $vars[0] ] = $item;
			} else {
				foreach ( $vars as $n => $var ) {
					$local[ $var ] = isset( $item[ $n ] ) ? $item[ $n ] : null;
				}
			}
			$local['forloop'] = array(
				'counter'  => $i + 1,
				'counter0' => $i,
				'first'    => 0 === $i,
				'last'     => $i === $total - 1,
			);
			$salida .= $this->render( $cuerpo, $local );
		}
		return $salida;
	}

	private function render_etiqueta( $etiqueta, $args, $ctx ) {
		switch ( $etiqueta ) {
			case 'extends':
				return '';
			case 'include':
				$motor          = new self();
				$motor->bloques = array();
				return $motor->render_archivo( (string) self::expresion( $args[0], $ctx ), $ctx );
			case 'csrf_token':
				return '<input type="hidden" name="csrfmiddlewaretoken" value="' . esc_attr( mx_csrf() ) . '">';
			case 'static':
				$ruta = (string) self::expresion( $args[0], $ctx );
				return esc_url( MX_URL . 'estaticos/' . $ruta . '?v=' . MX_VERSION );
			case 'url':
				$valores = array();
				foreach ( array_slice( $args, 1 ) as $arg ) {
					$valores[] = self::expresion( $arg, $ctx );
				}
				return esc_attr( mx_url( self::expresion( $args[0], $ctx ), ...$valores ) );
			case 'now':
				return esc_html( mx_fecha( current_time( 'mysql' ), self::expresion( $args[0], $ctx ) ) );
			case 'icono':
				return mx_icono( self::expresion( $args[0], $ctx ), isset( $args[1] ) ? self::expresion( $args[1], $ctx ) : '' );
			case 'estrellas':
				return mx_estrellas( self::expresion( $args[0], $ctx ), isset( $args[1] ) ? self::expresion( $args[1], $ctx ) : '' );
			case 'grafico_lineas':
				return mx_grafico_lineas( self::expresion( $args[0], $ctx ) );
		}
		throw new RuntimeException( "Etiqueta desconocida: $etiqueta" );
	}

	/** Evalúa «variable|filtro:argumento». */
	public static function expresion( $texto, $ctx ) {
		preg_match_all( '/(?:[^|"\']|"[^"]*"|\'[^\']*\')+/', $texto, $m );
		$partes = $m[0];
		$valor  = self::valor( trim( array_shift( $partes ) ), $ctx );
		foreach ( $partes as $filtro ) {
			$filtro = trim( $filtro );
			$arg    = null;
			$corte  = strpos( $filtro, ':' );
			if ( false !== $corte ) {
				$arg    = self::valor( substr( $filtro, $corte + 1 ), $ctx );
				$filtro = substr( $filtro, 0, $corte );
			}
			$valor = mx_filtro( $filtro, $valor, $arg );
		}
		return $valor;
	}

	private static function valor( $texto, $ctx ) {
		if ( '' === $texto ) {
			return null;
		}
		$c = $texto[0];
		if ( '"' === $c || "'" === $c ) {
			return substr( $texto, 1, -1 );
		}
		if ( is_numeric( $texto ) ) {
			return $texto + 0;
		}
		if ( in_array( $texto, array( 'True', 'False', 'None' ), true ) ) {
			return 'True' === $texto ? true : ( 'False' === $texto ? false : null );
		}
		$claves = explode( '.', $texto );
		$raiz   = array_shift( $claves );
		$valor  = array_key_exists( $raiz, $ctx ) ? $ctx[ $raiz ] : null;
		foreach ( $claves as $clave ) {
			$valor = mx_attr( $valor, $clave );
		}
		return $valor;
	}

	/** Condiciones: or, and, not, in, not in, ==, !=, <, >, <=, >=. */
	private static function condicion( $tokens, $ctx ) {
		$pos = 0;
		return mx_verdadero( self::cond_or( $tokens, $pos, $ctx ) );
	}
	private static function cond_or( $t, &$p, $ctx ) {
		$v = self::cond_and( $t, $p, $ctx );
		while ( isset( $t[ $p ] ) && 'or' === $t[ $p ] ) {
			$p++;
			$d = self::cond_and( $t, $p, $ctx );
			$v = mx_verdadero( $v ) || mx_verdadero( $d );
		}
		return $v;
	}
	private static function cond_and( $t, &$p, $ctx ) {
		$v = self::cond_not( $t, $p, $ctx );
		while ( isset( $t[ $p ] ) && 'and' === $t[ $p ] ) {
			$p++;
			$d = self::cond_not( $t, $p, $ctx );
			$v = mx_verdadero( $v ) && mx_verdadero( $d );
		}
		return $v;
	}
	private static function cond_not( $t, &$p, $ctx ) {
		if ( isset( $t[ $p ] ) && 'not' === $t[ $p ] ) {
			$p++;
			return ! mx_verdadero( self::cond_not( $t, $p, $ctx ) );
		}
		$a  = self::expresion( $t[ $p++ ], $ctx );
		$op = isset( $t[ $p ] ) ? $t[ $p ] : null;
		if ( 'not' === $op && isset( $t[ $p + 1 ] ) && 'in' === $t[ $p + 1 ] ) {
			$p += 2;
			return ! self::contiene( self::expresion( $t[ $p++ ], $ctx ), $a );
		}
		if ( ! in_array( $op, array( '==', '!=', '<', '>', '<=', '>=', 'in' ), true ) ) {
			return $a;
		}
		$p++;
		$b = self::expresion( $t[ $p++ ], $ctx );
		switch ( $op ) {
			case '==':
				return self::iguales( $a, $b );
			case '!=':
				return ! self::iguales( $a, $b );
			case '<':
				return $a < $b;
			case '>':
				return $a > $b;
			case '<=':
				return $a <= $b;
			case '>=':
				return $a >= $b;
		}
		return self::contiene( $b, $a );
	}
	private static function iguales( $a, $b ) {
		if ( null === $a || null === $b ) {
			return $a === $b;
		}
		return $a == $b; // phpcs:ignore -- Los números pueden llegar como texto.
	}
	private static function contiene( $conjunto, $valor ) {
		if ( null === $valor ) {
			return false;
		}
		if ( is_array( $conjunto ) ) {
			return in_array( $valor, $conjunto ); // phpcs:ignore
		}
		return '' !== (string) $valor && false !== strpos( (string) $conjunto, (string) $valor );
	}
}

/* ---------------------------------------------------------------------
 * Filtros
 * ------------------------------------------------------------------ */

function mx_filtro( $nombre, $valor, $arg ) {
	switch ( $nombre ) {
		case 'cop':
			return mx_cop( $valor );
		case 'length':
			return is_array( $valor ) || $valor instanceof Countable ? count( $valor ) : mb_strlen( mx_texto( $valor ) );
		case 'tono':
			return mx_tono( $valor );
		case 'etiqueta_estado':
			return mx_etiqueta_estado( $valor );
		case 'iniciales':
			return mx_iniciales( $valor );
		case 'icono_campo':
			return mx_icono_campo( $valor );
		case 'urlencode':
			return str_replace( '%2F', '/', rawurlencode( mx_texto( $valor ) ) );
		case 'date':
			return mx_fecha( $valor, $arg );
		case 'timesince':
			return mx_hace( $valor );
		case 'default':
			return mx_verdadero( $valor ) ? $valor : $arg;
		case 'pluralize':
			$formas = explode( ',', null === $arg ? 's' : $arg );
			if ( 1 === count( $formas ) ) {
				array_unshift( $formas, '' );
			}
			$n = is_array( $valor ) ? count( $valor ) : (float) $valor;
			return 1.0 === (float) $n ? $formas[0] : $formas[1];
		case 'floatformat':
			return null === $valor || '' === $valor ? '' : number_format( (float) $valor, abs( (int) $arg ), ',', '.' );
		case 'truncatechars':
			$texto = mx_texto( $valor );
			return mb_strlen( $texto ) > $arg ? mb_substr( $texto, 0, $arg - 1 ) . '…' : $texto;
		case 'stringformat':
			return 'd' === $arg ? (string) (int) $valor : ( null === $valor ? 'None' : mx_texto( $valor ) );
		case 'slice':
			list( $desde ) = explode( ':', $arg );
			return mb_substr( mx_texto( $valor ), (int) $desde );
	}
	throw new RuntimeException( "Filtro desconocido: $nombre" );
}
