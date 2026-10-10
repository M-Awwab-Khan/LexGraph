BEGIN;
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS btree_gist;
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE SCHEMA IF NOT EXISTS lexgraph;

CREATE TABLE IF NOT EXISTS lexgraph.source_snapshot (
 sha256 text PRIMARY KEY CHECK (sha256 ~ '^[0-9a-f]{64}$'),
 size_bytes bigint NOT NULL CHECK (size_bytes > 0)
);
CREATE TABLE IF NOT EXISTS lexgraph.source_acquisition (
 sha256 text NOT NULL REFERENCES lexgraph.source_snapshot,
 requested_url text NOT NULL, retrieved_at timestamptz NOT NULL,
 resolved_url text NOT NULL, http_status integer NOT NULL CHECK (http_status=200),
 content_type text,
 PRIMARY KEY(sha256, requested_url, retrieved_at)
);
CREATE TABLE IF NOT EXISTS lexgraph.human_review (
 id text PRIMARY KEY, reviewer text NOT NULL, recorded_at timestamptz NOT NULL,
 approval_document jsonb NOT NULL
);
CREATE TABLE IF NOT EXISTS lexgraph.node (
 id text PRIMARY KEY,
 kind text NOT NULL CHECK (kind IN ('Part','Chapter','Article','Clause','Schedule','SchedulePart','ScheduleSubpart','ScheduleSection','ScheduleEntry','Preamble','Annex')),
 label text NOT NULL,
 parent_id text REFERENCES lexgraph.node DEFERRABLE INITIALLY DEFERRED,
 attributes jsonb NOT NULL,
 CHECK(parent_id IS DISTINCT FROM id)
);
CREATE TABLE IF NOT EXISTS lexgraph.text_version (
 id text PRIMARY KEY,
 node_id text NOT NULL REFERENCES lexgraph.node,
 text_content text NOT NULL,
 text_sha256 text NOT NULL CHECK (text_sha256 ~ '^[0-9a-f]{64}$'),
 tier text NOT NULL CHECK (tier IN ('A','B','C','U')),
 state text NOT NULL,
 representation text NOT NULL,
 verified boolean NOT NULL,
 eval_eligible boolean NOT NULL,
 review_id text REFERENCES lexgraph.human_review,
 covered_from date, covered_until date,
 covered_range daterange GENERATED ALWAYS AS (CASE WHEN covered_from IS NULL THEN NULL ELSE daterange(covered_from,covered_until,'[)') END) STORED,
 supersedes_id text REFERENCES lexgraph.text_version DEFERRABLE INITIALLY DEFERRED,
 details jsonb NOT NULL,
 CHECK(text_sha256=encode(digest(text_content,'sha256'),'hex')),
 CHECK(NOT eval_eligible OR verified),
 CHECK(tier <> 'C' OR (NOT verified AND NOT eval_eligible)),
 CHECK((verified AND tier IN ('A','B') AND review_id IS NOT NULL AND covered_from IS NOT NULL AND covered_until IS NOT NULL AND covered_from < covered_until)
    OR (NOT verified AND review_id IS NULL AND covered_from IS NULL AND covered_until IS NULL)),
 CHECK(id IS DISTINCT FROM supersedes_id),
 EXCLUDE USING gist (node_id WITH =, covered_range WITH &&) WHERE (verified)
);
CREATE TABLE IF NOT EXISTS lexgraph.version_source (
 version_id text REFERENCES lexgraph.text_version,
 sha256 text REFERENCES lexgraph.source_snapshot,
 url text NOT NULL, locator text NOT NULL CHECK(length(locator)>0),
 PRIMARY KEY(version_id,sha256,url,locator)
);
CREATE TABLE IF NOT EXISTS lexgraph.amendment_operation (
 id text PRIMARY KEY, instrument text NOT NULL, section text NOT NULL,
 amending_text text NOT NULL CHECK(length(amending_text)>0),
 attributes jsonb NOT NULL
);
CREATE TABLE IF NOT EXISTS lexgraph.temporal_relation (
 id text PRIMARY KEY,
 kind text NOT NULL CHECK(kind IN ('EXEMPTS','REFERS_TO')),
 from_node text NOT NULL REFERENCES lexgraph.node,
 to_node text NOT NULL REFERENCES lexgraph.node,
 version_id text NOT NULL REFERENCES lexgraph.text_version,
 covered_from date NOT NULL, covered_until date NOT NULL,
 verified boolean NOT NULL, review_id text NOT NULL REFERENCES lexgraph.human_review,
 tier text NOT NULL CHECK(tier IN ('A','B')),
 scope jsonb NOT NULL, sources jsonb NOT NULL,
 CHECK(covered_from < covered_until),
 CHECK(kind <> 'EXEMPTS' OR (to_node='article/8' AND scope->'target_clauses'='["1","2"]'::jsonb))
);
CREATE TABLE IF NOT EXISTS lexgraph.ingestion_run (
 bundle_sha256 text PRIMARY KEY CHECK(bundle_sha256 ~ '^[0-9a-f]{64}$'),
 pipeline_version text NOT NULL, manifest jsonb NOT NULL,
 loaded_at timestamptz NOT NULL DEFAULT now()
);

