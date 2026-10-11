BEGIN;
CREATE TABLE IF NOT EXISTS lexgraph.change_event (
 id text PRIMARY KEY, version_id text NOT NULL UNIQUE REFERENCES lexgraph.text_version,
 boundary_on date NOT NULL,
 kind text NOT NULL CHECK(kind IN ('coverage-baseline','amendment','expiry')),
 instrument_id text REFERENCES lexgraph.amendment_instrument,
 review_id text NOT NULL REFERENCES lexgraph.human_review,
 attributes jsonb NOT NULL,
 CHECK((kind='coverage-baseline')=(instrument_id IS NULL))
);
CREATE OR REPLACE FUNCTION lexgraph.check_change_event() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE v lexgraph.text_version; i lexgraph.amendment_instrument;
BEGIN
 SELECT * INTO v FROM lexgraph.text_version WHERE id=NEW.version_id;
 IF NOT v.verified OR v.covered_from<>NEW.boundary_on OR v.review_id<>NEW.review_id THEN RAISE EXCEPTION 'Change event differs from reviewed version'; END IF;
 IF NEW.kind='coverage-baseline' THEN
  IF v.supersedes_id IS NOT NULL THEN RAISE EXCEPTION 'Non-earliest baseline'; END IF;
 ELSE
  SELECT * INTO i FROM lexgraph.amendment_instrument WHERE id=NEW.instrument_id;
  IF (NEW.kind='amendment' AND i.effective_on IS DISTINCT FROM NEW.boundary_on) OR (NEW.kind='expiry' AND i.sunset_exclusive IS DISTINCT FROM NEW.boundary_on) THEN RAISE EXCEPTION 'Change event date is not sourced by instrument'; END IF;
 END IF;
 RETURN NULL;
END $$;
DO $$ BEGIN
 IF NOT EXISTS (SELECT 1 FROM pg_trigger WHERE tgname='change_event_invariant' AND tgrelid='lexgraph.change_event'::regclass) THEN
  CREATE CONSTRAINT TRIGGER change_event_invariant AFTER INSERT ON lexgraph.change_event DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION lexgraph.check_change_event();
  CREATE TRIGGER immutable_change_event BEFORE UPDATE ON lexgraph.change_event FOR EACH ROW EXECUTE FUNCTION lexgraph.reject_update();
 END IF;
END $$;
CREATE OR REPLACE FUNCTION lexgraph.ingest_change_events(b jsonb) RETURNS void LANGUAGE plpgsql AS $$
DECLARE r jsonb;
BEGIN
 FOR r IN SELECT value FROM jsonb_array_elements(b->'change_events') LOOP
  IF EXISTS (SELECT 1 FROM lexgraph.change_event WHERE id=r->>'id' AND attributes<>r) THEN RAISE EXCEPTION 'Change event identity/content collision'; END IF;
  INSERT INTO lexgraph.change_event VALUES(r->>'id',r->>'version_id',(r->>'on')::date,r->>'kind',r->>'instrument',r->>'review_id',r) ON CONFLICT DO NOTHING;
 END LOOP;
 IF EXISTS(SELECT 1 FROM lexgraph.text_version v WHERE v.verified AND NOT EXISTS(SELECT 1 FROM lexgraph.change_event e WHERE e.version_id=v.id)) THEN RAISE EXCEPTION 'Reviewed version missing dated change event'; END IF;
END $$;
CREATE OR REPLACE FUNCTION lexgraph.require_version_event() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.verified AND NOT EXISTS(SELECT 1 FROM lexgraph.change_event WHERE version_id=NEW.id) THEN RAISE EXCEPTION 'Reviewed version missing dated change event'; END IF;
 RETURN NULL;
END $$;
DO $$ BEGIN
 IF NOT EXISTS(SELECT 1 FROM pg_trigger WHERE tgname='version_requires_event' AND tgrelid='lexgraph.text_version'::regclass) THEN
  CREATE CONSTRAINT TRIGGER version_requires_event AFTER INSERT ON lexgraph.text_version DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION lexgraph.require_version_event();
 END IF;
END $$;
COMMIT;
