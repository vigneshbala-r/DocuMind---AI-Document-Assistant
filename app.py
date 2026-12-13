
import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock

from flask import Flask, request, jsonify, render_template
from werkzeug.utils import secure_filename

from config import (
    UPLOAD_FOLDER,
    ALLOWED_EXTENSIONS,
    MAX_CONTENT_LENGTH
)

from assistant.pdf_processor import extract_pdf_text
from assistant.text_chunker import chunk_pages
from assistant.embedding_service import generate_chunk_embeddings
from assistant.faiss_store import (
    create_vector_index,
    save_vector_store,
    delete_vector_store
)
from assistant.rag_service import ask_question


# --------------------------------------------------
# FLASK CONFIGURATION
# --------------------------------------------------

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_PATH = Path(UPLOAD_FOLDER)

if not UPLOAD_PATH.is_absolute():
    UPLOAD_PATH = BASE_DIR / UPLOAD_PATH

UPLOAD_PATH.mkdir(parents=True, exist_ok=True)

DATABASE_PATH = BASE_DIR / "chat_history.db"


# --------------------------------------------------
# APPLICATION STATE
# --------------------------------------------------

active_document = None
document_lock = Lock()


# --------------------------------------------------
# DATABASE
# --------------------------------------------------

def get_db_connection():
    connection = sqlite3.connect(DATABASE_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database():
    with get_db_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                document_id TEXT,
                document_name TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                sources TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (conversation_id)
                    REFERENCES conversations(id)
                    ON DELETE CASCADE
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_messages_conversation
            ON messages(conversation_id)
        """)


def current_timestamp():
    return datetime.now(timezone.utc).isoformat()


def create_conversation_record():
    conversation_id = str(uuid.uuid4())
    timestamp = current_timestamp()

    document_id = None
    document_name = None

    if active_document:
        document_id = active_document["document_id"]
        document_name = active_document["filename"]

    with get_db_connection() as connection:
        connection.execute("""
            INSERT INTO conversations (
                id, title, document_id, document_name,
                created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            conversation_id,
            "New Chat",
            document_id,
            document_name,
            timestamp,
            timestamp
        ))

    return conversation_id


