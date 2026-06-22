import os
import re
from flask import Flask, render_template, request, jsonify, session, send_from_directory
from dotenv import load_dotenv
from utils.planner import TaskPlanner
from utils.memory import MemoryManager
from utils.tmdb_api import TMDBClient
from utils.groq_helper import GroqHelper
import uuid

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", os.urandom(24))

ASSETS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")

# In-memory session store (keyed by session_id)
session_store = {}

def get_session_data(session_id):
    if session_id not in session_store:
        session_store[session_id] = {
            "memory": MemoryManager(),
            "history": []
        }
    return session_store[session_id]


@app.route("/")
def index():
    if "session_id" not in session:
        session["session_id"] = str(uuid.uuid4())
    return render_template("index.html")


@app.route("/assets/<path:filename>")
def assets(filename):
    return send_from_directory(ASSETS_DIR, filename)


@app.route("/api/chat", methods=["POST"])
def chat():
    try:
        data = request.get_json()
        user_message = data.get("message", "").strip()

        if not user_message:
            return jsonify({"error": "Empty message"}), 400

        session_id = session.get("session_id", str(uuid.uuid4()))
        session["session_id"] = session_id
        sess = get_session_data(session_id)
        memory: MemoryManager = sess["memory"]
        history: list = sess["history"]

        # Initialize helpers
        tmdb = TMDBClient(os.environ.get("TMDB_API_KEY", ""))
        groq = GroqHelper(os.environ.get("GROQ_API_KEY", ""))
        planner = TaskPlanner()

        # Step 1: Classify intent & plan
        intent = planner.detect_intent(user_message)
        steps = planner.plan(user_message, intent=intent)

        # Step 2: Update memory from user message (always — even off-topic turns
        # shouldn't pollute memory, but genre/actor mentions are still useful)
        if intent != "off_topic":
            memory.update_from_message(user_message)
        memory_context = memory.get_context()
        history_context = history[-6:] if len(history) >= 6 else history

        if intent == "off_topic":
            ai_response = groq.respond_off_topic(user_message)
            history.append({"role": "user", "content": user_message})
            history.append({"role": "assistant", "content": ai_response})
            return jsonify({
                "status": "success",
                "steps": steps,
                "movies": [],
                "response": ai_response,
                "memory": memory.get_display()
            })

        if intent == "watch_info":
            # Resolve "that movie" -> the last one we recommended this session.
            target_movie = memory.get_last_movie()
            if not target_movie:
                # Maybe they typed a specific title, e.g. "where can I watch Inception"
                guess_title = re.sub(
                    r"\b(where (can|do|could) i watch|how (can|do) i (watch|stream)|on what platform|which app|please|\?)\b",
                    "",
                    user_message.lower(),
                ).strip()
                found = tmdb.find_movie_by_title(guess_title) if guess_title else {}
                target_movie = found if found else None

            providers = {}
            movie_for_response = target_movie
            if target_movie and target_movie.get("id"):
                providers = tmdb.get_watch_providers(target_movie["id"])
            elif target_movie and not target_movie.get("id") and target_movie.get("title"):
                # last_movies entries store id + title already, but just in case
                found = tmdb.find_movie_by_title(target_movie["title"])
                if found:
                    movie_for_response = found
                    providers = tmdb.get_watch_providers(found["id"])

            ai_response = groq.generate_watch_info(user_message, movie_for_response, providers, memory_context)

            history.append({"role": "user", "content": user_message})
            history.append({"role": "assistant", "content": ai_response})

            return jsonify({
                "status": "success",
                "steps": steps,
                "movies": [movie_for_response] if movie_for_response and movie_for_response.get("poster") else [],
                "response": ai_response,
                "memory": memory.get_display()
            })

        # --- Default: recommendation flow ---

        # Step 3: Figure out genre IDs / language to search with.
        genre_ids = planner.extract_genre_ids(user_message)
        language_code = planner.extract_language_code(user_message)

        # If the user didn't specify a genre this turn (e.g. "recommend a movie
        # for tonight"), fall back to their remembered favorite genres — this is
        # what makes memory actually influence the recommendation.
        if not genre_ids and memory.favorite_genres:
            genre_lookup = {
                "Thriller": 53, "Horror": 27, "Comedy": 35, "Romance": 10749,
                "Action": 28, "Science Fiction": 878, "Animation": 16,
                "Family": 10751, "Drama": 18, "Documentary": 99, "Fantasy": 14,
                "Adventure": 12, "Mystery": 9648, "Crime": 80, "Musical": 10402,
                "War": 10752, "Western": 37, "Superhero": 28, "Marvel": 28, "Dc": 28,
            }
            genre_ids = [genre_lookup[g] for g in memory.favorite_genres if g in genre_lookup]

        search_query = planner.extract_search_query(user_message) if not genre_ids else ""

        # Step 4: Search TMDB
        movies_raw = tmdb.search_movies(query=search_query, genre_ids=genre_ids, language_code=language_code)

        # Step 5: Generate AI recommendations
        ai_response = groq.generate_recommendations(
            user_message=user_message,
            movies=movies_raw,
            memory_context=memory_context,
            history=history_context
        )

        # Step 6: Update memory from AI response + remember what was shown
        memory.update_from_response(ai_response)
        memory.update_last_movies(movies_raw)

        # Step 7: Update history
        history.append({"role": "user", "content": user_message})
        history.append({"role": "assistant", "content": ai_response})

        return jsonify({
            "status": "success",
            "steps": steps,
            "movies": movies_raw[:6],
            "response": ai_response,
            "memory": memory.get_display()
        })

    except Exception as e:
        return jsonify({
            "status": "error",
            "response": "I encountered an issue while processing your request. Please try again.",
            "error": str(e),
            "steps": ["🧠 Planning...", "❌ Error occurred"],
            "movies": [],
            "memory": {}
        }), 200


@app.route("/api/memory", methods=["GET"])
def get_memory():
    session_id = session.get("session_id")
    if not session_id or session_id not in session_store:
        return jsonify({"memory": {}})
    memory = session_store[session_id]["memory"]
    return jsonify({"memory": memory.get_display()})


@app.route("/api/clear", methods=["POST"])
def clear_session():
    session_id = session.get("session_id")
    if session_id and session_id in session_store:
        del session_store[session_id]
    session.clear()
    return jsonify({"status": "cleared"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
