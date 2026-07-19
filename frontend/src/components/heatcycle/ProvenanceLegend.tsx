export function ProvenanceLegend({ className = "" }: { className?: string }) {
  return (
    <div className={`flex flex-wrap items-center gap-x-5 gap-y-2 text-xs text-muted-foreground ${className}`}>
      <span className="inline-flex items-center gap-2">
        <span className="h-2.5 w-2.5 rounded-full bg-real" aria-hidden />
        <span>
          <span className="font-medium text-foreground">Real</span> — weather, demographic marginals
        </span>
      </span>
      <span className="inline-flex items-center gap-2">
        <span className="h-2.5 w-2.5 rounded-full bg-synthetic" aria-hidden />
        <span>
          <span className="font-medium text-foreground">Synthetic</span> — physiology, cycle data
        </span>
      </span>
    </div>
  );
}
