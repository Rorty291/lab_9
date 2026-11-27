import os
import json
import uuid

from flask import (Flask, abort, flash, redirect, render_template,
                   request, send_from_directory, url_for)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
DB_FILE = os.path.join(BASE_DIR, "videos.json")
ALLOWED_EXTENSIONS = {"mp4", "webm", "ogg", "mov", "m4v"}

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024 * 1024
app.secret_key = "поменяй-меня-на-любую-случайную-строку"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def load_db():
    if not os.path.exists(DB_FILE):
        return {}
    with open(DB_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_db(db):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    db = load_db()
    videos = list(reversed(list(db.items())))
    videos = [(vid, type("V", (), v)) for vid, v in videos]
    return render_template('index.html', videos=videos)

@app.route("/upload", methods=["POST"])
def upload():
    file = request.files.get("video")
    if not file or file.filename == "":
        flash("Файл не выбран.")
        return redirect(url_for("index"))
    if not allowed_file(file.filename):
        flash("Неподдерживаемый формат. Разрешены: " + ", ".join(sorted(ALLOWED_EXTENSIONS)))
        return redirect(url_for("index"))

    ext = file.filename.rsplit(".", 1)[1].lower()
    title = file.filename.rsplit(".", 1)[0]
    video_id = uuid.uuid4().hex[:10]
    stored_name = f"{video_id}.{ext}"  # безопасное имя (русские буквы не проблема)

    file.save(os.path.join(app.config["UPLOAD_FOLDER"], stored_name))

    db = load_db()
    db[video_id] = {"file": stored_name, "title": title}
    save_db(db)
    return redirect(url_for("index"))
    # return redirect(url_for("watch", video_id=video_id))


@app.route("/watch/<video_id>")
def watch(video_id):
    db = load_db()
    if video_id not in db:
        abort(404)
    return render_template(
        'watch_index.html', video=type("V", (), db[video_id]), video_id=video_id
    )

@app.route("/files/<path:filename>")
def serve_video(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


@app.route("/delete/<video_id>", methods=["POST"])
def delete(video_id):
    db = load_db()
    video = db.pop(video_id, None)
    if video:
        path = os.path.join(app.config["UPLOAD_FOLDER"], video["file"])
        if os.path.exists(path):
            os.remove(path)
        save_db(db)

    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)