CREATE OR REPLACE FUNCTION lexgraph.reject_update() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW IS DISTINCT FROM OLD THEN RAISE EXCEPTION 'Immutable ingestion record cannot be edited'; END IF;
 RETURN NEW;
END $$;
DO $$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['source_snapshot','source_acquisition','human_review','node','text_version','version_source','amendment_operation','temporal_relation','ingestion_run'] LOOP
  IF NOT EXISTS (SELECT 1 FROM pg_trigger WHERE tgname='immutable_'||t AND tgrelid=('lexgraph.'||t)::regclass) THEN
   EXECUTE format('CREATE TRIGGER %I BEFORE UPDATE ON lexgraph.%I FOR EACH ROW EXECUTE FUNCTION lexgraph.reject_update()', 'immutable_'||t,t);
  END IF;
 END LOOP;
END $$;

CREATE OR REPLACE FUNCTION lexgraph.check_hierarchy() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE has_cycle boolean;
BEGIN
 WITH RECURSIVE chain AS (
  SELECT id,parent_id,ARRAY[id] AS path,false AS cycle FROM lexgraph.node WHERE id=NEW.id
  UNION ALL
  SELECT n.id,n.parent_id,c.path||n.id,n.id=ANY(c.path) FROM chain c JOIN lexgraph.node n ON n.id=c.parent_id WHERE NOT c.cycle
 ) SELECT coalesce(bool_or(cycle),false) INTO has_cycle FROM chain;
 IF has_cycle THEN RAISE EXCEPTION 'Hierarchy cycle'; END IF;
 RETURN NULL;
END $$;

