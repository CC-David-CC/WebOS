"""Read-only incident overview. Permissions come from each sending domain."""
from uuid import UUID


def overview(db, subject, agency):
    agency=UUID(str(agency))
    seat=db.execute("""SELECT s.role,s.actor FROM police.staff_account a JOIN police.seat s USING(exercise,actor)
        JOIN police.duty_shift d USING(exercise,actor) WHERE a.exercise=%s AND a.subject=%s AND d.ended IS NULL""",
        (agency,subject)).fetchone()
    custody_installed=db.execute("SELECT to_regclass('custody.referral') IS NOT NULL AS present").fetchone()["present"]
    facility_access=custody_installed and db.execute("""SELECT 1 FROM custody.facility_staff
        WHERE agency=%s AND subject=%s LIMIT 1""",(agency,subject)).fetchone()
    if not seat and not facility_access:
        raise PermissionError("Open an authorized on-duty desk or facility desk for this agency.")
    rows=[]
    def add(incident,domain,what,who,action,at):
        rows.append(dict(incident=incident,domain=domain,what=what,who=who,action=action,at=at))
    if seat and seat["role"]=="dispatcher":
        for intake in db.execute("""SELECT i.id,i.title,i.state,i.call,i.submitted_at,r.reviewed_at,r.disposition
            FROM police.intake i LEFT JOIN police.intake_review r ON (r.exercise,r.intake)=(i.exercise,i.id)
            WHERE i.exercise=%s""",(agency,)).fetchall():
            pending=intake["state"]=="received"
            add(intake["call"],"Intake",intake["title"]+" · "+intake["state"],"Dispatch",
                "Review resident or producer intake" if pending else intake["disposition"] or intake["state"],
                intake["reviewed_at"] or intake["submitted_at"])
    if seat and seat["role"] in ("dispatcher","officer"):
        calls=db.execute("""SELECT c.id,c.title,r.actor,r.on_duty,r.accepted_at,
            recent.at,recent.kind,recent.detail,closed.detail AS disposition,note.detail AS note,
            (SELECT string_agg(a.unit||' · '||a.state,', ' ORDER BY a.unit) FROM police.assignment a
             WHERE (a.exercise,a.call)=(c.exercise,c.id) AND a.state<>'Cleared') AS active
            FROM police.call c JOIN police.incident_responsibility r USING(exercise,id)
            LEFT JOIN LATERAL(SELECT at,kind,detail FROM police.event e WHERE (e.exercise,e.call)=(c.exercise,c.id)
                ORDER BY e.id DESC LIMIT 1) recent ON true
            LEFT JOIN LATERAL(SELECT detail FROM police.event e WHERE (e.exercise,e.call)=(c.exercise,c.id)
                AND e.kind='Handoff' ORDER BY e.id DESC LIMIT 1) note ON true
            LEFT JOIN LATERAL(SELECT detail FROM police.event e WHERE (e.exercise,e.call)=(c.exercise,c.id)
                AND e.kind='Closed' ORDER BY e.id DESC LIMIT 1) closed ON true
            WHERE c.exercise=%s AND (%s='dispatcher' OR EXISTS(SELECT FROM police.assignment a
                JOIN police.unit u ON (u.exercise,u.name)=(a.exercise,a.unit) WHERE (a.exercise,a.call)=(c.exercise,c.id)
                AND u.officer=%s) OR EXISTS(SELECT FROM police.event e WHERE (e.exercise,e.call)=(c.exercise,c.id)
                AND e.kind='Field initiated' AND e.actor=%s))""",(agency,seat["role"],seat["actor"],seat["actor"])).fetchall()
        for c in calls:
            owner=c["actor"] or "Dispatch queue"
            what=" · ".join(filter(None,(c["title"],c["kind"],c["detail"])))
            at=c["at"]
            if c["accepted_at"] and (at is None or c["accepted_at"]>at):
                what=c["title"]+" · Dispatch coverage accepted by "+owner
                at=c["accepted_at"]
            action=c["note"] or ("Check unit status · "+c["active"] if c["active"] else "Assign a unit or record a disposition")
            add(c["id"],"Dispatch",what,
                "Closed" if c["disposition"] else owner+(" · off duty" if c["actor"] and not c["on_duty"] else ""),
                "Closed · "+c["disposition"] if c["disposition"] else action,at)
    if seat and seat["role"] in ("supervisor","officer","clerk"):
        reports=db.execute("""SELECT r.id,r.call,r.officer,v.kind,v.at,v.number FROM police.report r
            JOIN LATERAL (SELECT kind,at,number FROM police.revision WHERE exercise=r.exercise AND report=r.id
                ORDER BY number DESC LIMIT 1) v ON true
            WHERE r.exercise=%s AND (%s<>'officer' OR EXISTS(SELECT FROM police.officer_case_access a
                WHERE (a.exercise,a.report,a.actor)=(r.exercise,r.id,%s)))""",(agency,seat["role"],seat["actor"])).fetchall()
        for r in reports:
            tasks={"Draft":(r["officer"],"Complete and submit report"),"Returned":(r["officer"],"Correct and resubmit report"),
                   "Submitted":("Records supervisor","Review submitted report")}
            who,action=tasks.get(r["kind"],("Records","Review complete"))
            add(r["call"],"Records","Report "+str(r["id"])+" · "+r["kind"]+" · revision "+str(r["number"]),who,action,r["at"])
        ids=[r["id"] for r in reports]
        for t in db.execute("""SELECT r.call,f.assigned_to,f.instruction,f.assigned_at FROM police.case_followup f
            JOIN police.report r ON (r.exercise,r.id)=(f.exercise,f.report)
            LEFT JOIN police.case_followup_result v ON (v.exercise,v.report,v.id)=(f.exercise,f.report,f.id)
            WHERE f.exercise=%s AND f.report=ANY(%s::int[]) AND v.id IS NULL""",
            (agency,ids)).fetchall():
            add(t["call"],"Records","Follow-up assigned",t["assigned_to"],t["instruction"],t["assigned_at"])
        for notice in db.execute("""SELECT r.call,r.id,i.intake,v.at AS approved_at,
                draft.at AS drafted,draft.actor,draft.published FROM police.case_resident i
            JOIN police.report r ON (r.exercise,r.id)=(i.exercise,i.report)
            JOIN LATERAL (SELECT at FROM police.revision WHERE exercise=r.exercise AND report=r.id
                AND kind='Approved' ORDER BY number DESC LIMIT 1) v ON true
            LEFT JOIN LATERAL (SELECT d.at,d.actor,re.at AS published FROM police.release_draft d
                LEFT JOIN police.release_recipient l ON (l.exercise,l.report,l.draft)=(d.exercise,d.report,d.id)
                LEFT JOIN police.release re ON (re.exercise,re.report,re.id)=(l.exercise,l.report,l.release)
                WHERE (d.exercise,d.report,d.intake)=(i.exercise,i.report,i.intake)
                ORDER BY d.at DESC LIMIT 1) draft ON true
            WHERE i.exercise=%s AND i.report=ANY(%s::int[])""",(agency,ids)).fetchall():
            published=notice["published"]
            add(notice["call"],"Resident outcome","Published reviewed outcome" if published else
                "Release prepared" if notice["drafted"] else "Report approved",notice["actor"] or "Records clerk",
                "Available through the private receipt" if published else "Review and publish release" if notice["drafted"]
                else "Prepare reviewed resident outcome",published or notice["drafted"] or notice["approved_at"])
        for v in db.execute("""SELECT l.incident,l.consulted_at,l.officer,c.received_at,c.report FROM vehicle_registry.case_lookup_event l
            LEFT JOIN police.case_vehicle_lookup c ON (c.exercise,c.event_id)=(l.agency,l.event_id)
            WHERE l.agency=%s AND ((%s='officer' AND l.officer=%s) OR EXISTS (
                SELECT FROM police.report r WHERE r.exercise=l.agency AND r.call=l.incident AND r.id=ANY(%s::int[])))""",
            (agency,seat["role"],subject,ids)).fetchall():
            delivered=v["received_at"] is not None
            add(v["incident"],"Vehicle Registry","Lookup received by Records" if delivered else "Incident lookup recorded",
                "Records","Delivered to report "+str(v["report"]) if delivered else "Awaiting linked report and Records receipt",
                v["received_at"] or v["consulted_at"])
    if custody_installed and (facility_access or seat and seat["role"]=="officer"):
        from custody_management import state
        visible=state(db,agency,subject)
        sites={f["id"]:f["name"] for f in visible["facilities"]}
        for e in visible["episodes"]:
            responsible=sites.get(e["responsible"]) or ("Released" if e["released_at"] else "Referring desk")
            add(e["incident"],"Custody",e["last_action"],responsible,e["outstanding"],e["last_at"])
    rows.sort(key=lambda row:(row["incident"] or 0,row["at"].isoformat() if row["at"] else ""),reverse=True)
    return {"rows":rows}
