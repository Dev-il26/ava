\set ON_ERROR_STOP on
BEGIN;
SELECT pg_advisory_xact_lock(7710001);
SELECT NOT EXISTS(SELECT FROM schema_migrations WHERE version=2) AS apply_v2 \gset
\if :apply_v2
-- Freeze the submitted contact on the inquiry. A new call using the same
-- number must never rewrite details of a previously approved viewing.
ALTER TABLE calls ADD COLUMN contact jsonb;
UPDATE calls k SET contact=jsonb_build_object('full_name',c.full_name,'phone',c.phone,'email',c.email)
 FROM customers c WHERE (c.business_id,c.id)=(k.business_id,k.customer_id);
ALTER TABLE calls ALTER COLUMN contact SET NOT NULL;
ALTER TABLE calls ADD COLUMN input_revision integer NOT NULL DEFAULT 1 CHECK(input_revision>0);
GRANT UPDATE(customer_id,contact,input_revision) ON calls TO ava_runtime;

CREATE TABLE callback_requests (
 business_id text NOT NULL, id uuid DEFAULT gen_random_uuid(), call_id uuid NOT NULL,
 status text NOT NULL DEFAULT 'pending_review' CHECK(status='pending_review'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(), event_id text NOT NULL,
 PRIMARY KEY(business_id,id), UNIQUE(business_id,call_id), UNIQUE(business_id,event_id),
 FOREIGN KEY(business_id,call_id) REFERENCES calls,
 FOREIGN KEY(business_id,event_id) REFERENCES events DEFERRABLE INITIALLY DEFERRED
);
-- Historical evidence is append-only and valid only for its exact approval.
CREATE TABLE confirmation_checks (
 business_id text NOT NULL, approval_id uuid NOT NULL, appointment_id uuid NOT NULL,
 revision integer NOT NULL, listing_ref text NOT NULL, agent text NOT NULL,
 starts_at timestamptz NOT NULL, ends_at timestamptz NOT NULL,
 verified_at timestamptz NOT NULL, expires_at timestamptz NOT NULL,
 proofs jsonb NOT NULL, PRIMARY KEY(business_id,approval_id),
 FOREIGN KEY(business_id,appointment_id,revision) REFERENCES approval_requests(business_id,appointment_id,revision),
 FOREIGN KEY(business_id,approval_id) REFERENCES approval_requests,
 CHECK(ends_at=starts_at+interval '30 minutes' AND expires_at>verified_at),
 CHECK(proofs ?& ARRAY['listing_side','realtor_calendar'])
);
DO $policy$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['callback_requests','confirmation_checks'] LOOP
  EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY',t);
  EXECUTE format($sql$CREATE POLICY tenant_scope ON %I TO ava_runtime
   USING (business_id=current_setting('ava.business',true))
   WITH CHECK (business_id=current_setting('ava.business',true))$sql$,t);
  EXECUTE format('GRANT SELECT, INSERT ON %I TO ava_runtime',t);
 END LOOP;
END $policy$;
INSERT INTO schema_migrations(version) VALUES (2);
\endif
COMMIT;
