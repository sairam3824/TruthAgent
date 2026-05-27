import clsx from "clsx";

export function cn(...values: Array<string | false | null | undefined>) {
  return clsx(values);
}

export function formatPercent(value: number) {
  return `${Math.round(value * 100)}%`;
}

export function titleize(value: string) {
  return value
    .toLowerCase()
    .split(/[_\s-]+/)
    .map((token) => token.charAt(0).toUpperCase() + token.slice(1))
    .join(" ");
}
