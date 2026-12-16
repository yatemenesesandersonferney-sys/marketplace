<?php
/**
 * Código QR de la etiqueta de envío y archivo de Excel del reporte de ventas,
 * hechos en PHP sin instalar librerías.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/* ---------------------------------------------------------------------
 * QR versión 2, corrección M: hasta 26 caracteres («MX|pedido|código» usa menos de 20)
 * ------------------------------------------------------------------ */

/** Multiplicación en GF(256), la aritmética de la corrección de errores del QR. */
function mx_gf( $a, $b ) {
	$r = 0;
	while ( $b ) {
		if ( $b & 1 ) {
			$r ^= $a;
		}
		$a = $a << 1;
		if ( $a & 0x100 ) {
			$a ^= 0x11D;
		}
		$b >>= 1;
	}
	return $r;
}

/** Matriz de 25 × 25 con 1 (negro) y 0 (blanco). */
function mx_qr_matriz( $texto ) {
	$largo = strlen( $texto );
	if ( $largo > 26 ) {
		throw new RuntimeException( 'Texto muy largo para el código QR.' );
	}
	// Datos: modo byte (0100), longitud, contenido, final y relleno hasta 28 bytes.
	$bits = '0100' . str_pad( decbin( $largo ), 8, '0', STR_PAD_LEFT );
	for ( $i = 0; $i < $largo; $i++ ) {
		$bits .= str_pad( decbin( ord( $texto[ $i ] ) ), 8, '0', STR_PAD_LEFT );
	}
	$bits .= '0000';
	$datos = array_map( 'bindec', str_split( $bits, 8 ) );
	for ( $i = 0; count( $datos ) < 28; $i++ ) {
		$datos[] = $i % 2 ? 0x11 : 0xEC;
	}
	// Corrección de errores Reed-Solomon: 16 bytes.
	$gen = array( 1 );
	$raiz = 1;
	for ( $i = 0; $i < 16; $i++ ) {
		$nuevo = array_fill( 0, count( $gen ) + 1, 0 );
		foreach ( $gen as $k => $c ) {
			$nuevo[ $k ]     ^= $c;
			$nuevo[ $k + 1 ] ^= mx_gf( $c, $raiz );
		}
		$gen  = $nuevo;
		$raiz = mx_gf( $raiz, 2 );
	}
	$resto = array_merge( $datos, array_fill( 0, 16, 0 ) );
	for ( $i = 0; $i < 28; $i++ ) {
		$f = $resto[ $i ];
		foreach ( $gen as $k => $c ) {
			$resto[ $i + $k ] ^= mx_gf( $c, $f );
		}
	}
	$todo = '';
	foreach ( array_merge( $datos, array_slice( $resto, 28 ) ) as $byte ) {
		$todo .= str_pad( decbin( $byte ), 8, '0', STR_PAD_LEFT );
	}
	$todo .= '0000000'; // Bits sobrantes de la versión 2.

	// Patrones fijos: tres esquinas, alineación, líneas de tiempo y formato.
	$n = 25;
	$m = array_fill( 0, $n, array_fill( 0, $n, null ) );
	foreach ( array( array( 0, 0 ), array( 0, $n - 7 ), array( $n - 7, 0 ) ) as $e ) {
		for ( $y = -1; $y <= 7; $y++ ) {
			for ( $x = -1; $x <= 7; $x++ ) {
				$fy = $e[0] + $y;
				$fx = $e[1] + $x;
				if ( $fy >= 0 && $fy < $n && $fx >= 0 && $fx < $n ) {
					$dentro        = $y >= 0 && $y <= 6 && $x >= 0 && $x <= 6;
					$m[ $fy ][ $fx ] = (int) ( $dentro && ( 0 === $y || 6 === $y || 0 === $x || 6 === $x || ( $y >= 2 && $y <= 4 && $x >= 2 && $x <= 4 ) ) );
				}
			}
		}
	}
	for ( $y = -2; $y <= 2; $y++ ) {
		for ( $x = -2; $x <= 2; $x++ ) {
			$m[ 18 + $y ][ 18 + $x ] = (int) ( 2 === max( abs( $y ), abs( $x ) ) || ( 0 === $y && 0 === $x ) );
		}
	}
	for ( $i = 8; $i < $n - 8; $i++ ) {
		$m[6][ $i ] = 1 - $i % 2;
		$m[ $i ][6] = 1 - $i % 2;
	}
	$formato = '101010000010010'; // Corrección M con máscara 0.
	for ( $i = 0; $i < 15; $i++ ) {
		$b = (int) $formato[ $i ];
		if ( $i < 6 ) {
			$m[8][ $i ] = $b;
		} elseif ( $i < 8 ) {
			$m[8][ $i + 1 ] = $b;
		} elseif ( 8 === $i ) {
			$m[7][8] = $b;
		} else {
			$m[ 14 - $i ][8] = $b;
		}
		if ( $i < 7 ) {
			$m[ $n - 1 - $i ][8] = $b;
		} else {
			$m[8][ $n - 15 + $i ] = $b;
		}
	}
	$m[ $n - 8 ][8] = 1; // Módulo siempre negro.

	// Datos en zigzag desde la esquina inferior derecha, con la máscara 0.
	$p      = 0;
	$arriba = true;
	for ( $col = $n - 1; $col > 0; $col -= 2 ) {
		if ( 6 === $col ) {
			$col--;
		}
		for ( $k = 0; $k < $n; $k++ ) {
			$y = $arriba ? $n - 1 - $k : $k;
			foreach ( array( $col, $col - 1 ) as $x ) {
				if ( null === $m[ $y ][ $x ] ) {
					$m[ $y ][ $x ] = (int) $todo[ $p++ ] ^ ( 0 === ( $y + $x ) % 2 ? 1 : 0 );
				}
			}
		}
		$arriba = ! $arriba;
	}
	return $m;
}

