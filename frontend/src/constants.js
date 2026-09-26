export const STAGES = [
  { value: "BOOKED", label: "Booked", short: "Booked" },
  { value: "PICKED_UP", label: "Picked up", short: "Picked up" },
  { value: "IN_TRANSIT", label: "In transit", short: "In transit" },
  { value: "AT_DESTINATION", label: "Reached destination branch", short: "At branch" },
  { value: "OUT_FOR_DELIVERY", label: "Out for delivery", short: "Out for delivery" },
  { value: "DELIVERED", label: "Delivered", short: "Delivered" },
];

export const STAGE_LABEL = Object.fromEntries(STAGES.map((s) => [s.value, s.label]));

// Stages recorded by the origin branch; the rest belong to the destination.
export const ORIGIN_STAGES = ["PICKED_UP", "IN_TRANSIT"];

export const PRICING = {
  STANDARD: { base: 60, perKg: 25, days: 5, label: "Standard", note: "Delivered in about 5 days" },
  EXPRESS: { base: 120, perKg: 40, days: 2, label: "Express", note: "Delivered in about 2 days" },
};

export const POLL_INTERVAL_MS = 15000;

export function formatDateTime(value) {
  if (!value) return "";
  return new Date(value).toLocaleString(undefined, {
    day: "numeric",
    month: "short",
    hour: "numeric",
    minute: "2-digit",
  });
}

export function formatDate(value) {
  if (!value) return "";
  return new Date(value).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
}

export function formatMoney(value) {
  return new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" }).format(Number(value || 0));
}
