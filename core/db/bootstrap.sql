-- Run as the local cluster administrator against postgres. No password literals in source.
\set ON_ERROR_STOP on
\getenv api_pass AVA_DB_PASSWORD
\getenv n8n_pass N8N_DB_PASSWORD
SELECT 'CREATE ROLE ava_runtime LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS PASSWORD ' || quote_literal(:'api_pass')
 WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname='ava_runtime') \gexec
SELECT 'CREATE ROLE ava_n8n LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS PASSWORD ' || quote_literal(:'n8n_pass')
 WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname='ava_n8n') \gexec
SELECT 'CREATE DATABASE ava_core' WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname='ava_core') \gexec
SELECT 'CREATE DATABASE ava_automation OWNER ava_n8n' WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname='ava_automation') \gexec
REVOKE ALL ON DATABASE ava_core, ava_automation FROM PUBLIC;
GRANT CONNECT ON DATABASE ava_core TO ava_runtime;
GRANT CONNECT ON DATABASE ava_automation TO ava_n8n;
