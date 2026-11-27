"use client";
import { useState } from "react";
import { ChevronLeft, ChevronRight, Flame } from "lucide-react";
import { Tooltip, addDateDays, formatDateOnly, parseDateOnly } from "@pansgpt/ui/shell";
import { useDashboard } from "./dashboard-data";

export function StudyActivity({ today }: { today: string }): React.ReactElement {
  const data = useDashboard();
  const [month, setMonth] = useState(today.slice(0, 7) + "-01");
  const [selected, setSelected] = useState<string | null>(null);
  const activity = new Map(data.dailyActivity.map((item) => [item.date, item.tasks_completed]));
  const first = parseDateOnly(month)!;
  const daysInMonth = new Date(
    Date.UTC(first.getUTCFullYear(), first.getUTCMonth() + 1, 0)
  ).getUTCDate();
  const firstWeekday = first.getUTCDay();
  function moveMonth(offset: number): void {
    setMonth(
      new Date(Date.UTC(first.getUTCFullYear(), first.getUTCMonth() + offset, 1))
        .toISOString()
        .slice(0, 10)
    );
    setSelected(null);
  }
  const selectedDay = selected ? activity.get(selected) : undefined;
  return (
    <section className="study-activity" aria-label="Study streak">
      <header>
        <h3>
          <Flame size={17} aria-hidden="true" />
          {data.loading || data.activityError
            ? "Study activity"
            : `${data.currentStreakDays} day streak`}
        </h3>
      </header>
      <div className="study-activity-month">
        <button
          aria-label="Previous activity month"
          disabled={!!data.activityFrom && month <= `${data.activityFrom.slice(0, 7)}-01`}
          onClick={() => moveMonth(-1)}
        >
          <ChevronLeft size={17} />
        </button>
        <strong>{formatDateOnly(month, { month: "long", year: "numeric" })}</strong>
        <button
          aria-label="Next activity month"
          disabled={month.slice(0, 7) >= today.slice(0, 7)}
          onClick={() => moveMonth(1)}
        >
          <ChevronRight size={17} />
        </button>
      </div>
      {data.loading ? (
        <p role="status">Loading study activity…</p>
      ) : data.activityError ? (
        <div role="alert">
          <p>Study activity is unavailable.</p>
          <button onClick={data.reload}>Try again</button>
        </div>
      ) : (
        <>
          <div className="study-activity-weekdays" aria-hidden="true">
            {["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].map((day) => (
              <span key={day}>{day}</span>
            ))}
          </div>
          <div className="study-activity-grid" aria-label="Daily study activity">
            {Array.from({ length: firstWeekday }, (_, index) => (
              <span key={`empty-${index}`} />
            ))}
            {Array.from({ length: daysInMonth }, (_, index) => {
              const date = addDateDays(month, index);
              const score = activity.get(date) ?? 0;
              const intensity =
                score === 0 ? 0 : score === 1 ? 1 : score === 2 ? 2 : score <= 4 ? 3 : 4;
              const label = `${formatDateOnly(date, { month: "short", day: "numeric" })}: ${score} tasks completed`;
              return (
                <Tooltip key={date} content={label} side="top">
                  <button
                    aria-label={label}
                    aria-pressed={selected === date}
                    aria-current={date === today ? "date" : undefined}
                    data-intensity={intensity}
                    disabled={date > today || (!!data.activityFrom && date < data.activityFrom)}
                    onClick={() => setSelected(date)}
                  >
                    {index + 1}
                  </button>
                </Tooltip>
              );
            })}
          </div>
          <footer>
            <span>Less</span>
            {[0, 1, 2, 3, 4].map((level) => (
              <i key={level} data-intensity={level} aria-hidden="true" />
            ))}
            <span>More</span>
          </footer>
          <p className="study-activity-detail" role="status">
            {selected
              ? `${formatDateOnly(selected, { month: "short", day: "numeric" })} · ${selectedDay ?? 0} tasks completed`
              : "Streaks and activity are based on completed tasks"}
          </p>
        </>
      )}
    </section>
  );
}
