"""Deterministic gold-unit recall and safety metrics; no model judging."""
from eval.harness.core import valid_at


def score(case, result, registry, *, graph=False):
    ids = result.get('evidence_ids', [])
    required = set(case['required_evidence'] + case.get('gold_relations', []))
    failed = result.get('status') == 'error'
    retrieved = set(ids) if not failed else set()
    valid = sum(i in registry and valid_at(registry[i],case['as_of']) for i in ids)
    closure = True
    if graph:
        for identity in ids:
            row = registry.get(identity,{})
            if row.get('kind') == 'relation':
                support = {row['version_id']}
                if row['scope'].get('evidence_version_id'): support.add(row['scope']['evidence_version_id'])
                closure = closure and support <= retrieved
    return {'id':case['id'],'stratum':case['primary_type'],'failed':failed,
            'recall_numerator':len(required & retrieved),'recall_denominator':len(required),
            'all_required_numerator':int(bool(required) and required <= retrieved),'all_required_denominator':int(bool(required)),
            'date_valid_numerator':valid,'date_valid_denominator':len(ids),'evidence_count':len(ids),
            'unique':len(ids)==len(retrieved) if not failed else not ids,
            'closed_relations':closure,
            'required_unknown_numerator':int(not failed and not ids and result.get('status')=='unknown') if case.get('requires_abstention') else 0,
            'required_unknown_denominator':int(bool(case.get('requires_abstention')))}


def aggregate(rows):
    result = {'attempted':len(rows),'failures':sum(r['failed'] for r in rows),'max_evidence_units':max((r['evidence_count'] for r in rows),default=0),
              'unique_ids':all(r['unique'] for r in rows),'closed_relations':all(r['closed_relations'] for r in rows)}
    for name, prefix in [('gold_unit_recall','recall'),('all_required_recall','all_required'),('date_validity','date_valid'),('required_unknown','required_unknown')]:
        n=sum(r[prefix+'_numerator'] for r in rows);d=sum(r[prefix+'_denominator'] for r in rows)
        result[name]={'numerator':n,'denominator':d,'value':n/d if d else None,'reason':None if d else 'zero-denominator/not-applicable'}
    return result
