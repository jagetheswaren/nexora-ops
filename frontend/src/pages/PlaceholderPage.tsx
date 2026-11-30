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
    <div className="h-full overflow-y-auto p-6 pb-24 max-w-4xl mx-auto space-y-4">
      <div>
        <h1 className="font-display text-xl font-semibold text-[var(--text)]">{title}</h1>
        <p className="text-xs text-[var(--muted)] mt-0.5">{description}</p>
      </div>
      <div className="surface-panel p-5 text-xs text-[var(--muted)] space-y-2">
        <div className="font-medium text-[var(--text)]">Scheduled for {milestone}</div>
        <p>
          Canvas view is currently under review. This route is wired to the Mission Control dock and
          will be implemented after your Canvas approval.
        </p>
      </div>
    </div>
  );
}
