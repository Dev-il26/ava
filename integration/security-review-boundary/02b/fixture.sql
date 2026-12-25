-- Only inside a fresh synthetic 004 cluster. No edits to Core relations or RLS policies.
\set ON_ERROR_STOP on
\getenv reader_pass AVA_READ_PASSWORD
BEGIN;
CREATE ROLE rr_reader LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS
  PASSWORD :'reader_pass';
ALTER ROLE rr_reader SET default_transaction_read_only = on;
GRANT CONNECT ON DATABASE ava_core TO rr_reader;
CREATE SCHEMA rr;
REVOKE ALL ON SCHEMA rr FROM PUBLIC;
GRANT USAGE ON SCHEMA rr TO rr_reader, ava_runtime;

CREATE TABLE rr.principal (
  tenant text REFERENCES public.businesses, actor text, role_name text NOT NULL,
  epoch bigint NOT NULL CHECK(epoch>0), active boolean NOT NULL,
  PRIMARY KEY(tenant,actor)
);
CREATE TABLE rr.credential (
  digest text PRIMARY KEY CHECK(digest ~ '^[a-f0-9]{64}$'),
  tenant text NOT NULL, actor text NOT NULL, role_name text NOT NULL,
  issued_epoch bigint NOT NULL, active boolean NOT NULL,
  FOREIGN KEY(tenant,actor) REFERENCES rr.principal
);
CREATE TABLE rr.scope (
  tenant text, actor text, role_name text NOT NULL, review_id uuid,
  review_revision integer NOT NULL CHECK(review_revision>0), active boolean NOT NULL,
  opaque_ref uuid NOT NULL UNIQUE DEFAULT gen_random_uuid(),
  PRIMARY KEY(tenant,actor,review_id),
  FOREIGN KEY(tenant,actor) REFERENCES rr.principal,
  FOREIGN KEY(tenant,review_id) REFERENCES public.review_items
);

-- A fixed identity lookup, no token table access for either runtime.
CREATE VIEW rr.identity WITH (security_barrier=true) AS
SELECT p.tenant,p.actor,p.role_name
FROM rr.credential c JOIN rr.principal p USING(tenant,actor,role_name)
WHERE c.digest=current_setting('rr.digest',true) AND c.active AND p.active
  AND p.epoch=c.issued_epoch AND p.role_name IN ('reviewer','triage','dispatcher');
GRANT SELECT ON rr.identity TO ava_runtime;
GRANT SELECT ON rr.scope TO ava_runtime;
CREATE VIEW rr.context WITH (security_barrier=true) AS
  SELECT tenant,role_name FROM rr.identity;

-- Run this view under the existing non-bypass Core RLS role. The server login
-- has neither membership in that role nor access to any underlying table.
CREATE VIEW rr.visible WITH (security_barrier=true) AS
SELECT s.opaque_ref,r.kind AS category,
  CASE WHEN r.created_at > CURRENT_TIMESTAMP - interval '1 hour' THEN 'under_hour'
       WHEN r.created_at > CURRENT_TIMESTAMP - interval '1 day' THEN 'under_day'
       ELSE 'older' END AS age_bucket,
  r.held_at IS NOT NULL AS held,
  CASE WHEN p.role_name='dispatcher' THEN (r.status='assigned') END AS assigned,
  CASE WHEN p.role_name='reviewer' THEN r.revision END AS revision
FROM rr.identity p
JOIN rr.scope s ON (s.tenant,s.actor,s.role_name)=(p.tenant,p.actor,p.role_name) AND s.active
JOIN public.review_items r ON (r.business_id,r.review_id,r.revision)=(s.tenant,s.review_id,s.review_revision)
LEFT JOIN public.appointments a ON (a.business_id,a.id)=(r.business_id,r.appointment_id)
LEFT JOIN public.callback_requests c ON (c.business_id,c.id)=(r.business_id,r.callback_id)
WHERE p.tenant=current_setting('ava.business',true)
  AND r.resolution IS NULL
  AND ((r.kind='viewing' AND a.status IN ('pending_approval','approved'))
    OR (r.kind='callback' AND c.status='pending_review')
    OR r.kind='manual_review')
  AND (
    (p.role_name='reviewer' AND r.status='assigned' AND r.assignee=p.actor AND r.held_at IS NULL)
    OR (p.role_name IN ('triage','dispatcher') AND r.status='open' AND r.assignee IS NULL)
    OR (p.role_name='dispatcher' AND r.status='assigned' AND r.assignee IS NOT NULL)
  );
ALTER VIEW rr.visible OWNER TO ava_runtime;
GRANT SELECT ON rr.context,rr.visible TO rr_reader;
COMMIT;
