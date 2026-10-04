interface ResearchProgressProps {
  percent: number;
  completedCount: number;
  totalCount: number;
}

export function ResearchProgress({ percent, completedCount, totalCount }: ResearchProgressProps) {
  return (
    <div>
      <div className="flex items-center justify-between mb-2">
        <p className="text-[13px] text-text-secondary">
          {completedCount} of {totalCount} agents completed
        </p>
        <p className="text-[13px] font-medium text-text-primary tabular-nums">{percent}%</p>
      </div>
      <div className="h-1.5 w-full rounded-full bg-card-elevated overflow-hidden">
        <div
          className="h-full rounded-full bg-accent transition-all duration-500 ease-out"
          style={{ width: `${percent}%` }}
        />
      </div>
    </div>
  );
}
