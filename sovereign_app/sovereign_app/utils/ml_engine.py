import sqlite3, os, json, math
from datetime import date, datetime, timedelta

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'sovereign.db')

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def get_rest_days():
    conn = get_conn()
    try:
        row = conn.execute("SELECT value FROM settings WHERE key='rest_days'").fetchone()
        conn.close()
        return json.loads(row[0]) if row else ["Friday"]
    except:
        conn.close()
        return ["Friday"]

def set_rest_day(days: list):
    conn = get_conn()
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)''')
    c.execute("INSERT OR REPLACE INTO settings (key,value) VALUES (?,?)",
              ("rest_days", json.dumps(days)))
    conn.commit()
    conn.close()

def is_rest_day(check_date=None):
    if check_date is None:
        check_date = date.today()
    return check_date.strftime("%A") in get_rest_days()

def calculate_streak():
    conn = get_conn()
    dates_with_sessions = set(
        row[0] for row in conn.execute(
            "SELECT DISTINCT date FROM sessions WHERE status='✅'").fetchall())
    conn.close()
    streak = 0
    check = date.today()
    if is_rest_day(check):
        check -= timedelta(days=1)
    for _ in range(365):
        if is_rest_day(check):
            check -= timedelta(days=1)
            continue
        if str(check) in dates_with_sessions:
            streak += 1
            check -= timedelta(days=1)
        else:
            break
    return streak

def get_oracle_message(sessions, srs_overdue, srs_due):
    if is_rest_day():
        rest_days = get_rest_days()
        return {"emoji":"🌿","color":"green",
                "message": f"Today is your rest day ({', '.join(rest_days)}). Memory consolidates during rest — Ebbinghaus.",
                "action": "No study required today"}

    last_energy = 5
    if sessions:
        for s in sessions:
            if s.get('energy'):
                last_energy = s['energy']; break

    if last_energy <= 3:
        return {"emoji":"🔋","color":"orange",
                "message": f"Last energy: {last_energy}/10. Cognitive Load Theory (Sweller): complex learning fails under fatigue.",
                "action": "MVS Mode: review 5 known words + SRS due items only"}

    if srs_overdue >= 3:
        return {"emoji":"🚨","color":"red",
                "message": f"{srs_overdue} reviews OVERDUE. Ebbinghaus: forgetting is exponential.",
                "action": "Open Neural SRS NOW before new content"}

    if srs_due > 0:
        return {"emoji":"⏰","color":"orange",
                "message": f"{srs_due} reviews due today.",
                "action": f"Start with SRS reviews, then your planned session"}

    if sessions:
        recent = sessions[:20]
        out_pct = sum(1 for s in recent if s.get('io_type')=='Output') / max(len(recent),1)
        if out_pct < 0.35:
            return {"emoji":"🚀","color":"blue",
                    "message": f"Output is {out_pct:.0%} of last {len(recent)} sessions. Target ≥40%.",
                    "action": "Next session MUST be Speaking or Writing"}

    if sessions:
        skills_recent = {}
        cutoff = str(date.today() - timedelta(days=14))
        for s in sessions:
            if s.get('date','') >= cutoff and s.get('skill'):
                skills_recent[s['skill']] = skills_recent.get(s['skill'],0)+1
        all_skills = ["Pronunciation","Grammar","Vocabulary","Listening",
                      "Speaking","Reading","Writing","Accuracy"]
        missing = [sk for sk in all_skills if skills_recent.get(sk,0)==0]
        if missing:
            return {"emoji":"⚠️","color":"orange",
                    "message": f"Skills absent 14+ days: {', '.join(missing[:3])}.",
                    "action": f"Schedule a session for: {missing[0]} this week"}

    streak = calculate_streak()
    return {"emoji":"✅","color":"green",
            "message": f"On track. Streak: {streak} active days.",
            "action": "Continue your planned session"}

def predict_difficulty(sessions):
    valid = [s for s in sessions if s.get('quality',0)>0
             and s.get('complexity') and s.get('energy',0)>0]

    if len(valid) < 20:
        if not valid:
            return {"recommendation":"Med","confidence":"rule-based",
                    "reason":"Not enough data — start with Med",
                    "sessions_needed": 20-len(valid)}
        last_3 = valid[:3]
        avg_q = sum(s['quality'] for s in last_3)/len(last_3)
        avg_e = sum(s['energy'] for s in last_3)/len(last_3)
        last_c = last_3[0].get('complexity','Med')
        if avg_q>=80 and avg_e>=7 and last_c!='Hard':
            rec, reason = "Hard", f"Quality {avg_q:.0f} + energy {avg_e:.0f} — ready to advance"
        elif avg_q<=55 or avg_e<=4:
            rec, reason = "Easy", f"Quality {avg_q:.0f} or energy {avg_e:.0f} — consolidate first"
        else:
            rec, reason = "Med", f"Quality {avg_q:.0f} — maintain level"
        return {"recommendation":rec,"confidence":"rule-based","reason":reason,
                "sessions_needed": max(0, 20-len(valid))}

    try:
        from sklearn.linear_model import LogisticRegression
        import numpy as np
        comp_map = {"Easy":0,"Med":1,"Hard":2}
        X, y = [], []
        for i in range(len(valid)-1):
            s, ns = valid[i], valid[i+1]
            X.append([s.get('quality',50), s.get('energy',5),
                      comp_map.get(s.get('complexity','Med'),1),
                      s.get('focus',5), s.get('pomodoros',1)])
            y.append(comp_map.get(ns.get('complexity','Med'),1))
        if len(set(y)) < 2:
            return {"recommendation":"Med","confidence":"insufficient_variance",
                    "reason":"All sessions same complexity — vary them",
                    "sessions_needed":0}
        model = LogisticRegression(max_iter=500, random_state=42)
        model.fit(np.array(X), y)
        last = valid[0]
        X_pred = np.array([[last.get('quality',50), last.get('energy',5),
                            comp_map.get(last.get('complexity','Med'),1),
                            last.get('focus',5), last.get('pomodoros',1)]])
        pred = model.predict(X_pred)[0]
        proba = model.predict_proba(X_pred)[0]
        reverse = {0:"Easy",1:"Med",2:"Hard"}
        return {"recommendation":reverse[pred],
                "confidence": f"{max(proba):.0%} (ML)",
                "reason": f"Logistic Regression on {len(valid)} sessions",
                "sessions_needed":0}
    except ImportError:
        return {"recommendation":"Med","confidence":"sklearn missing",
                "reason":"Install scikit-learn","sessions_needed":0}

def forgetting_curve_alert(words):
    today = date.today()
    at_risk = []
    for w in words:
        if not w.get('added_date'):
            continue
        try:
            added = datetime.strptime(w['added_date'], "%Y-%m-%d").date()
            days_since = (today - added).days
            stability = max(1, w.get('times_reviewed',0)*3 + 1)
            retention = math.exp(-days_since / stability)
            if retention < 0.70 and w.get('ready_for_story',0) == 0:
                at_risk.append({"word": w['word'], "retention": f"{retention:.0%}",
                                "days_since": days_since, "reviews": w.get('times_reviewed',0)})
        except:
            continue
    return sorted(at_risk, key=lambda x: x['days_since'], reverse=True)[:10]