function mx_qr_svg( $texto ) {
	$m    = mx_qr_matriz( $texto );
	$ruta = '';
	foreach ( $m as $y => $fila ) {
		foreach ( $fila as $x => $negro ) {
			$ruta .= $negro ? 'M' . ( $x + 1 ) . ' ' . ( $y + 1 ) . 'h1v1h-1z' : '';
		}
	}
	return '<svg xmlns="http://www.w3.org/2000/svg" width="135" height="135" viewBox="0 0 27 27" class="segno" shape-rendering="crispEdges"><path fill="#fff" d="M0 0h27v27H0z"/><path fill="#000" d="' . $ruta . '"/></svg>';
}

/* ---------------------------------------------------------------------
 * Excel
 * ------------------------------------------------------------------ */

/** Arma un archivo ZIP sin comprimir: un .xlsx es un ZIP con archivos XML. */
function mx_zip( $archivos ) {
	$cuerpo = '';
	$indice = '';
	foreach ( $archivos as $nombre => $datos ) {
		$comun   = pack( 'vvvvvVVVvv', 20, 0x0800, 0, 0, 0x21, crc32( $datos ), strlen( $datos ), strlen( $datos ), strlen( $nombre ), 0 );
		$indice .= "PK\x01\x02" . pack( 'v', 20 ) . $comun . pack( 'vvvVV', 0, 0, 0, 0, strlen( $cuerpo ) ) . $nombre;
		$cuerpo .= "PK\x03\x04" . $comun . $nombre . $datos;
	}
	$n = count( $archivos );
	return $cuerpo . $indice . "PK\x05\x06" . pack( 'vvvvVVv', 0, 0, $n, $n, strlen( $indice ), strlen( $cuerpo ), 0 );
}