CREATE OR REPLACE FUNCTION lexgraph.check_version() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE prior lexgraph.text_version; following lexgraph.text_version; has_cycle boolean;
BEGIN
 IF NOT EXISTS (SELECT 1 FROM lexgraph.version_source WHERE version_id=NEW.id) THEN RAISE EXCEPTION 'Version has no provenance'; END IF;
 IF EXISTS (SELECT 1 FROM lexgraph.version_source vs WHERE vs.version_id=NEW.id AND NOT EXISTS (
  SELECT 1 FROM lexgraph.source_acquisition a WHERE a.sha256=vs.sha256 AND a.requested_url=vs.url
 )) THEN RAISE EXCEPTION 'Version source URL/hash mismatch'; END IF;
 IF NEW.supersedes_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM lexgraph.text_version WHERE id=NEW.supersedes_id AND node_id=NEW.node_id) THEN RAISE EXCEPTION 'Predecessor belongs to another provision'; END IF;
 WITH RECURSIVE chain AS (
  SELECT id,supersedes_id,ARRAY[id] AS path,false AS cycle FROM lexgraph.text_version WHERE id=NEW.id
  UNION ALL SELECT v.id,v.supersedes_id,c.path||v.id,v.id=ANY(c.path) FROM chain c JOIN lexgraph.text_version v ON v.id=c.supersedes_id WHERE NOT c.cycle
 ) SELECT coalesce(bool_or(cycle),false) INTO has_cycle FROM chain;
 IF has_cycle THEN RAISE EXCEPTION 'Version cycle'; END IF;
 IF NEW.verified THEN
  SELECT * INTO prior FROM lexgraph.text_version WHERE verified AND node_id=NEW.node_id AND covered_from<NEW.covered_from ORDER BY covered_from DESC LIMIT 1;
  IF NEW.supersedes_id IS DISTINCT FROM prior.id THEN RAISE EXCEPTION 'Missing chronological predecessor'; END IF;
  SELECT * INTO following FROM lexgraph.text_version WHERE verified AND node_id=NEW.node_id AND covered_from>NEW.covered_from ORDER BY covered_from LIMIT 1;
  IF following.id IS NOT NULL AND following.supersedes_id IS DISTINCT FROM NEW.id THEN RAISE EXCEPTION 'Following version has incorrect predecessor'; END IF;
 END IF;
 RETURN NULL;
END $$;

CREATE OR REPLACE FUNCTION lexgraph.check_relation() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE evidence lexgraph.text_version;
BEGIN
 SELECT * INTO evidence FROM lexgraph.text_version WHERE id=NEW.version_id;
 IF NOT evidence.verified OR evidence.review_id<>NEW.review_id OR evidence.tier<>NEW.tier OR evidence.covered_from<>NEW.covered_from OR evidence.covered_until<>NEW.covered_until THEN RAISE EXCEPTION 'Relation evidence/coverage mismatch'; END IF;
 IF NEW.kind='EXEMPTS' AND evidence.node_id<>NEW.from_node THEN RAISE EXCEPTION 'Exemption source mismatch'; END IF;
 IF NEW.scope ? 'evidence_version_id' AND NOT EXISTS (SELECT 1 FROM lexgraph.text_version WHERE id=NEW.scope->>'evidence_version_id' AND verified AND node_id=NEW.from_node AND covered_from=NEW.covered_from AND covered_until=NEW.covered_until) THEN RAISE EXCEPTION 'Proviso evidence mismatch'; END IF;
 RETURN NULL;
END $$;
DO $$
BEGIN
 IF NOT EXISTS (SELECT 1 FROM pg_trigger WHERE tgname='hierarchy_invariant' AND tgrelid='lexgraph.node'::regclass) THEN
  CREATE CONSTRAINT TRIGGER hierarchy_invariant AFTER INSERT ON lexgraph.node DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION lexgraph.check_hierarchy();
  CREATE CONSTRAINT TRIGGER version_invariant AFTER INSERT ON lexgraph.text_version DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION lexgraph.check_version();
  CREATE CONSTRAINT TRIGGER relation_invariant AFTER INSERT ON lexgraph.temporal_relation DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION lexgraph.check_relation();
 END IF;
END $$;

