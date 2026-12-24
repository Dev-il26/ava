\set ON_ERROR_STOP on
BEGIN;
SELECT pg_advisory_xact_lock(7710001);
SELECT NOT EXISTS(SELECT FROM schema_migrations WHERE version=3) AS apply_v3 \gset
\if :apply_v3
-- Take the same locks before backfill and trigger creation. No missing concurrent inserts.
LOCK TABLE appointments, callback_requests IN SHARE ROW EXCLUSIVE MODE;
CREATE TABLE review_items (
 business_id text NOT NULL REFERENCES businesses,
 review_id uuid DEFAULT gen_random_uuid(), kind text NOT NULL, reason text NOT NULL,
 appointment_id uuid, callback_id uuid,
 event_id text, body_digest text, source_call text, input_revision integer, disputed_fields jsonb,
 status text NOT NULL DEFAULT 'open', assignee text CHECK (assignee IN ('alice','bob')),
 resolution text CHECK (resolution IN ('handled','duplicate','referred','source_closed')),
 revision integer NOT NULL DEFAULT 1 CHECK(revision>0),
 actor text NOT NULL CHECK(actor IN ('alice','bob','voice','core')),
 action text NOT NULL DEFAULT 'created' CHECK(action IN
   ('created','source_changed','source_closed','assign','resolve','reopen')),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(business_id,review_id),
 UNIQUE(business_id,appointment_id), UNIQUE(business_id,callback_id), UNIQUE(business_id,event_id),
 FOREIGN KEY(business_id,appointment_id) REFERENCES appointments,
 FOREIGN KEY(business_id,callback_id) REFERENCES callback_requests,
 CHECK (
  (kind='viewing' AND appointment_id IS NOT NULL AND callback_id IS NULL AND event_id IS NULL)
  OR (kind='callback' AND callback_id IS NOT NULL AND appointment_id IS NULL AND event_id IS NULL)
  OR (kind='manual_review' AND appointment_id IS NULL AND callback_id IS NULL AND event_id IS NOT NULL
     AND body_digest IS NOT NULL AND source_call IS NOT NULL AND input_revision IS NOT NULL
     AND input_revision>0 AND disputed_fields IS NOT NULL AND jsonb_typeof(disputed_fields)='array')),
 CHECK (
  (status='open' AND assignee IS NULL AND resolution IS NULL)
  OR (status='assigned' AND assignee IS NOT NULL AND resolution IS NULL)
  OR (status='resolved' AND resolution IS NOT NULL
      AND ((resolution='source_closed' AND kind='viewing' AND assignee IS NULL)
          OR (resolution<>'source_closed' AND assignee IS NOT NULL))))
);
CREATE INDEX review_queue ON review_items(business_id,created_at,review_id) WHERE status<>'resolved';
CREATE TABLE review_history (
 business_id text NOT NULL, review_id uuid NOT NULL, revision integer NOT NULL,
 actor text NOT NULL, action text NOT NULL, status text NOT NULL, assignee text, resolution text,
 occurred_at timestamptz NOT NULL,
 PRIMARY KEY(business_id,review_id,revision),
 FOREIGN KEY(business_id,review_id) REFERENCES review_items
);

-- Invoker rights and forced RLS apply to all runtime writes, including triggers.
CREATE FUNCTION record_review() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 INSERT INTO public.review_history VALUES
 (NEW.business_id,NEW.review_id,NEW.revision,NEW.actor,NEW.action,NEW.status,
  NEW.assignee,NEW.resolution,NEW.updated_at);
 RETURN NEW;
END $$;
CREATE TRIGGER log_review AFTER INSERT OR UPDATE ON review_items
 FOR EACH ROW EXECUTE FUNCTION record_review();

CREATE FUNCTION project_review() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE closed boolean;
BEGIN
 IF TG_TABLE_NAME='callback_requests' THEN
  INSERT INTO public.review_items(business_id,kind,reason,callback_id,actor,created_at)
   VALUES (NEW.business_id,'callback','callback_requested',NEW.id,'core',NEW.created_at);
 ELSIF TG_OP='INSERT' THEN
  INSERT INTO public.review_items(business_id,kind,reason,appointment_id,actor)
   VALUES (NEW.business_id,'viewing','viewing_request',NEW.id,'core');
 ELSIF (NEW.status,NEW.revision) IS DISTINCT FROM (OLD.status,OLD.revision) THEN
  closed := NEW.status IN ('confirmed','cancelled','declined');
  UPDATE public.review_items SET status=CASE WHEN closed THEN 'resolved' ELSE 'open' END,
   assignee=NULL, resolution=CASE WHEN closed THEN 'source_closed' END,
   revision=revision+1, actor='core', action=CASE WHEN closed THEN 'source_closed' ELSE 'source_changed' END,
   updated_at=clock_timestamp()
   WHERE business_id=NEW.business_id AND appointment_id=NEW.id;
  IF NOT FOUND THEN RAISE EXCEPTION 'Missing review projection'; END IF;
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER viewing_review AFTER INSERT OR UPDATE OF status,revision ON appointments
 FOR EACH ROW EXECUTE FUNCTION project_review();
CREATE TRIGGER callback_review AFTER INSERT ON callback_requests
 FOR EACH ROW EXECUTE FUNCTION project_review();

INSERT INTO review_items(business_id,kind,reason,appointment_id,actor,created_at,status,resolution)
 SELECT a.business_id,'viewing','viewing_request',a.id,'core',c.received_at,
   CASE WHEN a.status IN ('pending_approval','approved') THEN 'open' ELSE 'resolved' END,
   CASE WHEN a.status NOT IN ('pending_approval','approved') THEN 'source_closed' END
 FROM appointments a JOIN calls c ON (c.business_id,c.id)=(a.business_id,a.call_id);
INSERT INTO review_items(business_id,kind,reason,callback_id,actor,created_at)
 SELECT business_id,'callback','callback_requested',id,'core',created_at FROM callback_requests;
DO $policy$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['review_items','review_history'] LOOP
  EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY',t);
  EXECUTE format($sql$CREATE POLICY tenant_scope ON %I TO ava_runtime
   USING (business_id=current_setting('ava.business',true))
   WITH CHECK (business_id=current_setting('ava.business',true))$sql$,t);
  EXECUTE format('GRANT SELECT, INSERT ON %I TO ava_runtime',t);
 END LOOP;
END $policy$;
GRANT UPDATE(status,assignee,resolution,revision,actor,action,updated_at) ON review_items TO ava_runtime;
INSERT INTO schema_migrations(version) VALUES (3);
\endif
COMMIT;
