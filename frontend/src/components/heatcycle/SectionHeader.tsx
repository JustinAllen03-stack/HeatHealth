export function SectionHeader({
  num,
  label,
  title,
  description,
}: {
  num: string;
  label: string;
  title: string;
  description?: string;
}) {
  return (
    <div>
      <div className="flex items-center gap-3 font-mono text-[11px] uppercase tracking-[0.18em] text-muted-foreground">
        <span className="h-px w-8 bg-border-strong" aria-hidden />
        <span>
          {num} · {label}
        </span>
      </div>
      <h2 className="mt-5 font-mono text-2xl font-semibold tracking-tight text-foreground sm:text-3xl">
        {title}
      </h2>
      {description && (
        <p className="mt-3 max-w-3xl text-sm leading-relaxed text-muted-foreground sm:text-base">
          {description}
        </p>
      )}
    </div>
  );
}