def save_message(conversation_id, role, content, sources=None):
    timestamp = current_timestamp()

    sources_json = json.dumps(sources or [])

    with get_db_connection() as connection:
        connection.execute("""
            INSERT INTO messages (
                conversation_id, role, content, sources, created_at
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            conversation_id,
            role,
            content,
            sources_json,
            timestamp
        ))

        connection.execute("""
            UPDATE conversations
            SET updated_at = ?
            WHERE id = ?
        """, (timestamp, conversation_id))


def public_conversation(row):
    return {
        "id": row["id"],
        "title": row["title"],
        "document_id": row["document_id"],
        "document_name": row["document_name"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"]
    }


# Create the database tables when the application starts.
initialize_database()


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower()
        in ALLOWED_EXTENSIONS
    )


def error_response(message, status_code=400):
    return jsonify({
        "success": False,
        "error": message
    }), status_code


def public_document(document):
    if document is None:
        return None

    return {
        "document_id": document["document_id"],
        "filename": document["filename"],
        "page_count": document["page_count"],
        "chunk_count": document["chunk_count"]
    }


# --------------------------------------------------
# HOME PAGE
# --------------------------------------------------

@app.route("/")
def home():
    return render_template("index.html")


# --------------------------------------------------
# UPLOAD DOCUMENT API
# --------------------------------------------------

@app.route("/api/upload", methods=["POST"])
def upload_document():

    global active_document

    if not document_lock.acquire(blocking=False):
        return error_response(
            "Another document operation is in progress. Please try again.",
            409
        )

    file_path = None
    upload_completed = False

    try:
        if "file" not in request.files:
            return error_response("No file was provided.")

        file = request.files["file"]

        if not file or file.filename == "":
            return error_response("Please select a PDF file.")

        if not allowed_file(file.filename):
            return error_response("Only PDF files are allowed.")

        filename = secure_filename(file.filename)

        if not filename:
            return error_response("Invalid filename.")

        document_id = str(uuid.uuid4())
        stored_filename = f"{document_id}_{filename}"
        file_path = UPLOAD_PATH / stored_filename

        file.save(str(file_path))

        if not file_path.exists() or file_path.stat().st_size == 0:
            raise ValueError("The uploaded file is empty.")

        with open(file_path, "rb") as pdf_file:
            if not pdf_file.read(5).startswith(b"%PDF-"):
                raise ValueError("The uploaded file is not a valid PDF.")

        extracted_data = extract_pdf_text(file_path)
        pages = extracted_data.get("pages", [])

        if not pages:
            raise ValueError("No readable text was found in this PDF.")

        chunks = chunk_pages(
            pages,
            chunk_size=1000,
            overlap=150
        )

        if not chunks:
            raise ValueError("Unable to create text chunks.")

        embedding_data = generate_chunk_embeddings(chunks)
        embeddings = embedding_data.get("embeddings")

        if embeddings is None or len(embeddings) == 0:
            raise ValueError("Unable to generate embeddings.")

        index = create_vector_index(embeddings)
        save_vector_store(index, chunks)

        old_document = active_document

        active_document = {
            "document_id": document_id,
            "filename": filename,
            "page_count": extracted_data["page_count"],
            "chunk_count": len(chunks),
            "file_path": str(file_path)
        }

        upload_completed = True

        if old_document:
            old_file_path = old_document.get("file_path")

            if old_file_path:
                old_path = Path(old_file_path)

                if old_path.exists() and old_path != file_path:
                    old_path.unlink()

        print("Document uploaded successfully:", filename)

        return jsonify({
            "success": True,
            "message": "Document uploaded and processed successfully!",
            "document": public_document(active_document)
        }), 200

    except Exception as error:
        print("DOCUMENT PROCESSING ERROR:", error)

        return error_response(
            "Unable to process the PDF. Please check the file and try again.",
            500
        )

    finally:
        if not upload_completed and file_path is not None:
            if file_path.exists():
                file_path.unlink()

        document_lock.release()


# --------------------------------------------------
# GET ACTIVE DOCUMENT API
# --------------------------------------------------

@app.route("/api/document", methods=["GET"])
def get_document():

    with document_lock:
        if active_document is None:
            return jsonify({
                "success": True,
                "document": None,
                "message": "No document uploaded yet."
            }), 200

        return jsonify({
            "success": True,
            "document": public_document(active_document)
        }), 200


# --------------------------------------------------
# DELETE DOCUMENT API
# --------------------------------------------------

@app.route("/api/document", methods=["DELETE"])
def remove_document():

    global active_document

    with document_lock:
        if active_document is None:
            return jsonify({
                "success": True,
                "message": "There is no active document to remove."
            }), 200

        try:
            delete_vector_store()

            file_path = active_document.get("file_path")

            if file_path:
                pdf_path = Path(file_path)

                if pdf_path.exists():
                    pdf_path.unlink()

            active_document = None

            print("Active document removed successfully!")

            return jsonify({
                "success": True,
                "message": "Document removed successfully."
            }), 200

        except Exception as error:
            print("DOCUMENT DELETE ERROR:", error)

            return error_response(
                "Unable to remove the document. Please try again.",
                500
            )


# --------------------------------------------------
# CREATE CONVERSATION API
# --------------------------------------------------

@app.route("/api/conversations", methods=["POST"])
def create_conversation():

    try:
        conversation_id = create_conversation_record()

        return jsonify({
            "success": True,
            "conversation_id": conversation_id,
            "message": "New conversation created."
        }), 201

    except Exception as error:
        print("CREATE CONVERSATION ERROR:", error)
        return error_response("Unable to create a conversation.", 500)


# --------------------------------------------------
# GET ALL CONVERSATIONS API
# --------------------------------------------------

@app.route("/api/conversations", methods=["GET"])
def get_conversations():

    try:
        with get_db_connection() as connection:
            rows = connection.execute("""
                SELECT *
                FROM conversations
                ORDER BY updated_at DESC
            """).fetchall()

        return jsonify({
            "success": True,
            "conversations": [
                public_conversation(row) for row in rows
            ]
        }), 200

    except Exception as error:
        print("GET CONVERSATIONS ERROR:", error)
        return error_response("Unable to load chat history.", 500)


# --------------------------------------------------
# GET ONE CONVERSATION AND ITS MESSAGES
# --------------------------------------------------

@app.route("/api/conversations/<conversation_id>", methods=["GET"])
def get_conversation(conversation_id):

    try:
        with get_db_connection() as connection:

            conversation = connection.execute("""
                SELECT *
                FROM conversations
                WHERE id = ?
            """, (conversation_id,)).fetchone()

            if conversation is None:
                return error_response("Conversation not found.", 404)

            messages = connection.execute("""
                SELECT id, role, content, sources, created_at
                FROM messages
                WHERE conversation_id = ?
                ORDER BY id ASC
            """, (conversation_id,)).fetchall()

        formatted_messages = []

        for message in messages:
            try:
                sources = json.loads(message["sources"] or "[]")
            except (json.JSONDecodeError, TypeError):
                sources = []

            formatted_messages.append({
                "id": message["id"],
                "role": message["role"],
                "content": message["content"],
                "sources": sources,
                "created_at": message["created_at"]
            })

        return jsonify({
            "success": True,
            "conversation": public_conversation(conversation),
            "messages": formatted_messages
        }), 200

    except Exception as error:
        print("GET CONVERSATION ERROR:", error)
        return error_response("Unable to load this conversation.", 500)


# --------------------------------------------------
# DELETE ONE CONVERSATION API
# --------------------------------------------------

@app.route("/api/conversations/<conversation_id>", methods=["DELETE"])
def delete_conversation(conversation_id):

    try:
        with get_db_connection() as connection:
            cursor = connection.execute("""
                DELETE FROM conversations
                WHERE id = ?
            """, (conversation_id,))

            if cursor.rowcount == 0:
                return error_response("Conversation not found.", 404)

        return jsonify({
            "success": True,
            "message": "Conversation deleted."
        }), 200

    except Exception as error:
        print("DELETE CONVERSATION ERROR:", error)
        return error_response("Unable to delete this conversation.", 500)


# --------------------------------------------------
# CHAT WITH DOCUMENT API
# --------------------------------------------------

@app.route("/api/chat", methods=["POST"])
def chat():

    with document_lock:

        if active_document is None:
            return error_response(
                "Please upload a PDF before asking questions.",
                400
            )

        data = request.get_json(silent=True) or {}

        question = data.get("question", "")
        conversation_id = data.get("conversation_id")

        if not isinstance(question, str):
            return error_response("Question must be text.")

        question = question.strip()

        if not question:
            return error_response("Please enter a question.")

        if len(question) > 5000:
            return error_response(
                "Question is too long. Maximum length is 5000 characters."
            )

        try:
            # Create a conversation automatically if one was not supplied.
            if not conversation_id:
                conversation_id = create_conversation_record()

            with get_db_connection() as connection:
                conversation = connection.execute("""
                    SELECT *
                    FROM conversations
                    WHERE id = ?
                """, (conversation_id,)).fetchone()

            if conversation is None:
                return error_response("Conversation not found.", 404)

            # Attach a previously empty conversation to the active PDF.
            if conversation["document_id"] is None:
                with get_db_connection() as connection:
                    connection.execute("""
                        UPDATE conversations
                        SET document_id = ?, document_name = ?
                        WHERE id = ?
                    """, (
                        active_document["document_id"],
                        active_document["filename"],
                        conversation_id
                    ))

            # Do not mix a conversation with a different PDF.
            elif conversation["document_id"] != active_document["document_id"]:
                return error_response(
                    "This conversation belongs to another PDF. "
                    "Upload that PDF again to continue this conversation, "
                    "or start a new chat for the current PDF.",
                    409
                )

            result = ask_question(
                question,
                top_k=3
            )

            answer = result["answer"]
            sources = result.get("sources", [])

            # Save both messages after the answer is generated successfully.
            save_message(
                conversation_id,
                "user",
                question
            )

            save_message(
                conversation_id,
                "assistant",
                answer,
                sources
            )

            # Use the first question as the conversation title.
            with get_db_connection() as connection:
                message_count = connection.execute("""
                    SELECT COUNT(*) AS total
                    FROM messages
                    WHERE conversation_id = ?
                """, (conversation_id,)).fetchone()["total"]

                if message_count == 2:
                    title = question[:55]

                    if len(question) > 55:
                        title += "..."

                    connection.execute("""
                        UPDATE conversations
                        SET title = ?, updated_at = ?
                        WHERE id = ?
                    """, (
                        title,
                        current_timestamp(),
                        conversation_id
                    ))

            return jsonify({
                "success": True,
                "conversation_id": conversation_id,
                "question": question,
                "answer": answer,
                "sources": sources
            }), 200

        except Exception as error:
            print("CHAT ERROR:", error)

            return error_response(
                "Unable to generate an answer. Please try again.",
                500
            )


# --------------------------------------------------
# FILE TOO LARGE ERROR
# --------------------------------------------------

@app.errorhandler(413)
def file_too_large(error):
    return error_response(
        "File is too large. Maximum upload size is 20 MB.",
        413
    )


# --------------------------------------------------
# GENERAL ERROR HANDLER
# --------------------------------------------------

@app.errorhandler(500)
def internal_server_error(error):
    return error_response(
        "An internal server error occurred.",
        500
    )


# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
