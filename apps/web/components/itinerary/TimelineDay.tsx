/**
 * TimelineDay — Single day tab in the itinerary day navigator.
 *
 * Pure presentational — renders a single day button with day number,
 * date abbreviation, and active/completed state.
 */

export interface TimelineDayProps {
  day: number;
  date: string;        // ISO date "YYYY-MM-DD"
  title: string;
  isActive: boolean;
  isCompleted?: boolean;
  onClick: (day: number) => void;
}

export function TimelineDay({
  day, date, title, isActive, isCompleted = true, onClick,
}: TimelineDayProps) {
  const dayOfWeek = new Date(date + "T00:00:00").toLocaleDateString("en-IN", { weekday: "short" });
  const dayNum    = new Date(date + "T00:00:00").getDate();
  const month     = new Date(date + "T00:00:00").toLocaleDateString("en-IN", { month: "short" });

  return (
    <button
      type="button"
      onClick={() => onClick(day)}
      aria-current={isActive ? "true" : undefined}
      aria-label={`Day ${day}: ${title}, ${dayOfWeek} ${dayNum} ${month}`}
      className={`
        group flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left
        transition-all duration-150 focus-visible:outline-brand-400
        ${isActive
          ? "bg-brand-600/20 ring-1 ring-brand-500/40"
          : "hover:bg-surface-800"
        }
      `}
    >
      {/* Day number badge */}
      <div
        className={`
          flex h-9 w-9 flex-shrink-0 flex-col items-center justify-center rounded-lg text-xs font-bold
          ${isActive
            ? "bg-brand-600 text-white shadow-brand-glow"
            : isCompleted
              ? "bg-surface-800 text-slate-300"
              : "bg-surface-900 text-slate-500"
          }
        `}
        aria-hidden="true"
      >
        <span className="text-[10px] font-normal leading-none opacity-75">{dayOfWeek}</span>
        <span className="leading-none">{dayNum}</span>
      </div>

      {/* Label */}
      <div className="min-w-0">
        <p className={`text-xs font-semibold leading-tight ${isActive ? "text-brand-300" : "text-slate-300 group-hover:text-slate-100"}`}>
          Day {day}
        </p>
        <p className={`truncate text-xs leading-tight ${isActive ? "text-brand-400/70" : "text-slate-500"}`}>
          {title}
        </p>
      </div>
    </button>
  );
}
