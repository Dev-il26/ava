\set ON_ERROR_STOP on
BEGIN;
SELECT pg_advisory_xact_lock(7710001);
DO $$ BEGIN
 IF NOT EXISTS (SELECT FROM schema_migrations WHERE version=3) THEN
  RAISE EXCEPTION 'Apply 003 before 004';
 END IF;
END $$;
SELECT NOT EXISTS(SELECT FROM schema_migrations WHERE version=4) AS apply_v4 \gset
\if :apply_v4
LOCK TABLE appointments, events, review_items IN SHARE ROW EXCLUSIVE MODE;
ALTER TABLE events ADD COLUMN wire_digest text CHECK(wire_digest ~ '^[0-9a-f]{64}$');
ALTER TABLE review_items
 ADD COLUMN hold_generation integer NOT NULL DEFAULT 0 CHECK(hold_generation>=0),
 ADD COLUMN held_at timestamptz,
 ADD COLUMN invalidated_revision integer,
 DROP CONSTRAINT review_items_actor_check,
 DROP CONSTRAINT review_items_action_check,
 ADD CHECK(actor IN ('alice','bob','voice','core','intake','adjudicator')),
 ADD CHECK(action IN ('created','source_changed','source_closed','assign','resolve','reopen',
                      'integrity_hold','integrity_clear'));
GRANT UPDATE(hold_generation,held_at,invalidated_revision) ON review_items TO ava_runtime;
-- Internal deduplication only. No divergent bytes or contact fields.
CREATE TABLE review_conflicts (
 business_id text NOT NULL, review_id uuid NOT NULL, event_id text NOT NULL,
 fingerprint text NOT NULL CHECK(fingerprint ~ '^[0-9a-f]{64}$'),
 generation integer NOT NULL CHECK(generation>0),
 PRIMARY KEY(business_id,review_id,event_id,fingerprint),
 UNIQUE(business_id,review_id,generation),
 FOREIGN KEY(business_id,review_id) REFERENCES review_items
);
-- Explicit synthetic directory. Do not infer a unit from a listing identifier.
CREATE TABLE transfer_units (
 business_id text REFERENCES businesses, listing_ref text, unit text NOT NULL,
 PRIMARY KEY(business_id,listing_ref)
);
INSERT INTO transfer_units VALUES ('harbour','DEMO-UNIT-3','3'),('harbour','DEMO-UNIT-4','4');
CREATE TABLE transfer_snapshots (
 business_id text NOT NULL, appointment_id uuid NOT NULL, revision integer NOT NULL,
 listing_ref text NOT NULL, unit text, starts_at timestamptz NOT NULL,
 PRIMARY KEY(business_id,appointment_id,revision),
 FOREIGN KEY(business_id,appointment_id,revision)
  REFERENCES approval_requests(business_id,appointment_id,revision) DEFERRABLE INITIALLY DEFERRED
);
-- Seed only the present source. Nothing historical is reconstructed.
INSERT INTO transfer_snapshots
 SELECT business_id,id,revision,listing_ref,NULL,starts_at FROM appointments;
CREATE FUNCTION capture_transfer() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_OP='INSERT' OR NEW.revision<>OLD.revision THEN
  INSERT INTO public.transfer_snapshots VALUES
   (NEW.business_id,NEW.id,NEW.revision,NEW.listing_ref,
    (SELECT unit FROM public.transfer_units
     WHERE business_id=NEW.business_id AND listing_ref=NEW.listing_ref),NEW.starts_at);
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER capture_transfer AFTER INSERT OR UPDATE OF revision ON appointments
 FOR EACH ROW EXECUTE FUNCTION capture_transfer();
-- Finish deferred backfill checks before applying forced RLS.
SET CONSTRAINTS ALL IMMEDIATE;
DO $policy$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['review_conflicts','transfer_units','transfer_snapshots'] LOOP
  EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY',t);
  EXECUTE format($sql$CREATE POLICY tenant_scope ON %I TO ava_runtime
   USING (business_id=current_setting('ava.business',true))
   WITH CHECK (business_id=current_setting('ava.business',true))$sql$,t);
  EXECUTE format('GRANT SELECT ON %I TO ava_runtime',t);
 END LOOP;
END $policy$;
GRANT INSERT ON review_conflicts,transfer_snapshots TO ava_runtime;
INSERT INTO schema_migrations(version) VALUES(4);
\endif
COMMIT;