function mx_excel_ventas( $desde, $hasta, $filas ) {
	$cab   = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' . "\n";
	$texto = function ( $ref, $valor, $estilo ) {
		return "<c r=\"$ref\" s=\"$estilo\" t=\"inlineStr\"><is><t>" . htmlspecialchars( preg_replace( '/[\x00-\x08\x0b\x0c\x0e-\x1f]/', '', $valor ), ENT_XML1 | ENT_QUOTES, 'UTF-8' ) . '</t></is></c>';
	};
	$num   = function ( $ref, $valor, $estilo ) {
		return "<c r=\"$ref\" s=\"$estilo\"><v>" . ( 0 + $valor ) . '</v></c>';
	};
	// Estilos: 0 normal, 1 título, 2 encabezado, 3 dinero, 4 texto, 5 fecha, 6 total, 7 etiqueta de total.
	$hoja = '<row r="1">' . $texto( 'A1', "MarketExpress · Ventas del $desde al $hasta", 1 ) . '</row><row r="3">';
	foreach ( array( 'Pedido', 'Fecha', 'Cliente', 'Estado', 'Método', 'Pago', 'Subtotal', 'IVA (19%)', 'Envío', 'Total' ) as $i => $titulo ) {
		$hoja .= $texto( chr( 65 + $i ) . '3', $titulo, 2 );
	}
	$hoja .= '</row>';
	$r     = 4;
	foreach ( $filas as $f ) {
		$dia   = ( strtotime( $f['fecha'] . ' UTC' ) - strtotime( '1899-12-30 UTC' ) ) / 86400;
		$hoja .= "<row r=\"$r\">" . $num( "A$r", (int) $f['pedido'], 4 ) . $num( "B$r", $dia, 5 ) . $texto( "C$r", $f['cliente'], 4 ) . $texto( "D$r", $f['estado'], 4 )
			. $texto( "E$r", $f['metodo'], 4 ) . $texto( "F$r", $f['pago'], 4 ) . $num( "G$r", $f['subtotal'], 3 ) . $num( "H$r", $f['iva'], 3 ) . $num( "I$r", $f['envio'], 3 ) . $num( "J$r", $f['total'], 3 ) . '</row>';
		$r++;
	}
	$hoja .= "<row r=\"$r\">" . $texto( "F$r", 'Totales', 7 );
	foreach ( array( 'G' => 'subtotal', 'H' => 'iva', 'I' => 'envio', 'J' => 'total' ) as $col => $campo ) {
		$suma  = array_sum( array_column( $filas, $campo ) );
		$hoja .= "<c r=\"$col$r\" s=\"6\">" . ( $filas ? "<f>SUM({$col}4:$col" . ( $r - 1 ) . ')</f>' : '' ) . "<v>$suma</v></c>";
	}
	$hoja .= '</row>';
	$anchos = '';
	foreach ( array( 9, 12, 26, 16, 16, 16, 14, 14, 14, 14 ) as $i => $ancho ) {
		$anchos .= sprintf( '<col min="%1$d" max="%1$d" width="%2$d" customWidth="1"/>', $i + 1, $ancho );
	}
	$ns      = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main';
	$rel     = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships';
	$paq     = 'http://schemas.openxmlformats.org/package/2006';
	$borde   = '<left style="thin"><color auto="1"/></left><right style="thin"><color auto="1"/></right><top style="thin"><color auto="1"/></top><bottom style="thin"><color auto="1"/></bottom><diagonal/>';
	$estilos = "<styleSheet xmlns=\"$ns\"><numFmts count=\"1\"><numFmt numFmtId=\"164\" formatCode=\"&quot;$&quot;#,##0\"/></numFmts>"
		. '<fonts count="4"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="14"/><name val="Calibri"/></font><font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font></fonts>'
		. '<fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF2563EB"/><bgColor indexed="64"/></patternFill></fill></fills>'
		. "<borders count=\"3\"><border><left/><right/><top/><bottom/><diagonal/></border><border>$borde</border><border><left/><right/><top style=\"medium\"><color auto=\"1\"/></top><bottom/><diagonal/></border></borders>"
		. '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="8">'
		. '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"/>'
		. '<xf numFmtId="0" fontId="2" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1"/><xf numFmtId="164" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" applyBorder="1"/>'
		. '<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1"/><xf numFmtId="14" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" applyBorder="1"/>'
		. '<xf numFmtId="164" fontId="3" fillId="0" borderId="2" xfId="0" applyNumberFormat="1" applyFont="1" applyBorder="1"/><xf numFmtId="0" fontId="3" fillId="0" borderId="2" xfId="0" applyFont="1" applyBorder="1"/>'
		. '</cellXfs></styleSheet>';
	$tipo = 'application/vnd.openxmlformats-officedocument.spreadsheetml';
	return mx_zip(
		array(
			'[Content_Types].xml'        => $cab . "<Types xmlns=\"$paq/content-types\"><Default Extension=\"rels\" ContentType=\"application/vnd.openxmlformats-package.relationships+xml\"/><Default Extension=\"xml\" ContentType=\"application/xml\"/><Override PartName=\"/xl/workbook.xml\" ContentType=\"$tipo.sheet.main+xml\"/><Override PartName=\"/xl/worksheets/sheet1.xml\" ContentType=\"$tipo.worksheet+xml\"/><Override PartName=\"/xl/styles.xml\" ContentType=\"$tipo.styles+xml\"/></Types>",
			'_rels/.rels'                => $cab . "<Relationships xmlns=\"$paq/relationships\"><Relationship Id=\"rId1\" Type=\"$rel/officeDocument\" Target=\"xl/workbook.xml\"/></Relationships>",
			'xl/workbook.xml'            => $cab . "<workbook xmlns=\"$ns\" xmlns:r=\"$rel\"><sheets><sheet name=\"Ventas\" sheetId=\"1\" r:id=\"rId1\"/></sheets></workbook>",
			'xl/_rels/workbook.xml.rels' => $cab . "<Relationships xmlns=\"$paq/relationships\"><Relationship Id=\"rId1\" Type=\"$rel/worksheet\" Target=\"worksheets/sheet1.xml\"/><Relationship Id=\"rId2\" Type=\"$rel/styles\" Target=\"styles.xml\"/></Relationships>",
			'xl/styles.xml'              => $cab . $estilos,
			'xl/worksheets/sheet1.xml'   => $cab . "<worksheet xmlns=\"$ns\"><sheetViews><sheetView workbookViewId=\"0\"><pane ySplit=\"3\" topLeftCell=\"A4\" activePane=\"bottomLeft\" state=\"frozen\"/></sheetView></sheetViews><cols>$anchos</cols><sheetData>$hoja</sheetData></worksheet>",
		)
	);
}
