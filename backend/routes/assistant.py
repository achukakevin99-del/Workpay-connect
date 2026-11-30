"""Multilingual Legal Assistant (English and Kiswahili)."""
from flask import Blueprint, g, jsonify, render_template, request

import db
import security as s
from knowledge_base import TEXT, TOPICS, match

bp = Blueprint("assistant", __name__, url_prefix="/assistant")


def answer(message, lang):
    topic = match(message)
    t = TEXT[lang]
    if not topic:
        return {"text": t["unknown"], "checklist": [], "source": None, "note": t["disclaimer"]}
    _, body, checklist = topic[lang]
    source, note = None, t["disclaimer"]
    if topic["source"]:
        row = db.one("SELECT title,url,last_checked FROM knowledge_sources WHERE source_key=%s AND is_active=1",
                     [topic["source"]])
        if not row:  # the administrator withdrew the source, so the answer is withdrawn too
            return {"text": t["unknown"], "checklist": [], "source": None, "note": note}
        source = {"title": row["title"], "url": row["url"]}
        note = f"{t['checked']}: {row['last_checked']}. {note}"
    else:
        note = f"{t['no_source']} {note}"
    return {"text": body, "checklist": checklist, "source": source, "note": note}


@bp.route("/")
def index():
    history = []
    if g.user:
        history = db.query("SELECT sender,message FROM chatbot_messages WHERE user_id=%s ORDER BY id",
                           [g.user["id"]])
    suggestions = {lang: [x[lang][0] for x in TOPICS] for lang in ("en", "sw")}
    return render_template("assistant.html", history=history, suggestions=suggestions)


@bp.post("/ask")
def ask():
    message = request.form.get("message", "").strip()
    lang = request.form.get("language", "en")
    if not message or len(message) > 500 or lang not in TEXT:
        return jsonify(error="Type a question of up to 500 characters."), 400
    reply = answer(message, lang)
    if g.user:
        stored = "\n".join([reply["text"], *("- " + x for x in reply["checklist"]),
                            *([reply["source"]["url"]] if reply["source"] else []), reply["note"]])
        for sender, body in (("user", message), ("bot", stored)):
            db.execute("INSERT INTO chatbot_messages (user_id,sender,language,message) VALUES (%s,%s,%s,%s)",
                       [g.user["id"], sender, lang, body])
    return jsonify(reply)


@bp.post("/clear")
def clear():
    if g.user:
        db.execute("DELETE FROM chatbot_messages WHERE user_id=%s", [g.user["id"]])
    return jsonify(ok=True)
