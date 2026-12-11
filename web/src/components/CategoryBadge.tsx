import { Icon } from "../icons";
import { CATEGORY_COLORS, categoryIcon } from "../labels";

export function CategoryBadge({ category, size = 28 }: { category: string; size?: number }) {
  return (
    <span className="badge" style={{ background: CATEGORY_COLORS[category] ?? "#868e96", width: size, height: size }}>
      <Icon name={categoryIcon(category)} size={Math.round(size * 0.65)} />
    </span>
  );
}
