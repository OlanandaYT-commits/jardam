/** Незакрытые статусы: всё, кроме «Закрыто» и «Ложный вызов». */
export const ACTIVE_STATUSES = "new,verified,in_progress";

/** Параметры списка событий для карты. */
export function mapQuery(options: { bbox: string | null; categories: string[]; privileged: boolean; showClosed: boolean; district?: string | null }) {
  const query: Record<string, string> = {};
  // Новости своего района показываем целиком, куда бы ни была отодвинута карта
  if (options.district) query.district = options.district;
  else if (options.bbox) query.bbox = options.bbox;
  if (options.categories.length) query.categories = options.categories.join(",");
  // Службе закрытые на карте мешают: показываем их, только когда она сама попросит
  if (options.privileged && !options.showClosed) query.status = ACTIVE_STATUSES;
  return query;
}
