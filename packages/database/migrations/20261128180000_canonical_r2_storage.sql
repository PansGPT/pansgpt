BEGIN;

-- Rows are entered only for identified, reviewed objects. The operator proves
-- both byte streams and records their digest before making a row eligible.
CREATE TABLE public.r2_storage_moves (
  source_bucket text NOT NULL CHECK (source_bucket IN ('pansgpt-library-staging','pansgpt-library-production')),
  source_key text PRIMARY KEY,
  destination_bucket text NOT NULL CHECK (
    (source_bucket='pansgpt-library-staging' AND destination_bucket='pansgpt-staging') OR
    (source_bucket='pansgpt-library-production' AND destination_bucket='pansgpt-production')
  ),
  destination_key text NOT NULL UNIQUE CHECK (destination_key<>source_key),
  kind text NOT NULL CHECK (kind IN ('original','converted','attachment','artifact')),
  university_id uuid NOT NULL,
  record_id uuid NOT NULL,
  owner_id uuid,
  session_id uuid,
  byte_size bigint NOT NULL CHECK (byte_size>0),
  sha256 text CHECK (sha256 ~ '^[a-f0-9]{64}$'),
  source_etag text,
  destination_etag text,
  state text NOT NULL DEFAULT 'planned' CHECK (state IN ('planned','verified','applied')),
  verified_at timestamptz,
  applied_at timestamptz,
  CHECK (state='planned' OR (sha256 IS NOT NULL AND nullif(source_etag,'') IS NOT NULL
    AND nullif(destination_etag,'') IS NOT NULL AND verified_at IS NOT NULL)),
  CHECK (
    (kind='original' AND owner_id IS NULL AND session_id IS NULL
      AND destination_key ~ ('^'||university_id||'/shared/documents/'||record_id||'/original\.(pdf|docx?|pptx?)$')) OR
    (kind='converted' AND owner_id IS NULL AND session_id IS NULL
      AND destination_key=university_id||'/shared/documents/'||record_id||'/converted.pdf') OR
    (kind='attachment' AND owner_id IS NOT NULL AND session_id IS NOT NULL
      AND destination_key ~ ('^'||university_id||'/private/'||owner_id||'/chat/'||session_id||'/'||record_id||'\.(pdf|docx|pptx|txt|md|csv|png|jpg)$')) OR
    (kind='artifact' AND owner_id IS NOT NULL AND session_id IS NULL
      AND destination_key ~ ('^'||university_id||'/private/'||owner_id||'/artifacts/'||record_id||'\.(pdf|docx|pptx|md)$'))
  )
);
ALTER TABLE public.r2_storage_moves ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.r2_storage_moves FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT ON public.r2_storage_moves TO service_role;

-- Called by the database owner in the approved write-free window. A stale or
-- conflicting reference aborts the entire batch. Physical copies stay in place.
CREATE FUNCTION public.rebind_r2_storage_moves(p_reverse boolean DEFAULT false)
RETURNS integer LANGUAGE plpgsql SET search_path=pg_catalog,public AS $$
DECLARE
  move public.r2_storage_moves;
  old_key text;
  new_key text;
  changed integer;
  total integer := 0;
