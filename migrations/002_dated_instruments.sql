BEGIN;
CREATE TABLE IF NOT EXISTS lexgraph.amendment_instrument (
 id text PRIMARY KEY,
 kind text NOT NULL CHECK(kind='enacted-amendment'),
 assent_on date NOT NULL, effective_on date NOT NULL,
 published_on date, sunset_exclusive date,
 review_id text NOT NULL REFERENCES lexgraph.human_review,
 attributes jsonb NOT NULL,
 CHECK(sunset_exclusive IS NULL OR sunset_exclusive>effective_on)
);
CREATE TABLE IF NOT EXISTS lexgraph.amends (
 operation_id text REFERENCES lexgraph.amendment_operation,
 target_node text REFERENCES lexgraph.node,
 instrument_id text REFERENCES lexgraph.amendment_instrument,
 effective_on date NOT NULL,
 PRIMARY KEY(operation_id,target_node)
);
CREATE OR REPLACE FUNCTION lexgraph.check_amends() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NOT EXISTS (SELECT 1 FROM lexgraph.amendment_instrument i JOIN lexgraph.amendment_operation o ON o.instrument=i.id WHERE o.id=NEW.operation_id AND i.id=NEW.instrument_id AND i.effective_on=NEW.effective_on) THEN RAISE EXCEPTION 'AMENDS requires its dated enacted instrument'; END IF;
 RETURN NULL;
END $$;
DO $$
BEGIN
 IF NOT EXISTS (SELECT 1 FROM pg_trigger WHERE tgname='dated_amends' AND tgrelid='lexgraph.amends'::regclass) THEN
  CREATE CONSTRAINT TRIGGER dated_amends AFTER INSERT ON lexgraph.amends DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION lexgraph.check_amends();
  CREATE TRIGGER immutable_amends BEFORE UPDATE ON lexgraph.amends FOR EACH ROW EXECUTE FUNCTION lexgraph.reject_update();
  CREATE TRIGGER immutable_instrument BEFORE UPDATE ON lexgraph.amendment_instrument FOR EACH ROW EXECUTE FUNCTION lexgraph.reject_update();
 END IF;
END $$;
-- Split the extension from the initial ingest function to keep migrations explicit.
CREATE OR REPLACE FUNCTION lexgraph.ingest_dated_instruments(b jsonb) RETURNS void LANGUAGE plpgsql AS $$
DECLARE r jsonb; target text;
BEGIN
 FOR r IN SELECT value FROM jsonb_array_elements(b->'instruments') LOOP
  IF EXISTS(SELECT 1 FROM lexgraph.amendment_instrument WHERE id=r->>'id' AND attributes<>r) THEN RAISE EXCEPTION 'Instrument identity/content collision'; END IF;
  INSERT INTO lexgraph.amendment_instrument VALUES(r->>'id',r->>'kind',(r->>'assent_on')::date,(r->>'effective_on')::date,(r->>'published_on')::date,(r->>'sunset_exclusive')::date,r->>'review_id',r) ON CONFLICT DO NOTHING;
 END LOOP;
 FOR r IN SELECT value FROM jsonb_array_elements(b->'operations') LOOP
  FOR target IN SELECT jsonb_array_elements_text(r->'target_nodes') LOOP
   INSERT INTO lexgraph.amends VALUES(r->>'id',target,r->>'instrument',(r->>'effective_on')::date) ON CONFLICT DO NOTHING;
  END LOOP;
 END LOOP;
END $$;
COMMIT;
