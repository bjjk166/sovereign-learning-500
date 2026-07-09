import streamlit as st
import sys, os, json, sqlite3
from datetime import date, datetime, timedelta
sys.path.insert(0, os.path.dirname(__file__))

from utils.db import (init_db, get_stats, get_sessions, get_words, get_srs_due,
                       get_srs_overdue, get_srs_all, get_next_review_info, seed_words,
                       get_errors, get_conn, log_session, log_error, add_word,
                       get_course_progress, set_episode_status, get_setting, set_setting)
from utils.ml_engine import (get_oracle_message, calculate_streak, predict_difficulty,
                              forgetting_curve_alert, is_rest_day, get_rest_days, set_rest_day)

# ── PAGE CONFIG ──────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Sovereign Learning OS",
    page_icon="👑",
    layout="wide",
    initial_sidebar_state="auto"
)

# ── INIT ─────────────────────────────────────────────────────────────────
init_db()
DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')

conn_check = sqlite3.connect(os.path.join(DATA_DIR, 'sovereign.db'))
word_count = conn_check.execute("SELECT COUNT(*) FROM words").fetchone()[0]
conn_check.close()
if word_count == 0:
    words_path = os.path.join(DATA_DIR, 'words_all.json')
    if os.path.exists(words_path):
        with open(words_path, encoding='utf-8') as f:
            seed_words(json.load(f))

courses_path = os.path.join(DATA_DIR, 'courses.json')
COURSES = {}
if os.path.exists(courses_path):
    with open(courses_path, encoding='utf-8') as f:
        COURSES = json.load(f)

