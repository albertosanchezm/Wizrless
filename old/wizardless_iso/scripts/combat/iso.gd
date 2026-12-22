class_name Iso
## Conversiones de la vista isometrica 2:1 (camara a 30 grados, 115 px por unidad).
## "Pantalla" = coordenadas del lienzo; "mundo" = plano del suelo en px sin aplastar (y * 2).

const PPU := 115.0
const HEIGHT_PX := 115.0 * 0.8660254  # px de pantalla por unidad de altura (cos 30)


static func to_world(screen_v: Vector2) -> Vector2:
	return Vector2(screen_v.x, screen_v.y * 2.0)


static func to_screen(world_v: Vector2) -> Vector2:
	return Vector2(world_v.x, world_v.y * 0.5)


static func dist_units(a: Vector2, b: Vector2) -> float:
	## distancia sobre el suelo, en unidades, entre dos puntos de pantalla
	return to_world(b - a).length() / PPU


static func height(h_units: float) -> Vector2:
	## desplazamiento en pantalla de algo a `h_units` de altura sobre su punto de suelo
	return Vector2(0.0, -h_units * HEIGHT_PX)
