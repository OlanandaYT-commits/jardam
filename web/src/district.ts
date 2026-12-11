type Ring = number[][]; // [долгота, широта]

export interface District {
  properties: { name: string };
  geometry: { type: string; coordinates: unknown };
}

/** Луч вправо: нечётное число пересечений с границей — точка внутри. */
function inRing(ring: Ring, lon: number, lat: number) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i];
    const [xj, yj] = ring[j];
    if (yi > lat !== yj > lat && lon < ((xj - xi) * (lat - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

/** Название района, в котором находится точка. Считается на устройстве: координаты никуда не уходят. */
export function findDistrict(districts: District[], lat: number, lon: number): string | null {
  const found = districts.find(({ geometry }) => {
    const polygons = (geometry.type === "Polygon" ? [geometry.coordinates] : geometry.coordinates) as Ring[][];
    return polygons.some(([outer, ...holes]) => inRing(outer, lon, lat) && !holes.some((h) => inRing(h, lon, lat)));
  });
  return found?.properties.name ?? null;
}
