"use client";

import { useEffect, useState } from "react";
import { CalendarDays, ChevronLeft, ChevronRight } from "lucide-react";
import type { TimetableOccurrenceDto } from "@pansgpt/types";
import { addDateDays, dateWeekDays, formatDateOnly, localTodayIso } from "@pansgpt/ui/shell";
import { env } from "@/env";
import { getTimetable } from "@/lib/academic";
import { useAuth } from "@/lib/auth-context";

type WeekResult = { week: string; rows: TimetableOccurrenceDto[] } | { week: string; error: true };

const dayLabel = { weekday: "long", day: "numeric", month: "long" } as const;

export function TimetableModalView(): React.ReactElement {
  const { session } = useAuth();
  const token = session?.access_token;
  const [selectedDay, setSelectedDay] = useState(localTodayIso);
  const [attempt, setAttempt] = useState(0);
  const [result, setResult] = useState<WeekResult | null>(null);
  const today = localTodayIso();
  const days = dateWeekDays(selectedDay);
  const firstDay = days[0]!;
  const lastDay = days[6]!;
  const current = result?.week === firstDay ? result : null;
  const classes =
    current && "rows" in current ? current.rows.filter((row) => row.date === selectedDay) : [];

  useEffect(() => {
    if (!token) return;
    const controller = new AbortController();
    void getTimetable(env.NEXT_PUBLIC_API_URL, token, firstDay, lastDay, controller.signal).then(
      (rows) => {
        if (!controller.signal.aborted) setResult({ week: firstDay, rows });
      },
      () => {
        if (!controller.signal.aborted) setResult({ week: firstDay, error: true });
      }
    );
    return () => controller.abort();
  }, [attempt, firstDay, lastDay, token]);

  function chooseDay(day: string): void {
    if (day < firstDay || day > lastDay) setResult(null);
    setSelectedDay(day);
  }

  return (
    <section className="planner-timetable" aria-label="Weekly timetable">
      <div className="planner-timetable-toolbar">
        <div className="planner-timetable-week">
          <h2>Week of {formatDateOnly(firstDay)}</h2>
          <p>Class times are shown as published by your institution.</p>
        </div>
        <div className="planner-timetable-actions">
          <button
            type="button"
            aria-label="Previous week"
            onClick={() => chooseDay(addDateDays(selectedDay, -7))}
          >
            <ChevronLeft size={18} aria-hidden="true" />
          </button>
          <button type="button" onClick={() => chooseDay(localTodayIso())}>
            Today
          </button>
          <button
            type="button"
            aria-label="Next week"
            onClick={() => chooseDay(addDateDays(selectedDay, 7))}
          >
            <ChevronRight size={18} aria-hidden="true" />
          </button>
        </div>
      </div>
      <div className="planner-timetable-days" role="group" aria-label="Day of the week">
        {days.map((day) => (
          <button
            key={day}
            type="button"
            aria-label={formatDateOnly(day, dayLabel, "en-GB")}
            aria-current={day === today ? "date" : undefined}
            aria-pressed={day === selectedDay}
            onClick={() => chooseDay(day)}
          >
            <span>{formatDateOnly(day, { weekday: "short" })}</span>
            <span>{formatDateOnly(day, { day: "numeric" })}</span>
          </button>
        ))}
      </div>
      <h3 className="planner-timetable-date">
        {selectedDay === today ? "Today · " : ""}
        {formatDateOnly(selectedDay, dayLabel, "en-GB")}
      </h3>
      {!token || (current && "error" in current) ? (
        <div className="planner-timetable-state">
          <p role="alert">Your timetable could not be loaded.</p>
          <button
            type="button"
            onClick={() => {
              setResult(null);
              setAttempt((value) => value + 1);
            }}
          >
            Retry
          </button>
        </div>
      ) : !current ? (
        <p className="planner-timetable-state" role="status">
          Loading timetable…
        </p>
      ) : classes.length === 0 ? (
        <div className="planner-timetable-state" role="status">
          <CalendarDays size={22} aria-hidden="true" />
          <p>No classes are scheduled for this day.</p>
        </div>
      ) : (
        <ul className="planner-timetable-classes">
          {classes.map((row) => (
            <li key={row.id}>
              <span>{row.time_slot.trim() || row.start_time || "Time not specified"}</span>
              <div>
                <strong>{row.course_title}</strong>
                <p>
                  {row.course_code}
                  {row.venue ? ` · ${row.venue}` : ""}
                </p>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
