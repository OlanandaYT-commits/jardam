/** Зона объявления из API: GeoJSON Polygon или MultiPolygon (часть районов состоит из двух кусков). */
type Ring = [number, number][];
type Area = { type: "Polygon"; coordinates: Ring[] } | { type: "MultiPolygon"; coordinates: Ring[][] };

/** Внешние границы для карты, точки в порядке [широта, долгота]. */
export function alertRings(area: unknown): Ring[] {
  if (!area) return [];
  const geo = area as Area;
  const polygons = geo.type === "MultiPolygon" ? geo.coordinates : [geo.coordinates];
  return polygons.map((polygon) => polygon[0].map(([lon, lat]) => [lat, lon]));
}
