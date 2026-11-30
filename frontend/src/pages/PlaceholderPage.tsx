export function PlaceholderPage({
  title,
  milestone,
  description,
}: {
  title: string;
  milestone: string;
  description: string;
}) {
  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-base font-semibold text-[var(--text)]">{title}</h1>
        <p className="text-xs text-[var(--text-muted)]">{description}</p>
      </div>
      <div className="panel p-6 text-xs text-[var(--text-muted)] space-y-2">
        <div className="font-medium text-[var(--text)]">Scheduled for {milestone}</div>
        <p>
          This workspace route is wired in the Milestone 1 shell and awaits backend models and
          endpoints before displaying live operational records.
        </p>
      </div>
    </div>
  );
}