BEGIN
  LOCK TABLE public.r2_storage_moves, public.documents, public.chat_attachments,
    public.chat_sessions, public.chat_messages, public.background_jobs,
    public.storage_cleanup_jobs IN SHARE ROW EXCLUSIVE MODE;

  IF NOT p_reverse AND EXISTS(SELECT 1 FROM public.r2_storage_moves WHERE state='planned') THEN
    RAISE EXCEPTION 'Unverified rows remain in the storage manifest';
  END IF;
  IF EXISTS(SELECT 1 FROM public.documents WHERE ingestion_lock_id IS NOT NULL
       AND embedding_status='processing')
     OR EXISTS(SELECT 1 FROM public.background_jobs WHERE status IN ('pending','delivered'))
     OR EXISTS(SELECT 1 FROM public.chat_sessions WHERE active_run_id IS NOT NULL) THEN
    RAISE EXCEPTION 'Drain active storage jobs and leases before rebinding';
  END IF;

  FOR move IN SELECT * FROM public.r2_storage_moves
    WHERE state=CASE WHEN p_reverse THEN 'applied' ELSE 'verified' END ORDER BY source_key
  LOOP
    old_key := CASE WHEN p_reverse THEN move.destination_key ELSE move.source_key END;
    new_key := CASE WHEN p_reverse THEN move.source_key ELSE move.destination_key END;
    IF EXISTS(SELECT 1 FROM public.storage_cleanup_jobs WHERE object_key IN (old_key,new_key))
       OR public.storage_object_referenced(new_key) THEN
      RAISE EXCEPTION 'Storage rebind conflicts with a saved reference or cleanup job';
    END IF;

    IF move.kind='original' THEN
      UPDATE public.documents
      SET storage_key=new_key,
          upload_etag=CASE WHEN upload_etag IS NULL THEN NULL
            WHEN p_reverse THEN move.source_etag ELSE move.destination_etag END
      WHERE id=move.record_id AND university_id=move.university_id AND storage_key=old_key
        AND file_size_bytes=move.byte_size
        AND (upload_expires_at IS NULL OR upload_etag=CASE
          WHEN p_reverse THEN move.destination_etag ELSE move.source_etag END);
    ELSIF move.kind='converted' THEN
      UPDATE public.documents SET converted_key=new_key
      WHERE id=move.record_id AND university_id=move.university_id AND converted_key=old_key;
    ELSIF move.kind='attachment' THEN
      UPDATE public.chat_attachments SET object_key=new_key
      WHERE id=move.record_id AND user_id=move.owner_id AND session_id=move.session_id
        AND object_key=old_key AND byte_size=move.byte_size
        AND (p_reverse OR split_part(old_key,'/',1)='chat'
          AND split_part(old_key,'/',2)=move.university_id::text);
    ELSE
      IF EXISTS (
        SELECT 1 FROM public.chat_messages m JOIN public.chat_sessions s ON s.id=m.session_id
        WHERE m.tool_calls->'artifacts' @> jsonb_build_array(jsonb_build_object('storage_key',old_key))
        AND (s.user_id<>move.owner_id OR m.role<>'assistant')
      ) THEN
        RAISE EXCEPTION 'Artifact provenance disagrees with the manifest';
      END IF;
      IF NOT p_reverse AND NOT (
        split_part(old_key,'/',1)='artifacts' AND split_part(old_key,'/',2)=move.university_id::text
          AND split_part(old_key,'/',3)=move.owner_id::text
        OR split_part(old_key,'/',1)='universities' AND split_part(old_key,'/',2)=move.university_id::text
          AND split_part(old_key,'/',3)='artifacts'
      ) THEN
        RAISE EXCEPTION 'Artifact origin disagrees with the manifest';
      END IF;
      UPDATE public.chat_messages m
      SET tool_calls=jsonb_set(m.tool_calls,'{artifacts}',(
        SELECT jsonb_agg(CASE WHEN item->>'storage_key'=old_key THEN item || jsonb_build_object(
          'storage_key',new_key,'download_url','/api/v1/library/artifacts/download?key='||new_key
        ) ELSE item END ORDER BY ord)
        FROM jsonb_array_elements(m.tool_calls->'artifacts') WITH ORDINALITY AS a(item,ord)
      ))
      FROM public.chat_sessions s
      WHERE m.session_id=s.id AND s.user_id=move.owner_id AND m.role='assistant'
        AND m.tool_calls->'artifacts' @> jsonb_build_array(jsonb_build_object('storage_key',old_key));
    END IF;
    GET DIAGNOSTICS changed=ROW_COUNT;
    IF changed=0 THEN RAISE EXCEPTION 'Manifest object has no matching authoritative reference'; END IF;

    UPDATE public.background_jobs SET storage_key=new_key WHERE storage_key=old_key;
    IF public.storage_object_referenced(old_key) THEN
      RAISE EXCEPTION 'Unhandled reference remains at the old key';
    END IF;
    UPDATE public.r2_storage_moves
    SET state=CASE WHEN p_reverse THEN 'verified' ELSE 'applied' END,
        applied_at=CASE WHEN p_reverse THEN NULL ELSE now() END
    WHERE source_key=move.source_key;
    total := total+1;
  END LOOP;
  RETURN total;
END; $$;
REVOKE ALL ON FUNCTION public.rebind_r2_storage_moves(boolean) FROM PUBLIC, anon, authenticated, service_role;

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
      OR item->>'storage_key' ~ ('^[0-9a-f-]{36}/private/'||OLD.user_id||
                                '/artifacts/[0-9a-f-]{36}\.(pdf|docx|pptx|md)$')
    )
  ON CONFLICT(object_key) DO UPDATE SET next_attempt_at=least(
     storage_cleanup_jobs.next_attempt_at, excluded.next_attempt_at
  );
  RETURN OLD;
END; $$;

COMMIT;
