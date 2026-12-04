"""PostgreSQL is authoritative: committed reservation before reading holdout.

Locks deliberately match TestService's hashtext(family_id) advisory transaction
lock. No open transaction spans computation. A missing completion is reserved,
not permission to retry. No fallback to disk on a configured database failure.
"""
from copy import deepcopy

import psycopg
from psycopg.types.json import Jsonb


class HoldoutLedger:
    def __init__(self, url):
        self.url = url

    @staticmethod
    def _get(conn, family):
        row = conn.execute(
            'select h.id, h.result, r.result from holdout_looks h '
            'left join holdout_results r on r.holdout_id=h.id '
            'where h.family_id=%s order by h.seq limit 1', (family,)).fetchone()
        return HoldoutLedger._receipt(row, family)

    @staticmethod
    def _receipt(row, family):
        if row is None:
            return None
        # Existing legacy reservations without a snapshot still close the family.
        result = row[2] or row[1] or {'state': 'reserved', 'family_id': family,
                                    'reason': 'Existing holdout access; no frozen receipt available.'}
        return {**result, 'reservation_id': row[0], 'accounting': 'postgres-append-only'}

    def get(self, family):
        with psycopg.connect(self.url) as conn:
            return self._get(conn, family)

    def get_many(self, families):
        """Read the first reservation for each requested family in one snapshot."""
        if not families:
            return {}
        with psycopg.connect(self.url) as conn:
            rows = conn.execute(
                'select distinct on (h.family_id) h.family_id, h.id, h.result, r.result '
                'from holdout_looks h left join holdout_results r on r.holdout_id=h.id '
                'where h.family_id = any(%s) order by h.family_id, h.seq',
                (list(families),)).fetchall()
        return {row[0]: self._receipt(row[1:], row[0]) for row in rows}

    def reserve(self, receipt, counter_run_id):
        with psycopg.connect(self.url) as conn:
            conn.execute('select pg_advisory_xact_lock(hashtext(%s))', (receipt['family_id'],))
            old = self._get(conn, receipt['family_id'])
            if old is not None:
                return old, False
            row = conn.execute('select family_id, case_id from runs where run_id=%s', (counter_run_id,)).fetchone()
            if row is None or row != (receipt['family_id'], receipt['frozen_claim']['case_id']):
                raise ValueError('Recorded statistical run does not match frozen family and case.')
            snapshot = deepcopy(receipt)
            snapshot.update(state='reserved', per_candidate=[], counter_run_id=counter_run_id)
            snapshot['research_looks_at_open'] = conn.execute(
                'select coalesce(max(family_seq),0) from tests where family_id=%s', (receipt['family_id'],)).fetchone()[0]
            conn.execute('insert into holdout_looks (family_id,run_id,claim_hash,seq,result) values (%s,%s,%s,1,%s)',
                         (receipt['family_id'], counter_run_id, receipt['claim_hash'], Jsonb(snapshot)))
            saved = self._get(conn, receipt['family_id'])
        # Context exit commits; no caller can read reserved rows before this.
        return saved, True

    def complete(self, receipt):
        with psycopg.connect(self.url) as conn:
            conn.execute('select pg_advisory_xact_lock(hashtext(%s))', (receipt['family_id'],))
            original = self._get(conn, receipt['family_id'])
            if original is None:
                raise ValueError('No committed holdout reservation.')
            # Preserve all reservation provenance, including revisions, opening
            # time and the research count. Only state/results may evolve.
            immutable = set(original) - {'state', 'per_candidate'}
            if any(receipt.get(k) != original.get(k) for k in immutable):
                raise ValueError('Completion cannot change the frozen evaluation contract.')
            if original['state'] != 'reserved':
                return original
            if receipt['state'] not in ('completed', 'failed'):
                raise ValueError('Invalid terminal validation state.')
            conn.execute('insert into holdout_results (holdout_id,result) values (%s,%s)',
                         (original['reservation_id'], Jsonb(receipt)))
            saved = self._get(conn, receipt['family_id'])
        return saved
