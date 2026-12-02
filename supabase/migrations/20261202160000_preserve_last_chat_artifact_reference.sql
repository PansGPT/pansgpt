BEGIN;

CREATE OR REPLACE FUNCTION public.enqueue_chat_artifact_cleanup() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,public AS $$
DECLARE
  artifact_key text;
BEGIN
  FOR artifact_key IN
    SELECT DISTINCT item->>'storage_key' FROM public.chat_messages m
    CROSS JOIN LATERAL jsonb_array_elements(CASE WHEN jsonb_typeof(m.tool_calls->'artifacts')='array'
       THEN m.tool_calls->'artifacts' ELSE '[]'::jsonb END) item
    WHERE m.session_id=OLD.id AND m.role='assistant'
      AND (
        split_part(item->>'storage_key','/',1)='artifacts'
          AND split_part(item->>'storage_key','/',3)=OLD.user_id::text
        OR item->>'storage_key' ~ '^universities/[0-9a-f-]{36}/artifacts/(docs|pdf|pptx|md)/[A-Za-z0-9_.-]+$'
        OR item->>'storage_key' ~ ('^[0-9a-f-]{36}/private/'||OLD.user_id::text||
                                  '/artifacts/[0-9a-f-]{36}\.(pdf|docx|pptx|md)$')
      )
    ORDER BY 1
  LOOP
    -- Separate the lock and lookup so a waiting deletion can observe the
    -- preceding transaction's committed removal under READ COMMITTED.
    PERFORM pg_advisory_xact_lock(hashtextextended('chat-artifact-cleanup:'||artifact_key,0));
    INSERT INTO public.storage_cleanup_jobs(object_key)
    SELECT artifact_key
    WHERE NOT EXISTS (
      SELECT 1 FROM public.chat_messages other
      JOIN public.chat_sessions retained ON retained.id=other.session_id
      WHERE other.session_id<>OLD.id AND other.tool_calls ? 'artifacts'
        AND other.tool_calls->'artifacts' @> jsonb_build_array(jsonb_build_object('storage_key',artifact_key))
    )
    ON CONFLICT(object_key) DO UPDATE SET next_attempt_at=least(
       storage_cleanup_jobs.next_attempt_at, excluded.next_attempt_at
    );
  END LOOP;
  RETURN OLD;
END; $$;

REVOKE ALL ON FUNCTION public.enqueue_chat_artifact_cleanup() FROM PUBLIC, anon, authenticated;

COMMIT;
