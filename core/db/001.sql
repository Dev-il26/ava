\set ON_ERROR_STOP on
BEGIN;
SELECT pg_advisory_xact_lock(7710001);
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
CREATE TABLE IF NOT EXISTS schema_migrations(version integer PRIMARY KEY, installed_at timestamptz NOT NULL DEFAULT now());
SELECT NOT EXISTS(SELECT FROM schema_migrations WHERE version=1) AS apply_v1 \gset
\if :apply_v1
CREATE TABLE businesses (
 business_id text PRIMARY KEY CHECK(business_id ~ '^[a-z][a-z0-9-]{1,39}$'),
 label text NOT NULL, tz text NOT NULL DEFAULT 'America/Toronto'
);
CREATE TABLE customers (
 business_id text NOT NULL REFERENCES businesses, id uuid DEFAULT gen_random_uuid(),
 full_name text NOT NULL, email text, phone text NOT NULL, created_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(business_id,id), UNIQUE(business_id,phone)
);
CREATE TABLE calls (
 business_id text NOT NULL REFERENCES businesses, id uuid DEFAULT gen_random_uuid(),
 customer_id uuid NOT NULL, external_id text NOT NULL, source text NOT NULL,
 received_at timestamptz NOT NULL DEFAULT now(), PRIMARY KEY(business_id,id),
 UNIQUE(business_id,external_id), FOREIGN KEY(business_id,customer_id) REFERENCES customers
);
CREATE TABLE appointments (
 business_id text NOT NULL REFERENCES businesses, id uuid DEFAULT gen_random_uuid(),
 call_id uuid NOT NULL, listing_ref text NOT NULL, agent text NOT NULL,
 starts_at timestamptz NOT NULL, alternatives jsonb NOT NULL, revision integer NOT NULL DEFAULT 1,
 status text NOT NULL CHECK (status IN ('pending_approval','approved','confirmed','cancelled','declined')),
 updated_at timestamptz NOT NULL DEFAULT now(), PRIMARY KEY(business_id,id), UNIQUE(business_id,call_id),
 FOREIGN KEY(business_id,call_id) REFERENCES calls
);
-- All v0.1 slots are exactly 30 minutes and aligned to the half hour.
CREATE UNIQUE INDEX one_slot ON appointments(business_id, agent, starts_at) WHERE status='confirmed';
CREATE TABLE approval_requests (
 business_id text NOT NULL REFERENCES businesses, id uuid DEFAULT gen_random_uuid(),
 appointment_id uuid NOT NULL, revision integer NOT NULL, starts_at timestamptz NOT NULL,
 status text NOT NULL CHECK (status IN ('pending','approved','declined','withdrawn','superseded')),
 source text, decided_at timestamptz, created_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(business_id,id), UNIQUE(business_id,appointment_id,revision),
 FOREIGN KEY(business_id,appointment_id) REFERENCES appointments
);
CREATE TABLE tasks (
 business_id text NOT NULL REFERENCES businesses, id uuid DEFAULT gen_random_uuid(),
 appointment_id uuid NOT NULL, owner_ref text NOT NULL, next_action text NOT NULL,
 status text NOT NULL CHECK(status IN ('open','done','cancelled')),
 due_at timestamptz NOT NULL, PRIMARY KEY(business_id,id), UNIQUE(business_id,appointment_id),
 FOREIGN KEY(business_id,appointment_id) REFERENCES appointments
);
CREATE TABLE follow_ups (
 business_id text NOT NULL REFERENCES businesses, id uuid DEFAULT gen_random_uuid(),
 appointment_id uuid NOT NULL, due_at timestamptz NOT NULL,
 status text NOT NULL CHECK(status IN ('scheduled','escalated','resolved','cancelled')),
 PRIMARY KEY(business_id,id), UNIQUE(business_id,appointment_id),
 FOREIGN KEY(business_id,appointment_id) REFERENCES appointments
);
CREATE TABLE integration_configs (
 business_id text NOT NULL REFERENCES businesses, kind text NOT NULL,
 provider text NOT NULL, settings jsonb NOT NULL DEFAULT '{}',
 PRIMARY KEY(business_id,kind)
);
CREATE TABLE audit_history (
 business_id text NOT NULL REFERENCES businesses, seq bigint GENERATED ALWAYS AS IDENTITY,
 appointment_id uuid NOT NULL, actor text NOT NULL, action text NOT NULL,
 prior_state text, new_state text NOT NULL, revision integer NOT NULL,
 event_id text NOT NULL, occurred_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(business_id,seq), UNIQUE(business_id,event_id),
 FOREIGN KEY(business_id,appointment_id) REFERENCES appointments
);
CREATE TABLE events (
 business_id text NOT NULL REFERENCES businesses, event_id text NOT NULL, digest text NOT NULL,
 response jsonb NOT NULL, created_at timestamptz NOT NULL DEFAULT now(), PRIMARY KEY(business_id,event_id)
);
INSERT INTO businesses(business_id,label) VALUES
 ('harbour','Harbour Example Realty'),('cedar','Cedar Example Realty');
INSERT INTO integration_configs(business_id,kind,provider)
 SELECT business_id, kind, provider FROM businesses CROSS JOIN
 (VALUES ('ai','template'), ('calendar','fixture'), ('voice','normalized-v1'), ('delivery','preview')) AS defaults(kind,provider);
DO $policy$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['businesses','customers','calls','appointments','approval_requests',
  'tasks','follow_ups','integration_configs','events','audit_history'] LOOP
  EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY',t);
  EXECUTE format($sql$CREATE POLICY tenant_scope ON %I TO ava_runtime
   USING (business_id = current_setting('ava.business',true))
   WITH CHECK (business_id = current_setting('ava.business',true))$sql$,t);
  EXECUTE format('GRANT SELECT ON %I TO ava_runtime',t);
 END LOOP;
END $policy$;
GRANT INSERT ON customers,calls,appointments,approval_requests,tasks,follow_ups,events,audit_history TO ava_runtime;
GRANT UPDATE ON appointments,approval_requests,tasks,follow_ups TO ava_runtime;
GRANT UPDATE(email,full_name) ON customers TO ava_runtime;
GRANT UPDATE(provider,settings) ON integration_configs TO ava_runtime;
INSERT INTO schema_migrations VALUES (1,now());
\endif
GRANT SELECT ON schema_migrations TO ava_runtime;
COMMIT;
