BEGIN;

-- Keep the same class slot unique within a live term, including termless entries.
-- Retain removed rows and allow the same schedule in a different term.
CREATE UNIQUE INDEX timetables_live_term_slot_key
    ON public.timetables (university_id, level, day, time_slot, course_code, academic_session, semester)
    NULLS NOT DISTINCT
    WHERE deleted_at IS NULL;

ALTER TABLE public.timetables
    DROP CONSTRAINT timetables_university_id_level_day_time_slot_course_code_key;

COMMIT;
