import sqlite3
from datetime import datetime, timezone
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)
DB_PATH = "cite_bethel.db"


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS preinscriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nom TEXT NOT NULL,
                prenom TEXT NOT NULL,
                date_naissance TEXT NOT NULL,
                section TEXT NOT NULL,
                classe TEXT NOT NULL,
                parent_nom TEXT NOT NULL,
                telephone TEXT NOT NULL,
                provenance TEXT,
                statut TEXT DEFAULT 'En attente',
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
             CREATE TABLE IF NOT EXISTS requetes_priere (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nom TEXT NOT NULL,
                telephone TEXT,
                sujet TEXT NOT NULL,
                statut TEXT DEFAULT 'Nouvelle',
                created_at TEXT NOT NULL
            )
        """)

@app.route("/api/prieres", methods=["POST"])
def create_priere():
        data = request.get_json(silent=True) or {}
        nom = (data.get("nom") or "Anonyme").strip()
        telephone = (data.get("telephone") or "").strip()
        sujet = (data.get("sujet") or "").strip()

        if not sujet:
            return jsonify({"error": "Le sujet de prière est obligatoire."}), 400

        with sqlite3.connect(DB_PATH) as conn:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO requetes_priere (nom, telephone, sujet, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (nom or "Anonyme", telephone, sujet, datetime.now(timezone.utc).isoformat()),
            )
            conn.commit()
            new_id = cur.lastrowid

        return jsonify({"message": "Requête de prière enregistrée", "id": new_id}), 201

@app.route("/api/prieres", methods=["GET"])
def list_prieres():
        with sqlite3.connect(DB_PATH) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT id, nom, telephone, sujet, statut, created_at FROM requetes_priere ORDER BY id DESC"
            ).fetchall()

        return jsonify([dict(r) for r in rows]), 200



@app.route("/")
def index():
    return render_template("index.html")


@app.route("/admin")
def admin_view():
    return render_template("admin.html")


@app.route("/api/preinscriptions", methods=["GET"])
def list_preinscriptions():
    section = request.args.get("section", "").strip()
    query = (
        "SELECT id, nom, prenom, date_naissance, section, classe, "
        "parent_nom, telephone, provenance, statut, created_at "
        "FROM preinscriptions"
    )
    params = []

    if section:
        query += " WHERE section = ?"
        params.append(section)

    query += " ORDER BY id DESC"

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(query, params).fetchall()

    return jsonify([dict(r) for r in rows]), 200


@app.route("/api/preinscriptions", methods=["POST"])
def create_preinscription():
    data = request.get_json(silent=True) or {}
    required = [
        "nom",
        "prenom",
        "date_naissance",
        "section",
        "classe",
        "parent_nom",
        "telephone",
    ]
    if not all(data.get(field) for field in required):
        return jsonify({"error": "Champs obligatoires manquants."}), 400

    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO preinscriptions
            (nom, prenom, date_naissance, section, classe, parent_nom, telephone, provenance, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["nom"].strip(),
                data["prenom"].strip(),
                data["date_naissance"].strip(),
                data["section"].strip(),
                data["classe"].strip(),
                data["parent_nom"].strip(),
                data["telephone"].strip(),
                (data.get("provenance") or "").strip(),
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        conn.commit()
        new_id = cur.lastrowid

    return jsonify({"message": "Pré-inscription enregistrée", "id": new_id}), 201


@app.route("/api/preinscriptions/<int:item_id>/statut", methods=["PATCH"])
def update_statut(item_id):
    data = request.get_json(silent=True) or {}
    nouveau_statut = (data.get("statut") or "").strip()
    if nouveau_statut not in ["En attente", "Validée", "Rejetée"]:
        return jsonify({"error": "Statut invalide."}), 400

    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(
            "UPDATE preinscriptions SET statut = ? WHERE id = ?",
            (nouveau_statut, item_id),
        )
        conn.commit()
        if cur.rowcount == 0:
            return jsonify({"error": "Dossier introuvable."}), 404

    return jsonify({"message": "Statut mis à jour", "id": item_id, "statut": nouveau_statut}), 200


init_db()

if __name__ == "__main__":
    app.run(debug=True)