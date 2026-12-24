// Days: a number to draw with, and words to read. They are written as 2026-01-09, so two of them compare as text.

const LENGTH = 24 * 60 * 60 * 1000;

export const day = (iso) => Date.parse(`${iso}T00:00Z`) / LENGTH;
export const plus = (iso, days) => new Date((day(iso) + days) * LENGTH).toISOString().slice(0, 10);

const words = (options) => (iso) => new Date(`${iso}T12:00Z`).toLocaleDateString("en-US", { timeZone: "UTC", ...options });

export const short = words({ month: "short", day: "numeric" });
export const plain = words({ month: "long", day: "numeric" });
export const long = words({ month: "long", day: "numeric", year: "numeric" });
export const brief = words({ month: "short", day: "numeric", year: "numeric" });
export const month = words({ month: "short" });

export const later = (a, b) => (a > b ? a : b);
export const earlier = (a, b) => (a < b ? a : b);
