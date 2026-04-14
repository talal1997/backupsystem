from __future__ import annotations

import mimetypes
import os
import secrets
from io import BytesIO
from pathlib import Path

from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    url_for,
)

from .crypto_utils import decrypt_bytes, encrypt_bytes, get_or_create_kdf_salt, utc_now_iso, _derive_key
from .db import get_db


bp = Blueprint("main", __name__)


def _encryption_key() -> bytes:
    db = get_db(current_app)
    salt = get_or_create_kdf_salt(db)
    return _derive_key(current_app.config["BACKUP_MASTER_PASSWORD"], salt)


def _storage_path(stored_name: str) -> Path:
    return Path(current_app.config["STORAGE_DIR"]) / stored_name


@bp.get("/")
def index() -> str:
    db = get_db(current_app)
    files = db.execute(
        "SELECT id, original_name, size_bytes, uploaded_at, share_token FROM files ORDER BY id DESC"
    ).fetchall()
    return render_template("index.html", files=files, master_set=bool(current_app.config["BACKUP_MASTER_PASSWORD"]))


@bp.post("/upload")
def upload() -> Response:
    if "file" not in request.files:
        flash("Файл не выбран", "error")
        return redirect(url_for("main.index"))

    f = request.files["file"]
    if not f or not f.filename:
        flash("Файл не выбран", "error")
        return redirect(url_for("main.index"))

    data = f.read()
    if data is None:
        data = b""

    key = _encryption_key()
    original_name = os.path.basename(f.filename)
    content_type = f.mimetype or mimetypes.guess_type(original_name)[0]

    stored_name = secrets.token_urlsafe(24)
    nonce, ciphertext = encrypt_bytes(data, key=key, aad=original_name.encode("utf-8"))
    _storage_path(stored_name).write_bytes(ciphertext)

    db = get_db(current_app)
    db.execute(
        """
        INSERT INTO files(original_name, content_type, size_bytes, stored_name, nonce, uploaded_at)
        VALUES(?, ?, ?, ?, ?, ?)
        """,
        (original_name, content_type, len(data), stored_name, nonce, utc_now_iso()),
    )
    db.commit()

    flash("Загружено и зашифровано", "ok")
    return redirect(url_for("main.index"))


@bp.get("/file/<int:file_id>/download")
def download(file_id: int) -> Response:
    db = get_db(current_app)
    row = db.execute("SELECT * FROM files WHERE id = ?", (file_id,)).fetchone()
    if not row:
        abort(404)

    key = _encryption_key()
    ciphertext = _storage_path(row["stored_name"]).read_bytes()
    plaintext = decrypt_bytes(ciphertext, key=key, nonce=bytes(row["nonce"]), aad=row["original_name"].encode("utf-8"))

    return send_file(
        BytesIO(plaintext),
        as_attachment=True,
        download_name=row["original_name"],
        mimetype=row["content_type"] or "application/octet-stream",
        etag=False,
        last_modified=None,
        conditional=False,
        max_age=0,
    )


@bp.post("/file/<int:file_id>/delete")
def delete(file_id: int) -> Response:
    db = get_db(current_app)
    row = db.execute("SELECT stored_name FROM files WHERE id = ?", (file_id,)).fetchone()
    if not row:
        abort(404)

    try:
        _storage_path(row["stored_name"]).unlink(missing_ok=True)
    except TypeError:
        # Python < 3.8 compatibility (just in case)
        p = _storage_path(row["stored_name"])
        if p.exists():
            p.unlink()

    db.execute("DELETE FROM files WHERE id = ?", (file_id,))
    db.commit()
    flash("Удалено", "ok")
    return redirect(url_for("main.index"))


@bp.post("/file/<int:file_id>/share")
def share(file_id: int) -> Response:
    db = get_db(current_app)
    row = db.execute("SELECT id, share_token FROM files WHERE id = ?", (file_id,)).fetchone()
    if not row:
        abort(404)

    token = row["share_token"] or secrets.token_urlsafe(24)
    db.execute(
        "UPDATE files SET share_token = ?, share_created_at = COALESCE(share_created_at, ?) WHERE id = ?",
        (token, utc_now_iso(), file_id),
    )
    db.commit()
    flash("Ссылка создана", "ok")
    return redirect(url_for("main.index"))


@bp.get("/s/<token>")
def shared_download(token: str) -> Response:
    db = get_db(current_app)
    row = db.execute("SELECT * FROM files WHERE share_token = ?", (token,)).fetchone()
    if not row:
        abort(404)

    key = _encryption_key()
    ciphertext = _storage_path(row["stored_name"]).read_bytes()
    plaintext = decrypt_bytes(ciphertext, key=key, nonce=bytes(row["nonce"]), aad=row["original_name"].encode("utf-8"))

    return send_file(
        BytesIO(plaintext),
        as_attachment=True,
        download_name=row["original_name"],
        mimetype=row["content_type"] or "application/octet-stream",
        etag=False,
        last_modified=None,
        conditional=False,
        max_age=0,
    )


