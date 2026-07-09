import sqlite3
import os
import json
from datetime import date, datetime

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'sovereign.db')

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT NOT NULL,
        category TEXT, source TEXT, activity TEXT, skill TEXT,
        focus INTEGER, energy INTEGER, complexity TEXT,
        duration_min INTEGER, quality INTEGER,
        pomodoros INTEGER, immersion_min INTEGER, speaking_min INTEGER,
        io_type TEXT, real_world_phrase TEXT, notes TEXT,
        status TEXT DEFAULT '✅', context_switch TEXT DEFAULT 'No',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS words (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        word TEXT NOT NULL, pos TEXT, arabic_meaning TEXT,
        english_definition TEXT, collocation TEXT, context_use TEXT,
        example_sentence TEXT, your_example TEXT,
        recognition INTEGER DEFAULT 0, production INTEGER DEFAULT 0,
        mastery TEXT DEFAULT 'Weak', ready_for_story INTEGER DEFAULT 0,
        story_generated INTEGER DEFAULT 0,
        source TEXT DEFAULT 'Self', session_topic TEXT,
        added_date TEXT, times_reviewed INTEGER DEFAULT 0
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS errors (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT NOT NULL, error_type TEXT, mistake TEXT,
        correct_form TEXT, context_sentence TEXT, source TEXT,
        times_repeated INTEGER DEFAULT 1, fixed INTEGER DEFAULT 0,
        srs_id INTEGER
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS stories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT NOT NULL, context TEXT, words_used TEXT,
        word_count INTEGER, story_text TEXT, exercises TEXT,
        quality INTEGER, added_to_srs INTEGER DEFAULT 0
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS srs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        topic TEXT NOT NULL, source TEXT, date_learned TEXT,
        review_1 TEXT, review_3 TEXT, review_7 TEXT,
        review_14 TEXT, review_30 TEXT, mastery TEXT DEFAULT 'Weak',
        error_id INTEGER, story_id INTEGER, word_id INTEGER
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS settings
                 (key TEXT PRIMARY KEY, value TEXT)''')

    c.execute('''CREATE TABLE IF NOT EXISTS course_progress (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        course_source TEXT NOT NULL,
        course_name TEXT NOT NULL,
        episode_index INTEGER,
        status TEXT DEFAULT '⬜',
        UNIQUE(course_source, course_name, episode_index)
    )''')

    conn.commit()
    conn.close()

def log_session(data: dict):
    conn = get_conn()
    c = conn.cursor()
    c.execute('''INSERT INTO sessions
        (date,category,source,activity,skill,focus,energy,complexity,
         duration_min,quality,pomodoros,immersion_min,speaking_min,
         io_type,real_world_phrase,notes,status,context_switch)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''', (
        data.get('date', str(date.today())), data.get('category',''),
        data.get('source',''), data.get('activity',''), data.get('skill',''),
        data.get('focus',5), data.get('energy',5), data.get('complexity','Med'),
        data.get('duration',0), data.get('quality',0), data.get('pomodoros',0),
        data.get('immersion',0), data.get('speaking',0), data.get('io_type','Input'),
        data.get('phrase',''), data.get('notes',''), data.get('status','✅'),
        data.get('context_switch','No')
    ))
    conn.commit()
    conn.close()

def log_error(data: dict):
    conn = get_conn()
    c = conn.cursor()
    c.execute('''INSERT INTO errors
        (date,error_type,mistake,correct_form,context_sentence,source)
        VALUES (?,?,?,?,?,?)''', (
        data.get('date', str(date.today())), data.get('error_type','Grammar'),
        data.get('mistake',''), data.get('correct_form',''),
        data.get('context',''), data.get('source','')
    ))
    err_id = c.lastrowid
    if data.get('add_to_srs'):
        from datetime import timedelta
        ld = date.today()
        c.execute('''INSERT INTO srs
            (topic,source,date_learned,review_1,review_3,review_7,review_14,review_30,mastery,error_id)
            VALUES (?,?,?,?,?,?,?,?,?,?)''', (
            f"Fix: {data.get('mistake','')} → {data.get('correct_form','')}",
            data.get('source',''), str(ld),
            str(ld+timedelta(1)), str(ld+timedelta(3)), str(ld+timedelta(7)),
            str(ld+timedelta(14)), str(ld+timedelta(30)), 'Weak', err_id
        ))
        srs_id = c.lastrowid
        c.execute("UPDATE errors SET srs_id=? WHERE id=?", (srs_id, err_id))
    conn.commit()
    conn.close()

def add_word(word, pos='', arabic='', definition='', collocation='',
             context_use='', example='', source='Self', session_topic=''):
    conn = get_conn()
    c = conn.cursor()
    existing = c.execute('SELECT id FROM words WHERE word=?', (word,)).fetchone()
    if not existing:
        c.execute('''INSERT INTO words
            (word,pos,arabic_meaning,english_definition,collocation,
             context_use,example_sentence,source,session_topic,added_date)
            VALUES (?,?,?,?,?,?,?,?,?,?)''',
            (word, pos, arabic, definition, collocation, context_use,
             example, source, session_topic, str(date.today())))
    conn.commit()
    conn.close()

def get_sessions(limit=200):
    conn = get_conn()
    rows = conn.execute(
        'SELECT * FROM sessions ORDER BY date DESC, id DESC LIMIT ?', (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_words():
    conn = get_conn()
    rows = conn.execute('SELECT * FROM words ORDER BY id').fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_errors(limit=100):
    conn = get_conn()
    rows = conn.execute(
        'SELECT * FROM errors ORDER BY date DESC, id DESC LIMIT ?', (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_srs_all():
    conn = get_conn()
    rows = conn.execute('SELECT * FROM srs ORDER BY date_learned').fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_srs_due():
    today = str(date.today())
    conn = get_conn()
    rows = conn.execute(
        '''SELECT * FROM srs WHERE
           review_1=? OR review_3=? OR review_7=? OR review_14=? OR review_30=?
           ORDER BY date_learned''', (today,)*5
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_srs_overdue():
    today = str(date.today())
    conn = get_conn()
    rows = conn.execute(
        '''SELECT * FROM srs WHERE
           (review_1<?  AND mastery='Weak') OR
           (review_3<?  AND mastery='Weak') OR
           (review_7<?  AND mastery!='Excellent') OR
           (review_14<? AND mastery!='Excellent') OR
           (review_30<? AND mastery!='Excellent')
           ORDER BY date_learned''', (today,)*5
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_next_review_info():
    """Returns the nearest upcoming review with what to study"""
    today = date.today()
    all_srs = get_srs_all()
    upcoming = []
    for item in all_srs:
        for field, days_label in [('review_1','+1'),('review_3','+3'),
                                    ('review_7','+7'),('review_14','+14'),
                                    ('review_30','+30')]:
            val = item.get(field)
            if val:
                try:
                    d = datetime.strptime(val, "%Y-%m-%d").date()
                    if d >= today and item.get('mastery') != 'Excellent':
                        upcoming.append({
                            "date": d, "topic": item['topic'],
                            "source": item.get('source',''), "stage": days_label
                        })
                except:
                    continue
    upcoming.sort(key=lambda x: x['date'])
    return upcoming[:5]

def get_stats():
    conn = get_conn()
    stats = {}
    stats['total_sessions'] = conn.execute(
        "SELECT COUNT(*) FROM sessions WHERE status='✅'").fetchone()[0]
    stats['total_words'] = conn.execute("SELECT COUNT(*) FROM words").fetchone()[0]
    stats['total_errors'] = conn.execute("SELECT COUNT(*) FROM errors").fetchone()[0]
    stats['avg_quality'] = conn.execute(
        "SELECT AVG(quality) FROM sessions WHERE status='✅' AND quality>0").fetchone()[0] or 0
    out = conn.execute(
        "SELECT COUNT(*) FROM sessions WHERE status='✅' AND io_type='Output'").fetchone()[0]
    tot = max(stats['total_sessions'], 1)
    stats['output_pct'] = round(100.0 * out / tot)
    stats['total_pomodoros'] = conn.execute(
        "SELECT SUM(pomodoros) FROM sessions WHERE status='✅'").fetchone()[0] or 0
    stats['total_speaking_min'] = conn.execute(
        "SELECT SUM(speaking_min) FROM sessions WHERE status='✅'").fetchone()[0] or 0
    stats['ready_for_story'] = conn.execute(
        "SELECT COUNT(*) FROM words WHERE ready_for_story=1").fetchone()[0]
    conn.close()
    stats['srs_due'] = len(get_srs_due())
    stats['srs_overdue'] = len(get_srs_overdue())
    return stats

def seed_words(words_list):
    conn = get_conn()
    c = conn.cursor()
    for word, example in words_list:
        existing = c.execute('SELECT id FROM words WHERE word=?', (word,)).fetchone()
        if not existing:
            c.execute('''INSERT INTO words (word,example_sentence,source,added_date)
                         VALUES (?,?,?,?)''',
                      (word, example or '', 'Self', str(date.today())))
    conn.commit()
    conn.close()

def get_course_progress(course_source):
    conn = get_conn()
    rows = conn.execute(
        'SELECT * FROM course_progress WHERE course_source=?', (course_source,)
    ).fetchall()
    conn.close()
    return {r['episode_index']: r['status'] for r in rows}

def set_episode_status(course_source, course_name, episode_index, status):
    conn = get_conn()
    conn.execute('''INSERT INTO course_progress
        (course_source,course_name,episode_index,status)
        VALUES (?,?,?,?)
        ON CONFLICT(course_source,course_name,episode_index)
        DO UPDATE SET status=excluded.status''',
        (course_source, course_name, episode_index, status))
    conn.commit()
    conn.close()

def get_setting(key, default=''):
    conn = get_conn()
    row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    conn.close()
    return row[0] if row else default

def set_setting(key, value):
    conn = get_conn()
    conn.execute("INSERT OR REPLACE INTO settings (key,value) VALUES (?,?)",
                 (key, str(value)))
    conn.commit()
    conn.close()
