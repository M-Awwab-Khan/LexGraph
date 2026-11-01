"""JSON CLI for the deterministic graph library."""
import argparse
import json
import sys
from .query import GraphAPI, node_identity
from .store import GraphSnapshot, PostgresGraphStore, canonical_day


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('query', choices=('get_article', 'amendment_history', 'cross_refs', 'exemptions', 'children'))
    parser.add_argument('node_id')
    parser.add_argument('--as-of')
    parser.add_argument('--store', choices=('postgres', 'bundle'), default='postgres')
    parser.add_argument('--database', default='lexgraph_pk_v2')
    parser.add_argument('--container', default='lexgraph-pk-db')
    parser.add_argument('--exact-node', action='store_true', help='Exclude descendant history/references')
    parser.add_argument('--recursive', action='store_true', help='List descendant children')
    parser.add_argument('--max-depth', type=int)
    args = parser.parse_args()
    try:
        node_identity(args.node_id)
        if args.as_of is not None: canonical_day(args.as_of)
        if args.max_depth is not None and args.query != 'children':
            raise ValueError('--max-depth applies to children only')
        if args.exact_node and args.query not in ('amendment_history', 'cross_refs'):
            raise ValueError('--exact-node applies to history/references only')
        if args.recursive and args.query != 'children': raise ValueError('--recursive applies to children only')
        snapshot = GraphSnapshot.accepted()
        if args.store == 'postgres': snapshot = PostgresGraphStore.snapshot(snapshot, database=args.database, container=args.container)
        api = GraphAPI(snapshot)
        kwargs = {'include_descendants': not args.exact_node} if args.query in ('amendment_history', 'cross_refs') else {'recursive': args.recursive, 'max_depth': 8 if args.max_depth is None else args.max_depth} if args.query == 'children' else {}
        print(json.dumps(getattr(api, args.query)(args.node_id, args.as_of, **kwargs), sort_keys=True, ensure_ascii=False))
    except (ValueError, KeyError, OSError, RuntimeError) as exc:
        # Do not leak source passages, credentials or provider/database error bodies.
        print(json.dumps({'status': 'error', 'error_type': type(exc).__name__, 'reason': str(exc) if isinstance(exc, ValueError) else 'Graph store unavailable or invalid'}))
        return 1
    return 0


if __name__ == '__main__': sys.exit(main())
