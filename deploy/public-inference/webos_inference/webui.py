"""Owner-scoped conversation projection. No billing writes or current-price estimates."""


def conversation(store, key, thread, delete=False):
    with store.transaction() as db:
        scope = (key['owner'], key['id'], thread)
        if delete:
            store.lock_account(db, key['owner'])
            db.execute(
                """UPDATE request SET messages=NULL,response=NULL
                          WHERE owner=%s AND key_id=%s AND codex_thread=%s""",
                scope,
            )
            return {}
        rows = db.execute(
            """SELECT r.id::text, r.codex_turn::text AS turn,
             r.status, r.model, coalesce(o.worker_group,r.worker_group) AS worker,
             o.settled_at IS NULL AS pending, o.tariff, r.cc,
             m.resident,m.host_ram,m.local_disk,m.evaluated,m.accepted,
             0 AS resident_rate, t.ram AS host_ram_rate,
             t.disk AS local_disk_rate,t.fresh+t.input_premium AS evaluated_rate,
             t.accepted+t.output_premium AS accepted_rate
             FROM request r JOIN meter_order o ON o.request_id=r.id
             LEFT JOIN meter m ON m.request_id=r.id
             LEFT JOIN token_rate t ON t.tariff=o.tariff AND t.worker_group=o.worker_group
             WHERE r.owner=%s AND r.key_id=%s AND r.codex_thread=%s
             ORDER BY r.started_at,r.id""",
            scope,
        ).fetchall()
        turns = {}
        for row in rows:
            turn = row.pop('turn')
            item = turns.setdefault(turn, dict(turn=turn, requests=[], transfers=[], cc=0, pending=False))
            item['requests'].append(row)
            if row['pending']:
                item['pending'] = True
            else:
                item['cc'] += row['cc']
        if db.execute("SELECT to_regclass('webos_inference.checkpoint_route') AS route").fetchone()['route']:
            for move in db.execute(
                """SELECT m.job::text,r.turn::text,m.payload_bytes,m.status,
                    m.source_host,m.target_host,CASE WHEN m.status='posted' THEN m.cc ELSE 0 END AS cc
                    FROM checkpoint_move m JOIN checkpoint_route r USING(job)
                    WHERE m.owner=%s AND r.thread=%s ORDER BY m.started_at""",
                (key['owner'], thread),
            ):
                item = turns.get(move.pop('turn'))
                if item:
                    item['transfers'].append(move)
                    item['cc'] += move['cc']
                    item['pending'] |= move['status'] == 'held'
        return {'turns': list(turns.values())}
