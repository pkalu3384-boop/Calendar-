"""End-to-end automated tests for Calvora Calendar Booking SaaS inside MedAtlas-3D."""
import os
import tempfile
from datetime import date, timedelta

os.environ["MED_DATA_DIR"] = tempfile.mkdtemp()
os.environ["CALVORA_SEED_DEMO"] = "1"
os.environ.pop("GEMINI_API_KEY", None)

from fastapi.testclient import TestClient
from app import app


def next_monday(offset_weeks: int = 1) -> str:
    d = date.today() + timedelta(days=7 * offset_weeks)
    while d.weekday() != 0:
        d += timedelta(days=1)
    return d.isoformat()


def run_tests():
    # 1. Auth guard on /bookings
    anon = TestClient(app)
    assert anon.get("/bookings", follow_redirects=False).status_code in (302, 307)
    assert anon.get("/bookings/login").status_code == 200
    assert anon.get("/api/booking/auth/me").status_code == 401

    # 2. Seeded demo public page works without auth
    assert anon.get("/book", follow_redirects=False).status_code in (302, 307)
    assert anon.get("/book/northstar-studio").status_code == 200
    ws_info = anon.get("/api/booking/public/workspace/northstar-studio")
    assert ws_info.status_code == 200
    assert len(ws_info.json()["event_types"]) == 3
    assert ws_info.json()["team_selection"] is True

    # 3. Invalid login rejected
    assert anon.post("/api/booking/auth/login", json={"email": "admin@calvora.local", "password": "wrong"}).status_code == 401

    # 4. Demo admin login
    admin = TestClient(app)
    r = admin.post("/api/booking/auth/login", json={"email": "admin@calvora.local", "password": "CalvoraDemo123!"})
    assert r.status_code == 200, r.text
    assert admin.get("/bookings").status_code == 200
    me = admin.get("/api/booking/auth/me").json()
    assert me["role"] == "admin"
    assert me["workspace"]["plan"] == "basic"

    # 5. Dashboard KPIs & CSV export (enabled on Basic)
    dash = admin.get("/api/booking/dashboard").json()
    assert dash["kpis"]["total_bookings"] >= 6
    assert dash["kpis"]["customers"] >= 5
    csv_res = admin.get("/api/booking/appointments/export/csv")
    assert csv_res.status_code == 200
    assert "Code,Date,Start,End" in csv_res.text

    # 6. Double-booking prevention + adjacent slot allowed
    ev_id = admin.get("/api/booking/event-types").json()["event_types"][0]["id"]
    target_day = next_monday(1)
    a1 = admin.post("/api/booking/appointments", json={
        "event_type_id": ev_id,
        "date_str": target_day,
        "start_time": "10:00",
        "duration_min": 30,
        "customer_name": "Conflict Tester",
        "customer_email": "conflict@test.local",
    })
    assert a1.status_code == 200, a1.text
    a1_id = a1.json()["appointment"]["id"]

    # Overlapping start (10:15-10:45) MUST fail with 409
    dup = admin.post("/api/booking/appointments", json={
        "event_type_id": ev_id,
        "date_str": target_day,
        "start_time": "10:15",
        "duration_min": 30,
        "customer_name": "Overlap Guest",
        "customer_email": "overlap@test.local",
    })
    assert dup.status_code == 409, f"Expected 409, got {dup.status_code}: {dup.text}"

    # Adjacent back-to-back (10:30-11:00) MUST succeed
    adj = admin.post("/api/booking/appointments", json={
        "event_type_id": ev_id,
        "date_str": target_day,
        "start_time": "10:30",
        "duration_min": 30,
        "customer_name": "Next Guest",
        "customer_email": "next@test.local",
    })
    assert adj.status_code == 200, adj.text
    adj_id = adj.json()["appointment"]["id"]

    # Reschedule onto conflicting slot fails, open slot succeeds
    assert admin.post(f"/api/booking/appointments/{adj_id}/reschedule", json={"date_str": target_day, "start_time": "10:00"}).status_code == 409
    assert admin.post(f"/api/booking/appointments/{adj_id}/reschedule", json={"date_str": target_day, "start_time": "13:00"}).status_code == 200

    # ICS download
    ics = admin.get(f"/api/booking/appointments/{a1_id}/ics")
    assert ics.status_code == 200 and b"BEGIN:VCALENDAR" in ics.content

    # Edit & delete appointment
    assert admin.put(f"/api/booking/appointments/{a1_id}", json={"notes": "Updated note", "status": "completed"}).status_code == 200
    assert admin.delete(f"/api/booking/appointments/{adj_id}").status_code == 200

    # 7. Customer CRUD, search & booking history
    c_res = admin.post("/api/booking/customers", json={"name": "Zara Lane", "email": "zara@lane.io", "company": "Lane Studio", "tags": "VIP"})
    assert c_res.status_code == 200
    cid = c_res.json()["customer"]["id"]
    search = admin.get("/api/booking/customers?q=Zara").json()["customers"]
    assert any(x["id"] == cid for x in search)
    detail = admin.get(f"/api/booking/customers/{cid}").json()
    assert detail["customer"]["name"] == "Zara Lane"
    assert admin.put(f"/api/booking/customers/{cid}", json={"phone": "+1 555 222 3333"}).status_code == 200
    assert admin.delete(f"/api/booking/customers/{cid}").status_code == 200

    # 8. Public booking flow + slot exclusion + self-service reschedule & cancel
    pub_day = next_monday(2)
    pub_slots = anon.get(f"/api/booking/public/slots?workspace_slug=northstar-studio&event_type_id={ev_id}&date={pub_day}").json()["slots"]
    assert len(pub_slots) > 2
    chosen = pub_slots[0]["start"]
    booked = anon.post("/api/booking/public/book", json={
        "workspace_slug": "northstar-studio",
        "event_type_id": ev_id,
        "staff_id": "any",
        "date_str": pub_day,
        "start_time": chosen,
        "customer_name": "Public Guest",
        "customer_email": "guest@public.example",
        "notes": "Excited to chat!",
    })
    assert booked.status_code == 200, booked.text
    token = booked.json()["booking"]["manage_token"]

    # Manage page & ICS
    assert anon.get(f"/booking/manage/{token}").status_code == 200
    assert anon.get(f"/api/booking/public/manage/{token}").status_code == 200
    assert b"BEGIN:VCALENDAR" in anon.get(f"/api/booking/public/manage/{token}/ics").content

    # Self-service reschedule
    new_slot = pub_slots[-1]["start"]
    assert anon.post(f"/api/booking/public/manage/{token}/reschedule", json={"date_str": pub_day, "start_time": new_slot}).status_code == 200

    # Self-service cancel
    assert anon.post(f"/api/booking/public/manage/{token}/cancel").status_code == 200
    assert anon.get(f"/api/booking/public/manage/{token}").json()["booking"]["status"] == "cancelled"
    assert anon.post(f"/api/booking/public/manage/{token}/reschedule", json={"date_str": pub_day, "start_time": new_slot}).status_code == 400

    # 9. Staff RBAC restrictions
    staff = TestClient(app)
    assert staff.post("/api/booking/auth/login", json={"email": "alex@calvora.local", "password": "StaffDemo123!"}).status_code == 200
    assert staff.post("/api/booking/subscription/change", json={"plan": "premium"}).status_code == 403
    assert staff.post("/api/booking/event-types", json={"name": "Nope"}).status_code == 403
    assert staff.put("/api/booking/workspace", json={"name": "Hacked"}).status_code == 403
    assert staff.post("/api/booking/staff", json={"name": "X", "email": "x@y.z", "password": "password123"}).status_code == 403

    # 10. New user registration on Free plan + feature gating + upgrade flow
    free = TestClient(app)
    reg = free.post("/api/booking/auth/register", json={
        "name": "Sam Solo",
        "workspace_name": "Solo Consult",
        "email": "sam@solo.test",
        "password": "StrongPassword99!",
    })
    assert reg.status_code == 201, reg.text
    assert free.get("/api/booking/auth/me").json()["workspace"]["plan"] == "free"

    # Free plan: CSV export blocked (403), blocked dates blocked (402), 2nd staff blocked (402)
    assert free.get("/api/booking/appointments/export/csv").status_code == 403
    assert free.post("/api/booking/blocked-dates", json={"date_str": next_monday(1), "reason": "Holiday"}).status_code == 402
    assert free.post("/api/booking/staff", json={"name": "Second", "email": "two@solo.test", "password": "password123"}).status_code == 402

    # Free plan: 1 starter event exists, 2nd allowed, 3rd blocked (402)
    assert free.post("/api/booking/event-types", json={"name": "Second Event", "duration_min": 45}).status_code == 200
    assert free.post("/api/booking/event-types", json={"name": "Third Event", "duration_min": 15}).status_code == 402

    # Free plan: custom slug blocked (402)
    assert free.put("/api/booking/workspace", json={"slug": "custom-solo"}).status_code == 402

    # Upgrade to Premium unlocks everything
    assert free.post("/api/booking/subscription/change", json={"plan": "premium"}).status_code == 200
    assert free.post("/api/booking/event-types", json={"name": "Third Event", "duration_min": 15}).status_code == 200
    assert free.post("/api/booking/blocked-dates", json={"date_str": next_monday(1), "reason": "Holiday"}).status_code == 200
    assert free.get("/api/booking/appointments/export/csv").status_code == 200
    assert free.put("/api/booking/workspace", json={"slug": "custom-solo"}).status_code == 200
    assert free.post("/api/booking/staff", json={"name": "Second", "email": "two@solo.test", "password": "password123"}).status_code == 200

    # Blocked date removes slots for that day
    solo_ev = free.get("/api/booking/event-types").json()["event_types"][0]["id"]
    solo_day = next_monday(1)
    free_slots_after_block = anon.get(f"/api/booking/public/slots?workspace_slug=custom-solo&event_type_id={solo_ev}&staff_id={free.get('/api/booking/auth/me').json()['id']}&date={solo_day}").json()["slots"]
    assert free_slots_after_block == [], f"Expected blocked day to have 0 slots, got {free_slots_after_block}"

    # Cancel subscription reverts to Free
    assert free.post("/api/booking/subscription/cancel").status_code == 200
    assert free.get("/api/booking/auth/me").json()["workspace"]["plan"] == "free"

    # Profile update & password change & logout
    assert free.put("/api/booking/profile", json={"name": "Sam Updated", "title": "Founder"}).status_code == 200
    assert free.post("/api/booking/profile/password", json={"current_password": "StrongPassword99!", "new_password": "NewPassword123!"}).status_code == 200
    assert free.post("/api/booking/auth/logout").status_code == 200
    assert free.get("/api/booking/auth/me").status_code == 401
    assert free.post("/api/booking/auth/login", json={"email": "sam@solo.test", "password": "NewPassword123!"}).status_code == 200

    print("PASS: All Calvora auth, RBAC, calendar, double-booking prevention, public booking, self-reschedule/cancel, CRM, availability, blocked dates, ICS, CSV, and subscription plan gating tests passed!")


if __name__ == "__main__":
    run_tests()
