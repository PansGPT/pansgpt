BEGIN;

ALTER TABLE public.documents
  ADD COLUMN upload_expires_at timestamptz,
  ADD COLUMN upload_etag text,
  ADD CONSTRAINT documents_upload_verification_check
    CHECK (upload_etag IS NULL OR upload_expires_at IS NOT NULL);

-- All first-party document mutations use the API's server connection.
REVOKE INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER ON public.documents FROM PUBLIC, anon, authenticated;

CREATE POLICY documents_storage_access ON public.documents
  AS RESTRICTIVE FOR SELECT TO authenticated
  USING (deleted_at IS NULL AND (upload_expires_at IS NULL OR upload_etag IS NOT NULL)
    AND EXISTS (
      SELECT 1 FROM public.users u WHERE u.id=auth.uid() AND u.deleted_at IS NULL
        AND u.account_status NOT IN ('suspended','banned','rejected')
        AND NOT (u.account_status='pending' AND 'lecturer'=ANY(u.roles))
        AND ('super_admin'=ANY(u.roles) OR (u.university_id=documents.university_id AND (
          'university_admin'=ANY(u.roles)
          OR ('lecturer'=ANY(u.roles) AND (documents.status='active' OR documents.uploaded_by=u.id))
          OR (documents.status='active' AND (
            coalesce(cardinality(documents.target_levels),0)=0
            OR u.current_level=ANY(documents.target_levels)
          ))
        )))
    ));

-- A stale delivery cannot claim an upload whose bytes never passed confirmation.
CREATE OR REPLACE FUNCTION public.claim_document_ingestion(doc_id uuid, worker_id uuid)
RETURNS boolean LANGUAGE plpgsql SET search_path=public,pg_temp AS $$
DECLARE v_claimed integer;
BEGIN
  UPDATE public.documents
  SET embedding_status='processing', ingestion_lock_id=worker_id,
      ingestion_heartbeat=now(), updated_at=now()
  WHERE id=doc_id AND status='active' AND deleted_at IS NULL
    AND (upload_expires_at IS NULL OR upload_etag IS NOT NULL)
    AND (embedding_status='pending'
         OR (embedding_status='processing' AND ingestion_heartbeat < now()-interval '10 minutes'));
  GET DIAGNOSTICS v_claimed=ROW_COUNT;
  RETURN v_claimed>0;
END; $$;

ALTER TABLE public.storage_cleanup_jobs
  ADD COLUMN next_attempt_at timestamptz NOT NULL DEFAULT now();

CREATE INDEX storage_cleanup_jobs_due ON public.storage_cleanup_jobs(next_attempt_at)
  WHERE NOT is_prefix AND attempts < 10;

CREATE INDEX chat_artifact_references ON public.chat_messages
  USING gin ((tool_calls->'artifacts') jsonb_path_ops)
  WHERE tool_calls ? 'artifacts';

-- Preserve source IDs before a future source-document purge nulls the conversation's FK.
UPDATE public.chat_messages m
SET tool_calls=jsonb_set(m.tool_calls, '{artifacts}', (
  SELECT jsonb_agg(CASE WHEN jsonb_typeof(item)='object' THEN item || jsonb_build_object(
    'source_document_ids',
    CASE WHEN jsonb_typeof(item->'source_document_ids')='array'
         THEN item->'source_document_ids' ELSE '[]'::jsonb END || jsonb_build_array(s.document_id)
  ) ELSE item END ORDER BY ord)
  FROM jsonb_array_elements(CASE WHEN jsonb_typeof(m.tool_calls->'artifacts')='array'
    THEN m.tool_calls->'artifacts' ELSE '[]'::jsonb END) WITH ORDINALITY AS a(item, ord)
))
FROM public.chat_sessions s
WHERE m.session_id=s.id AND s.document_id IS NOT NULL
  AND jsonb_typeof(m.tool_calls->'artifacts')='array'
  AND CASE WHEN jsonb_typeof(m.tool_calls->'artifacts')='array'
          THEN jsonb_array_length(m.tool_calls->'artifacts')>0 ELSE false END;

CREATE OR REPLACE FUNCTION public.enqueue_chat_artifact_cleanup() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,public AS $$
BEGIN
  INSERT INTO public.storage_cleanup_jobs(object_key)
  SELECT DISTINCT item->>'storage_key' FROM public.chat_messages m
  CROSS JOIN LATERAL jsonb_array_elements(CASE WHEN jsonb_typeof(m.tool_calls->'artifacts')='array'
     THEN m.tool_calls->'artifacts' ELSE '[]'::jsonb END) item
  WHERE m.session_id=OLD.id AND m.role='assistant'
    AND (
      split_part(item->>'storage_key','/',1)='artifacts'
        AND split_part(item->>'storage_key','/',3)=OLD.user_id::text
      OR item->>'storage_key' ~ '^universities/[0-9a-f-]{36}/artifacts/(docs|pdf|pptx|md)/[A-Za-z0-9_.-]+$'
    )
  ON CONFLICT(object_key) DO UPDATE SET next_attempt_at=least(
     storage_cleanup_jobs.next_attempt_at, excluded.next_attempt_at
  );
  RETURN OLD;
END; $$;

CREATE OR REPLACE FUNCTION public.purge_soft_deleted_records()
RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=public,pg_temp AS $$
BEGIN
  WITH removed AS (
    DELETE FROM public.documents
    WHERE deleted_at < now()-interval '30 days'
       OR (upload_etag IS NULL AND upload_expires_at < now()-interval '1 day'
           AND deleted_at IS NULL)
    RETURNING storage_key, converted_key
  )
  INSERT INTO public.storage_cleanup_jobs(object_key)
    SELECT storage_key FROM removed
    UNION SELECT converted_key FROM removed WHERE converted_key IS NOT NULL
    ON CONFLICT(object_key) DO NOTHING;
  DELETE FROM public.chat_sessions WHERE deleted_at < now()-interval '30 days'
    OR user_id IN (SELECT id FROM public.users WHERE deleted_at < now()-interval '30 days');
  DELETE FROM public.quizzes WHERE deleted_at < now()-interval '30 days';
  DELETE FROM public.general_notes WHERE deleted_at < now()-interval '30 days';
  DELETE FROM auth.users WHERE id IN (SELECT id FROM public.users WHERE deleted_at < now()-interval '30 days');
END; $$;

CREATE FUNCTION public.storage_object_referenced(key text) RETURNS boolean
LANGUAGE sql STABLE SET search_path=pg_catalog,public AS $$
  SELECT EXISTS(SELECT 1 FROM public.documents WHERE storage_key=key OR converted_key=key)
      OR EXISTS(SELECT 1 FROM public.chat_attachments WHERE object_key=key)
      OR EXISTS(SELECT 1 FROM public.document_notes WHERE storage_key=key)
      OR EXISTS(SELECT 1 FROM public.users WHERE avatar_key=key)
      OR EXISTS(SELECT 1 FROM public.background_jobs
          WHERE storage_key=key AND status IN ('pending','delivered'))
      OR EXISTS(SELECT 1 FROM public.chat_messages WHERE image_keys @> ARRAY[key])
      OR EXISTS(SELECT 1 FROM public.chat_messages
          WHERE tool_calls ? 'artifacts' AND tool_calls->'artifacts'
          @> jsonb_build_array(jsonb_build_object('storage_key',key)));
$$;
REVOKE ALL ON FUNCTION public.storage_object_referenced(text) FROM PUBLIC,anon,authenticated;
GRANT EXECUTE ON FUNCTION public.storage_object_referenced(text) TO service_role;

COMMIT;