CREATE OR REPLACE FUNCTION lexgraph.ingest(b jsonb) RETURNS text LANGUAGE plpgsql AS $$
DECLARE r jsonb; p jsonb;
BEGIN
 IF EXISTS (SELECT 1 FROM lexgraph.ingestion_run WHERE bundle_sha256=b->>'bundle_sha256') THEN RETURN 'unchanged'; END IF;
 IF EXISTS (SELECT 1 FROM lexgraph.human_review WHERE id=b->'review'->>'review_id' AND approval_document<>b->'review') THEN RAISE EXCEPTION 'Existing review differs'; END IF;
 INSERT INTO lexgraph.human_review VALUES (b->'review'->>'review_id',b->'review'->>'reviewer',(b->'review'->>'recorded_at')::timestamptz,b->'review') ON CONFLICT DO NOTHING;
 FOR r IN SELECT value FROM jsonb_array_elements(b->'sources') LOOP
  INSERT INTO lexgraph.source_snapshot VALUES(r->>'sha256',(r->>'size_bytes')::bigint) ON CONFLICT DO NOTHING;
  INSERT INTO lexgraph.source_acquisition VALUES(r->>'sha256',r->>'requested_url',(r->>'retrieved_at')::timestamptz,r->>'resolved_url',(r->>'status')::int,r->>'content_type') ON CONFLICT DO NOTHING;
 END LOOP;
 FOR r IN SELECT value FROM jsonb_array_elements(b->'nodes') LOOP
  IF EXISTS (SELECT 1 FROM lexgraph.node WHERE id=r->>'id' AND attributes<>r) THEN RAISE EXCEPTION 'Node identity/content collision: %',r->>'id'; END IF;
  INSERT INTO lexgraph.node VALUES(r->>'id',r->>'kind',r->>'label',r->>'parent',r) ON CONFLICT DO NOTHING;
 END LOOP;
 FOR r IN SELECT value FROM jsonb_array_elements(b->'versions') LOOP
  IF EXISTS (SELECT 1 FROM lexgraph.text_version WHERE id=r->>'id' AND (text_sha256<>r->>'text_sha256' OR details<>r OR covered_from IS DISTINCT FROM (r->>'covered_from')::date OR covered_until IS DISTINCT FROM (r->>'covered_until')::date)) THEN RAISE EXCEPTION 'Version identity/content collision'; END IF;
  INSERT INTO lexgraph.text_version(id,node_id,text_content,text_sha256,tier,state,representation,verified,eval_eligible,review_id,covered_from,covered_until,supersedes_id,details)
   VALUES(r->>'id',r->>'node_id',r->>'text',r->>'text_sha256',r->>'tier',r->>'state',r->>'representation',(r->>'verified')::boolean,(r->>'eval_eligible')::boolean,r->>'review_id',(r->>'covered_from')::date,(r->>'covered_until')::date,r->>'supersedes',r) ON CONFLICT DO NOTHING;
  FOR p IN SELECT value FROM jsonb_array_elements(r->'sources') LOOP
   INSERT INTO lexgraph.version_source VALUES(r->>'id',p->>'snapshot_sha256',p->>'url',p->>'locator') ON CONFLICT DO NOTHING;
  END LOOP;
 END LOOP;
 FOR r IN SELECT value FROM jsonb_array_elements(b->'operations') LOOP
  IF EXISTS (SELECT 1 FROM lexgraph.amendment_operation WHERE id=r->>'id' AND attributes<>r) THEN RAISE EXCEPTION 'Operation identity/content collision'; END IF;
  INSERT INTO lexgraph.amendment_operation VALUES(r->>'id',r->>'instrument',r->>'section',r->>'amending_text',r) ON CONFLICT DO NOTHING;
 END LOOP;
 FOR r IN SELECT value FROM jsonb_array_elements(b->'relations') LOOP
  INSERT INTO lexgraph.temporal_relation VALUES(r->>'id',r->>'kind',r->>'from_node',r->>'to_node',r->>'version_id',(r->>'covered_from')::date,(r->>'covered_until')::date,(r->>'verified')::boolean,r->>'review_id',r->>'tier',r->'scope',r->'sources') ON CONFLICT DO NOTHING;
 END LOOP;
 INSERT INTO lexgraph.ingestion_run(bundle_sha256,pipeline_version,manifest) VALUES(b->>'bundle_sha256',b->>'pipeline_version',b-'versions'-'nodes'-'sources'-'operations'-'relations');
 RETURN 'loaded';
END $$;
COMMIT;
