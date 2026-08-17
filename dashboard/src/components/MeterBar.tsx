type MeterVariant = "good" | "warn" | "danger" | "accent" | "neutral";

export default function MeterBar({
  label,
  value,
  percent,
  variant = "neutral",
}: {
  label: string;
  value: string | number;
  percent: number;
  variant?: MeterVariant;
}) {
  const clamped = Math.max(0, Math.min(100, percent));
  return (
    <div className="meter-bar">
      <div className="meter-bar-row">
        <span className="meter-bar-label">{label}</span>
        <span className="meter-bar-value">{value}</span>
      </div>
      <div className="meter-bar-track">
        <div className={`meter-bar-fill meter-fill-${variant}`} style={{ width: `${clamped}%` }} />
      </div>
    </div>
  );
}
