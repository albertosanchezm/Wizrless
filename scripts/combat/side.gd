class_name Side
## Escala de la vista lateral: pantalla = mundo (sin escorzo), 90 px por unidad. Sustituye a la clase Iso del
## proyecto isometrico con la misma interfaz, para que el combate copiado de alli funcione sin cambios:
## "altura" pasa a ser simplemente hacia arriba en pantalla.

const PPU := 90.0
const HEIGHT_PX := 90.0
const TILE := 64.0


static func to_world(screen_v: Vector2) -> Vector2:
	return screen_v


static func to_screen(world_v: Vector2) -> Vector2:
	return world_v


static func dist_units(a: Vector2, b: Vector2) -> float:
	return a.distance_to(b) / PPU


static func height(h_units: float) -> Vector2:
	return Vector2(0.0, -h_units * HEIGHT_PX)