# ── RESPONSIVE CSS ───────────────────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&display=swap');

    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

    .block-container {
        padding-top: 1.5rem !important;
        padding-bottom: 3rem !important;
        max-width: 1100px;
    }

    /* ── Hero header ── */
    .hero {
        background: linear-gradient(135deg, #1A3A5C 0%, #2E75B6 100%);
        border-radius: 20px;
        padding: 1.8rem 1.5rem;
        color: white;
        margin-bottom: 1.5rem;
        box-shadow: 0 8px 24px rgba(26,58,92,0.25);
    }
    .hero h1 { font-size: clamp(1.5rem, 4vw, 2.2rem); font-weight: 800; margin:0; }
    .hero p  { font-size: clamp(0.85rem, 2vw, 1rem); opacity:0.9; margin:0.3rem 0 0 0; }

    /* ── KPI cards (auto-wrap on mobile) ── */
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
        gap: 0.8rem;
        margin-bottom: 1.2rem;
    }
    .kpi-card {
        background: white; border-radius: 16px;
        padding: 1rem 0.8rem; text-align: center;
        box-shadow: 0 3px 12px rgba(0,0,0,0.06);
        border: 1px solid #EDEDED;
        transition: transform 0.15s;
    }
    .kpi-card:hover { transform: translateY(-2px); }
    .kpi-emoji { font-size: 1.6rem; }
    .kpi-value { font-size: clamp(1.3rem, 3vw, 1.8rem); font-weight: 800; color:#1A3A5C; line-height:1.1; }
    .kpi-label { font-size: 0.72rem; color:#8B96A5; margin-top:0.2rem; font-weight:600; text-transform:uppercase; letter-spacing:0.3px; }

    /* ── Oracle card ── */
    .oracle-card {
        border-radius: 18px; padding: 1.3rem 1.5rem;
        margin: 1rem 0; box-shadow: 0 4px 16px rgba(0,0,0,0.07);
        display:flex; align-items:flex-start; gap:0.9rem;
    }
    .oracle-emoji { font-size: 2rem; line-height:1; }
    .oracle-red    { background: linear-gradient(135deg,#FFF0EE,#FFE3DF); border-left:5px solid #E74C3C; }
    .oracle-orange { background: linear-gradient(135deg,#FFFAEB,#FFF3D1); border-left:5px solid #F39C12; }
    .oracle-green  { background: linear-gradient(135deg,#EFFAF3,#DFF5E7); border-left:5px solid #27AE60; }
    .oracle-blue   { background: linear-gradient(135deg,#EBF5FB,#DCEEFA); border-left:5px solid #2E86C1; }
    .oracle-text   { font-size: 0.95rem; color:#2C3E50; line-height:1.5; }
    .oracle-action {
        background: rgba(255,255,255,0.7); border-radius:10px;
        padding:0.6rem 0.9rem; margin-top:0.6rem;
        font-weight:700; color:#1A3A5C; font-size:0.88rem;
    }

    /* ── Course selector cards ── */
    .course-card {
        background: white; border-radius:18px; padding:1.4rem;
        text-align:center; box-shadow:0 4px 14px rgba(0,0,0,0.07);
        border:2px solid transparent; cursor:pointer;
        transition: all 0.2s; height:100%;
    }
    .course-card:hover { border-color:#2E75B6; transform:translateY(-3px); }
    .course-icon { font-size:2.6rem; margin-bottom:0.4rem; }
    .course-name { font-weight:800; color:#1A3A5C; font-size:1.05rem; }
    .course-desc { color:#8B96A5; font-size:0.8rem; margin-top:0.2rem; }
    .course-progress-text { color:#27AE60; font-weight:700; font-size:0.85rem; margin-top:0.5rem; }

    /* ── Section titles ── */
    .section-title {
        font-size: clamp(1.1rem, 2.5vw, 1.4rem); font-weight:800;
        color:#1A3A5C; margin: 1.3rem 0 0.6rem 0;
        display:flex; align-items:center; gap:0.5rem;
    }
    .section-sub { color:#8B96A5; font-size:0.85rem; margin-bottom:0.8rem; }

    /* ── Reminder banner ── */
    .reminder-banner {
        background: linear-gradient(135deg,#FFF3CD,#FFE9A8);
        border-radius:14px; padding:1rem 1.2rem;
        border-left:5px solid #F39C12; margin-bottom:1rem;
    }
    .reminder-item { font-size:0.85rem; color:#7A5C00; padding:0.15rem 0; }

    /* ── Streamlit widget overrides ── */
    div[data-testid="stForm"] {
        background: white; border-radius:16px; padding:1.3rem;
        border:1px solid #EDEDED; box-shadow:0 2px 10px rgba(0,0,0,0.04);
    }
    .stButton>button {
        border-radius:10px !important; font-weight:700 !important;
    }
    div[data-testid="stMetricValue"] { font-size:1.5rem; }

    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1A3A5C, #0E2540);
    }
    [data-testid="stSidebar"] * { color: white !important; }
    [data-testid="stSidebar"] .stRadio label { font-size:0.95rem; }

    /* Mobile tweaks */
    @media (max-width: 640px) {
        .block-container { padding-left:0.7rem !important; padding-right:0.7rem !important; }
        .kpi-grid { grid-template-columns: repeat(2, 1fr); }
    }
</style>
""", unsafe_allow_html=True)

# ── SIDEBAR NAV ──────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 👑 Sovereign OS")
    st.markdown("---")
    page = st.radio("Navigate", [
        "🏠 Command Center",
        "⚡ Log Session",
        "🎬 Courses",
        "🧠 Neural SRS",
        "📝 Vocabulary",
        "🔍 Error Vault",
        "📚 Story Generator",
        "📊 Weekly Fingerprint",
        "⚙️ Settings"
    ], label_visibility="collapsed")

    st.markdown("---")
    if is_rest_day():
        st.markdown("🌿 **Rest Day**")
    else:
        st.markdown(f"🔥 **Streak:** {calculate_streak()} days")
    stats = get_stats()
    st.markdown(f"⚡ **Sessions:** {stats['total_sessions']}")
    st.markdown(f"📝 **Words:** {stats['total_words']}")
    if stats['srs_overdue'] > 0:
        st.markdown(f"🚨 **Overdue:** {stats['srs_overdue']}")

# ═══════════════════════════════════════════════════════════════════════
# 1. COMMAND CENTER
# ═══════════════════════════════════════════════════════════════════════
if page == "🏠 Command Center":
    st.markdown("""
    <div class="hero">
        <h1>👑 Command Center</h1>
        <p>Open this first and last, every session</p>
    </div>
    """, unsafe_allow_html=True)

    stats = get_stats()
    sessions = get_sessions(50)
    overdue = get_srs_overdue()
    due = get_srs_due()

    oracle = get_oracle_message(sessions, len(overdue), len(due))
    css_class = {"red":"oracle-red","orange":"oracle-orange",
                 "green":"oracle-green","blue":"oracle-blue"}.get(oracle['color'],'oracle-green')
    st.markdown(f"""
    <div class="oracle-card {css_class}">
        <div class="oracle-emoji">{oracle['emoji']}</div>
        <div>
            <div class="oracle-text">{oracle['message']}</div>
            <div class="oracle-action">▶ {oracle['action']}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Reminder banner — upcoming reviews
    upcoming = get_next_review_info()
    if upcoming:
        items_html = "".join(
            f'<div class="reminder-item">📌 <b>{u["stage"]}</b> — {u["date"]} — {u["topic"][:50]}</div>'
            for u in upcoming
        )
        st.markdown(f"""
        <div class="reminder-banner">
            <b>🔔 Upcoming Reviews — What to study next</b><br>{items_html}
        </div>
        """, unsafe_allow_html=True)

    streak = calculate_streak()
    kpis = [
        ("🔥", streak, "Streak"),
        ("✅", stats['total_sessions'], "Sessions"),
        ("⭐", f"{stats['avg_quality']:.0f}", "Avg Quality"),
        ("🗣️", f"{stats['output_pct']}%", "Output"),
        ("🍅", stats['total_pomodoros'], "Pomodoros"),
        ("🚨", stats['srs_overdue'], "Overdue"),
    ]
    kpi_html = "".join(
        f'<div class="kpi-card"><div class="kpi-emoji">{e}</div>'
        f'<div class="kpi-value">{v}</div><div class="kpi-label">{l}</div></div>'
        for e,v,l in kpis
    )
    st.markdown(f'<div class="kpi-grid">{kpi_html}</div>', unsafe_allow_html=True)

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown('<div class="section-title">🎯 Next Session</div>', unsafe_allow_html=True)
        diff = predict_difficulty(sessions)
        color = {"Easy":"🟢","Med":"🟡","Hard":"🔴"}.get(diff['recommendation'],"🟡")
        st.markdown(f"**{color} {diff['recommendation']} complexity**")
        st.caption(diff['reason'])
        if diff['sessions_needed'] > 0:
            st.progress(max(0,(20-diff['sessions_needed'])/20),
                       text=f"ML unlocks in {diff['sessions_needed']} more sessions")

    with col_b:
        st.markdown('<div class="section-title">📉 Forgetting Risk</div>', unsafe_allow_html=True)
        at_risk = forgetting_curve_alert(get_words())
        if at_risk:
            for w in at_risk[:4]:
                st.markdown(f"⚠️ **{w['word']}** — {w['retention']} retention")
        else:
            st.success("No words at risk today")

    if sessions:
        st.markdown('<div class="section-title">📋 Recent Sessions</div>', unsafe_allow_html=True)
        import pandas as pd
        df = pd.DataFrame(sessions[:8])[['date','category','activity','energy','quality','status']]
        df.columns = ['Date','Category','Activity','Energy','Quality','Status']
        st.dataframe(df, width='stretch', hide_index=True)

# ═══════════════════════════════════════════════════════════════════════
# 2. LOG SESSION
# ═══════════════════════════════════════════════════════════════════════
elif page == "⚡ Log Session":
    st.markdown("""
    <div class="hero"><h1>⚡ Log Session</h1><p>30 seconds — be honest</p></div>
    """, unsafe_allow_html=True)

    if is_rest_day():
        st.warning(f"🌿 Today is your rest day ({', '.join(get_rest_days())}). You can still log if you studied.")

    with st.form("session_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            session_date = st.date_input("📅 Date", value=date.today())
            course_choice = st.selectbox("🎬 Which course?", list(COURSES.keys()) if COURSES else ["Self Study"])
            sub_choice = "General"
            if COURSES and course_choice in COURSES:
                sub_choice = st.selectbox("📂 Sub-topic", list(COURSES[course_choice]['subcourses'].keys()))
            activity = st.selectbox("🏃 Activity", [
                "Watch Episode","Shadowing","Listening","Speaking – Voice Note",
                "Speaking – Conversation","Reading","Writing – Paragraph",
                "Writing – Story","Grammar Drill","Vocabulary Review",
                "Spaced Rep Review","AI Story Generation","Interview Practice",
                "Error Review Session"
            ])
        with col2:
            energy = st.slider("🔋 Energy (1-10)", 1, 10, 7)
            focus = st.slider("🎯 Focus (1-10)", 1, 10, 7)
            quality = st.slider("⭐ Quality (0-100)", 0, 100, 70)
            complexity = st.select_slider("🏋️ Complexity", ["Easy","Med","Hard"], value="Med")

        st.markdown("---")
        col3, col4, col5 = st.columns(3)
        with col3:
            duration = st.number_input("⏱️ Duration (min)", 0, 300, 45)
            pomodoros = st.number_input("🍅 Pomodoros", 0, 12, 0)
        with col4:
            speaking_min = st.number_input("🗣️ Speaking (min)", 0, 120, 0)
            immersion_min = st.number_input("👂 Immersion (min)", 0, 180, 0)
        with col5:
            io_type = st.radio("📊 Input/Output", ["Input","Output"])
            context_switch = st.radio("⚠️ Mixed sources?", ["No","Yes"])

        phrase = st.text_input("💬 Real-World Phrase (optional)")
        notes = st.text_area("📝 Notes", height=60)
        status = st.selectbox("✅ Status", ["✅","❌","🔄"])
        submitted = st.form_submit_button("💾 Log Session", width='stretch', type="primary")

    if submitted:
        skill_map = {"Watch Episode":"Pronunciation","Shadowing":"Pronunciation",
                     "Listening":"Listening","Speaking – Voice Note":"Speaking",
                     "Speaking – Conversation":"Speaking","Reading":"Reading",
                     "Writing – Paragraph":"Writing","Writing – Story":"Writing",
                     "Grammar Drill":"Grammar","Vocabulary Review":"Vocabulary",
                     "Spaced Rep Review":"Memory","AI Story Generation":"Vocabulary",
                     "Interview Practice":"Speaking","Error Review Session":"Accuracy"}
        skill = skill_map.get(activity, "Vocabulary")
        log_session({
            "date": str(session_date), "category": f"{course_choice} – {sub_choice}",
            "source": course_choice, "activity": activity, "skill": skill,
            "focus": focus, "energy": energy, "complexity": complexity,
            "duration": duration, "quality": quality, "pomodoros": pomodoros,
            "immersion": immersion_min, "speaking": speaking_min, "io_type": io_type,
            "phrase": phrase, "notes": notes, "status": status, "context_switch": context_switch
        })
        mult = {"Easy":1.0,"Med":1.5,"Hard":2.0}.get(complexity,1.5)
        xp = round(quality * mult * min(duration,60)/60 * 5)
        st.success(f"✅ Logged! XP: **{xp}** | Skill: **{skill}**")
        st.balloons()

# ═══════════════════════════════════════════════════════════════════════
# 3. COURSES — Hierarchical: Choose Course → Sub-course → Episodes
# ═══════════════════════════════════════════════════════════════════════
elif page == "🎬 Courses":
    st.markdown("""
    <div class="hero"><h1>🎬 Courses</h1><p>Choose a course to see your progress</p></div>
    """, unsafe_allow_html=True)

    if 'selected_course' not in st.session_state:
        st.session_state.selected_course = None
    if 'selected_sub' not in st.session_state:
        st.session_state.selected_sub = None

    if not st.session_state.selected_course:
        # ── LEVEL 1: Course selection ──
        cols = st.columns(3)
        for i, (cname, cdata) in enumerate(COURSES.items()):
            total_eps = sum(len(eps) for eps in cdata['subcourses'].values())
            progress = get_course_progress(cname)
            done = sum(1 for v in progress.values() if v == '✅')
            with cols[i % 3]:
                st.markdown(f"""
                <div class="course-card">
                    <div class="course-icon">{cdata['icon']}</div>
                    <div class="course-name">{cname}</div>
                    <div class="course-desc">{cdata['description']}</div>
                    <div class="course-progress-text">{done}/{total_eps} complete</div>
                </div>
                """, unsafe_allow_html=True)
                if st.button(f"Open {cname}", key=f"open_{cname}", width='stretch'):
                    st.session_state.selected_course = cname
                    st.rerun()

    elif st.session_state.selected_course and not st.session_state.selected_sub:
        # ── LEVEL 2: Sub-course selection ──
        cname = st.session_state.selected_course
        cdata = COURSES[cname]
        if st.button("← Back to Courses"):
            st.session_state.selected_course = None
            st.rerun()
        st.markdown(f'<div class="section-title">{cdata["icon"]} {cname}</div>', unsafe_allow_html=True)

        progress = get_course_progress(cname)
        cols = st.columns(2)
        idx_offset = 0
        for i, (sub, episodes) in enumerate(cdata['subcourses'].items()):
            sub_done = sum(1 for j in range(idx_offset, idx_offset+len(episodes))
                          if progress.get(j) == '✅')
            with cols[i % 2]:
                pct = sub_done / max(len(episodes),1)
                st.markdown(f"**{sub}**")
                st.progress(pct, text=f"{sub_done}/{len(episodes)} done")
                if st.button(f"Open {sub}", key=f"sub_{sub}"):
                    st.session_state.selected_sub = sub
                    st.session_state.selected_sub_offset = idx_offset
                    st.rerun()
            idx_offset += len(episodes)

    else:
        # ── LEVEL 3: Episode checklist ──
        cname = st.session_state.selected_course
        sub = st.session_state.selected_sub
        offset = st.session_state.get('selected_sub_offset', 0)
        episodes = COURSES[cname]['subcourses'][sub]

        if st.button("← Back to Sub-courses"):
            st.session_state.selected_sub = None
            st.rerun()

        st.markdown(f'<div class="section-title">{sub}</div>', unsafe_allow_html=True)
        progress = get_course_progress(cname)

        for i, ep in enumerate(episodes):
            global_idx = offset + i
            current = progress.get(global_idx, '⬜')
            c1, c2 = st.columns([4,1])
            with c1:
                st.markdown(f"{i+1}. {ep}")
            with c2:
                new_status = st.selectbox("", ["⬜","✅","❌","🔄"],
                                          index=["⬜","✅","❌","🔄"].index(current),
                                          key=f"ep_{cname}_{sub}_{i}",
                                          label_visibility="collapsed")
                if new_status != current:
                    set_episode_status(cname, sub, global_idx, new_status)
                    st.rerun()

# ═══════════════════════════════════════════════════════════════════════
# 4. NEURAL SRS
# ═══════════════════════════════════════════════════════════════════════
elif page == "🧠 Neural SRS":
    st.markdown("""
    <div class="hero"><h1>🧠 Neural SRS</h1><p>Spaced Repetition — Ebbinghaus Forgetting Curve</p></div>
    """, unsafe_allow_html=True)

    overdue = get_srs_overdue()
    due = get_srs_due()

    if overdue:
        st.error(f"🚨 {len(overdue)} OVERDUE — review now")
        for item in overdue:
            with st.expander(f"🔴 {item['topic']}", expanded=True):
                st.write(f"**Source:** {item.get('source','')} | **Learned:** {item.get('date_learned','')}")
                new_m = st.selectbox("Mastery", ["Weak","Fair","Good","Excellent"],
                                     index=["Weak","Fair","Good","Excellent"].index(item.get('mastery','Weak')),
                                     key=f"srs_{item['id']}")
                if st.button("✅ Reviewed", key=f"rev_{item['id']}"):
                    conn = get_conn()
                    conn.execute("UPDATE srs SET mastery=? WHERE id=?", (new_m, item['id']))
                    conn.commit(); conn.close()
                    st.rerun()
    elif due:
        st.warning(f"⏰ {len(due)} due today")
        for item in due:
            with st.expander(f"🟡 {item['topic']}"):
                st.write(f"**Source:** {item.get('source','')}")
                if st.button("✅ Reviewed", key=f"due_{item['id']}"):
                    st.success("Marked!")
    else:
        st.success("✅ No reviews due — you're on track!")

    st.markdown("---")
    st.markdown('<div class="section-title">➕ Add to SRS</div>', unsafe_allow_html=True)
    with st.form("srs_form", clear_on_submit=True):
        topic = st.text_input("Topic / Word")
        source = st.selectbox("Source", list(COURSES.keys()) + ["Self"] if COURSES else ["Self"])
        if st.form_submit_button("Add to SRS"):
            if topic:
                ld = date.today()
                conn2 = get_conn()
                conn2.execute('''INSERT INTO srs
                    (topic,source,date_learned,review_1,review_3,review_7,review_14,review_30,mastery)
                    VALUES (?,?,?,?,?,?,?,?,?)''', (
                    topic, source, str(ld), str(ld+timedelta(1)), str(ld+timedelta(3)),
                    str(ld+timedelta(7)), str(ld+timedelta(14)), str(ld+timedelta(30)), "Weak"))
                conn2.commit(); conn2.close()
                st.success(f"'{topic}' added!")

# ═══════════════════════════════════════════════════════════════════════
# 5. VOCABULARY
# ═══════════════════════════════════════════════════════════════════════
elif page == "📝 Vocabulary":
    st.markdown(f"""
    <div class="hero"><h1>📝 Vocabulary</h1><p>{len(get_words())} words — context is everything</p></div>
    """, unsafe_allow_html=True)

    words = get_words()
    import pandas as pd

    col_f1, col_f2, col_f3 = st.columns(3)
    with col_f1:
        filter_mastery = st.selectbox("Mastery", ["All","Weak","Fair","Good","Excellent"])
    with col_f2:
        filter_ready = st.checkbox("Ready for AI Story only")
    with col_f3:
        search = st.text_input("Search", placeholder="Type to search...")

    filtered = words
    if filter_mastery != "All":
        filtered = [w for w in filtered if w.get('mastery') == filter_mastery]
    if filter_ready:
        filtered = [w for w in filtered if w.get('ready_for_story') == 1]
    if search:
        filtered = [w for w in filtered if search.lower() in w['word'].lower()]

    st.caption(f"Showing {len(filtered)} of {len(words)} words")
    if filtered:
        df = pd.DataFrame(filtered)[['word','pos','arabic_meaning','mastery','ready_for_story','story_generated']]
        df.columns = ['Word','PoS','Arabic','Mastery','Ready for Story?','Story Made?']
        df['Ready for Story?'] = df['Ready for Story?'].apply(lambda x: "✅" if x else "⬜")
        df['Story Made?'] = df['Story Made?'].apply(lambda x: "✅" if x else "⬜")
        st.dataframe(df, width='stretch', hide_index=True)

    with st.expander("ℹ️ What do 'Ready for Story?' and 'Story Made?' mean?"):
        st.markdown("""
        - **Ready for Story?** — You've practiced this word enough (Mastery ≥ Fair) and want to include it next time you generate an AI story.
        - **Story Made?** — A story has actually been generated using this word (tracked automatically from Story Generator page).
        """)

    st.markdown("---")
    st.markdown('<div class="section-title">➕ Add New Word</div>', unsafe_allow_html=True)

    session_topics = []
    for cdata in COURSES.values():
        session_topics.extend(cdata['subcourses'].keys())

    with st.form("word_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        with c1:
            new_word = st.text_input("Word / Phrase")
            pos = st.selectbox("Part of Speech",
                               ["noun","verb","adjective","adverb","phrase","idiom","abbreviation"])
            arabic = st.text_input("Arabic Meaning")
            source_w = st.selectbox("Source", list(COURSES.keys()) + ["Self"] if COURSES else ["Self"])
        with c2:
            definition = st.text_area("English Definition [source]", height=68)
            collocation = st.text_input("Collocation")
            context_use = st.selectbox("Context & Use",
                                       ["Daily Conversation","Work","Travel","Culture","Grammar","All"])
            session_topic = st.selectbox("Session / Topic", session_topics if session_topics else ["General"])
        example = st.text_input("Example Sentence")
        if st.form_submit_button("Add Word", type="primary"):
            if new_word:
                add_word(new_word, pos, arabic, definition, collocation,
                         context_use, example, source_w, session_topic)
                st.success(f"'{new_word}' added!")

# ═══════════════════════════════════════════════════════════════════════
# 6. ERROR VAULT
# ═══════════════════════════════════════════════════════════════════════
elif page == "🔍 Error Vault":
    st.markdown("""
    <div class="hero"><h1>🔍 Error Vault</h1><p>Log mistakes → Auto-schedules review → Never repeat</p></div>
    """, unsafe_allow_html=True)

    with st.expander("ℹ️ Why does this page matter?"):
        st.markdown("""
        Every language learner repeats the same 5-10 mistakes for months without noticing the pattern.
        This page logs each mistake once, and **automatically schedules it into Neural SRS**
        (+1, +3, +7, +14, +30 days) so you actually fix it instead of just noting it.

        The Oracle also scans this log to tell you: *"You've made this grammar mistake 3 times this week — focus here."*
        """)

    errors = get_errors()
    if errors:
        import pandas as pd
        df_e = pd.DataFrame(errors)[['date','error_type','mistake','correct_form','fixed']]
        df_e.columns = ['Date','Type','Mistake ❌','Correct ✅','Fixed']
        df_e['Fixed'] = df_e['Fixed'].apply(lambda x: "✅" if x else "⬜")
        st.dataframe(df_e, width='stretch', hide_index=True)

        st.markdown('<div class="section-title">🔮 Error Patterns</div>', unsafe_allow_html=True)
        types = {}
        for e in errors:
            t = e.get('error_type','')
            types[t] = types.get(t,0) + 1
        for t, count in sorted(types.items(), key=lambda x: -x[1]):
            st.progress(count/len(errors), text=f"{t}: {count} errors")
    else:
        st.info("No errors logged yet.")

    st.markdown("---")
    st.markdown('<div class="section-title">➕ Log New Error</div>', unsafe_allow_html=True)
    with st.form("error_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        with c1:
            err_type = st.selectbox("Type", ["Grammar","Pronunciation","Collocation",
                                              "Word Choice","Fluency","Interview","Spelling"])
            mistake = st.text_input("Your Mistake ❌")
            correct = st.text_input("Correct Form ✅")
        with c2:
            context = st.text_area("Context Sentence", height=68)
            err_source = st.selectbox("Corrected by", list(COURSES.keys()) +
                                       ["Perplexity/ChatGPT","Self-noticed","Teacher"] if COURSES else
                                       ["Perplexity/ChatGPT","Self-noticed","Teacher"])
            add_srs = st.checkbox("Auto-add to SRS ✅", value=True)
        if st.form_submit_button("Log Error", type="primary"):
            if mistake and correct:
                log_error({"error_type": err_type, "mistake": mistake,
                          "correct_form": correct, "context": context,
                          "source": err_source, "add_to_srs": add_srs})
                st.success("Logged!" + (" Added to SRS for tomorrow." if add_srs else ""))

# ═══════════════════════════════════════════════════════════════════════
# 7. STORY GENERATOR
# ═══════════════════════════════════════════════════════════════════════
elif page == "📚 Story Generator":
    st.markdown("""
    <div class="hero"><h1>📚 Story Generator</h1><p>Select words → Copy prompt → Paste to Perplexity → Save</p></div>
    """, unsafe_allow_html=True)

    words = get_words()
    ready_words = [w for w in words if w.get('ready_for_story') == 1]

    col_s1, col_s2 = st.columns([2,1])
    with col_s1:
        st.markdown(f"**Step 1: Select Words** ({len(ready_words)} marked ready ✅)")
        selected = st.multiselect("Choose words", options=[w['word'] for w in words],
                                  default=[w['word'] for w in ready_words[:10]])
    with col_s2:
        context_type = st.selectbox("Context", ["Conversation","Travel","Business","Culture"])
        level = st.selectbox("Level", ["B1→B2","B2→C1","C1→C2"])

    if selected:
        words_str = ", ".join(selected)
        prompt = f"""You are an expert ESL teacher ({level} level). Using ONLY these words:

{words_str}

1. STORY (3-4 micro-paragraphs, max 4 sentences each):
   Context: {context_type}. Use connectors: Consequently, Moving to, In parallel, Nevertheless.
   Bold every target word.

2. VOCABULARY MATRIX (8-column table):
   # | Word | PoS | Arabic Meaning | English Definition [Oxford/Cambridge] | Collocation | Context & Use | Example Sentence

3. LEVEL ASSESSMENT: 2-3 advanced structures used + Cultural Note

4. EXERCISES: Fill-in-blanks (3) | Dialogue Completion | Production Task (mini email)

Words: {words_str}"""

        st.markdown("**Step 2: Copy to Perplexity**")
        st.code(prompt, language="text")
        st.caption("👆 Copy → open perplexity.ai → paste → generate")

        st.markdown("---")
        st.markdown("**Step 3: Save Your Story**")
        with st.form("story_form", clear_on_submit=True):
            story_text = st.text_area("Paste story here", height=180)
            story_quality = st.slider("Story quality (1-5)", 1, 5, 4)
            add_story_srs = st.checkbox("Add to SRS for review", value=True)
            if st.form_submit_button("💾 Save Story", type="primary"):
                if story_text:
                    conn4 = get_conn()
                    conn4.execute('''INSERT INTO stories
                        (date,context,words_used,word_count,story_text,quality,added_to_srs)
                        VALUES (?,?,?,?,?,?,?)''', (
                        str(date.today()), context_type, json.dumps(selected),
                        len(selected), story_text, story_quality, 1 if add_story_srs else 0))
                    story_id = conn4.lastrowid
                    # Mark words as story_generated
                    for w in selected:
                        conn4.execute("UPDATE words SET story_generated=1 WHERE word=?", (w,))
                    if add_story_srs:
                        ld = date.today()
                        conn4.execute('''INSERT INTO srs
                            (topic,source,date_learned,review_1,review_3,review_7,review_14,review_30,mastery,story_id)
                            VALUES (?,?,?,?,?,?,?,?,?,?)''', (
                            f"Story #{story_id}: {', '.join(selected[:3])}...",
                            "Perplexity Story", str(ld), str(ld+timedelta(1)),
                            str(ld+timedelta(3)), str(ld+timedelta(7)),
                            str(ld+timedelta(14)), str(ld+timedelta(30)), "Weak", story_id))
                    conn4.commit(); conn4.close()
                    st.success("Story saved! Words marked as used.")

# ═══════════════════════════════════════════════════════════════════════
# 8. WEEKLY FINGERPRINT
# ═══════════════════════════════════════════════════════════════════════
elif page == "📊 Weekly Fingerprint":
    st.markdown("""
    <div class="hero"><h1>📊 Weekly Fingerprint</h1><p>Open weekly, not daily</p></div>
    """, unsafe_allow_html=True)

    sessions = get_sessions(200)
    today = date.today()
    this_week_start = str(today - timedelta(days=7))
    last_week_start = str(today - timedelta(days=14))
    this_week = [s for s in sessions if s.get('date','') >= this_week_start and s.get('status')=='✅']
    last_week = [s for s in sessions if last_week_start <= s.get('date','') < this_week_start and s.get('status')=='✅']

    rest_days = get_rest_days()
    active_days = [d for d in ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]]
    st.info(f"Rest day(s): {', '.join(rest_days)}")

    metrics = [
        ("Sessions", len(this_week), len(last_week)),
        ("Output Sessions", sum(1 for s in this_week if s.get('io_type')=='Output'),
                            sum(1 for s in last_week if s.get('io_type')=='Output')),
        ("Pomodoros", sum(s.get('pomodoros',0) for s in this_week),
                      sum(s.get('pomodoros',0) for s in last_week)),
        ("Speaking Min", sum(s.get('speaking_min',0) for s in this_week),
                         sum(s.get('speaking_min',0) for s in last_week)),
        ("Avg Quality", round(sum(s.get('quality',0) for s in this_week)/max(len(this_week),1)),
                        round(sum(s.get('quality',0) for s in last_week)/max(len(last_week),1))),
        ("Context Switches", sum(1 for s in this_week if s.get('context_switch','No').startswith('Yes')),
                             sum(1 for s in last_week if s.get('context_switch','No').startswith('Yes'))),
    ]
    cols = st.columns(3)
    for i, (label, tv, lv) in enumerate(metrics):
        with cols[i%3]:
            trend = "↑" if tv>lv else ("↓" if tv<lv else "→")
            st.metric(label, tv, delta=f"{trend} vs {lv}")

# ═══════════════════════════════════════════════════════════════════════
# 9. SETTINGS
# ═══════════════════════════════════════════════════════════════════════
elif page == "⚙️ Settings":
    st.markdown("""
    <div class="hero"><h1>⚙️ Settings</h1><p>Rest days, goals, data export</p></div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="section-title">🌿 Rest Days</div>', unsafe_allow_html=True)
    st.caption("Streak won't break, Oracle won't alert on rest days.")
    all_days = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
    current_rest = get_rest_days()
    new_rest = st.multiselect("Select rest day(s)", all_days, default=current_rest, max_selections=2)
    if st.button("💾 Save Rest Days", type="primary"):
        set_rest_day(new_rest if new_rest else current_rest)
        st.success(f"Rest day: {', '.join(new_rest or current_rest)}")

    st.markdown("---")
    st.markdown('<div class="section-title">📊 Data Export</div>', unsafe_allow_html=True)
    sessions_all = get_sessions(1000)
    if sessions_all:
        import pandas as pd, io
        df_export = pd.DataFrame(sessions_all)
        buffer = io.BytesIO()
        df_export.to_excel(buffer, index=False, engine='openpyxl')
        st.download_button("📥 Export Sessions to Excel", data=buffer.getvalue(),
                           file_name=f"sovereign_sessions_{date.today()}.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
