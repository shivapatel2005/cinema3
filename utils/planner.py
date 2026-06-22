import re


class TaskPlanner:
    """
    Breaks user requests into logical steps, classifies intent, and extracts
    TMDB-ready search parameters (genre IDs, language code, or a lookup title).
    Implements the Multi-Step Task Planning & Execution capability.
    """

    # Display name (for steps/UI) -> set of keywords that trigger it
    GENRE_KEYWORDS = {
        "thriller": "thriller",
        "horror": "horror",
        "comedy": "comedy",
        "romantic": "romance",
        "romance": "romance",
        "action": "action",
        "sci-fi": "science fiction",
        "science fiction": "science fiction",
        "animation": "animation",
        "animated": "animation",
        "family": "family",
        "drama": "drama",
        "documentary": "documentary",
        "fantasy": "fantasy",
        "adventure": "adventure",
        "mystery": "mystery",
        "crime": "crime",
        "musical": "music",
        "war": "war",
        "western": "western",
        "superhero": "superhero",
        "marvel": "marvel",
        "dc": "dc comics",
    }

    # Maps the same keywords straight to TMDB genre IDs (see tmdb_api.GENRE_IDS)
    GENRE_TMDB_IDS = {
        "thriller": 53, "horror": 27, "comedy": 35, "romantic": 10749,
        "romance": 10749, "action": 28, "sci-fi": 878, "science fiction": 878,
        "animation": 16, "animated": 16, "family": 10751, "drama": 18,
        "documentary": 99, "fantasy": 14, "adventure": 12, "mystery": 9648,
        "crime": 80, "musical": 10402, "war": 10752, "western": 37,
        "superhero": 28, "marvel": 28, "dc": 28,
    }

    LANGUAGE_KEYWORDS = {
        "telugu": "te", "hindi": "hi", "tamil": "ta", "bollywood": "hi",
        "korean": "ko", "japanese": "ja", "french": "fr", "spanish": "es",
        "malayalam": "ml", "kannada": "kn", "english": "en",
    }

    WATCH_PATTERNS = [
        r"where (can|do|could) i watch",
        r"where to watch",
        r"how (can|do) i (watch|stream)",
        r"is it (on|available on)",
        r"which (app|platform|service)",
        r"stream(ing)? (it|this|that)",
        r"watch (it|this|that)( movie)?\b",
    ]

    # Keywords that signal the request belongs to a DIFFERENT internship domain
    # (coding, exams, fitness, finance, etc.) rather than movies — used to keep
    # the agent within its assigned domain per the milestone rules.
    OFF_TOPIC_KEYWORDS = {
        "coding": ["debug", "fix this code", "python error", "javascript error",
                   "stack trace", "compile error", "write a function", "syntax error"],
        "exam_prep": ["exam preparation", "study schedule", "study plan", "syllabus",
                      "mock test", "exam tips", "revision plan"],
        "fitness": ["workout plan", "workout schedule", "gym routine", "calorie count",
                    "diet plan", "exercise routine"],
        "finance": ["budget plan", "savings goal", "exchange rate", "stock price",
                    "investment advice", "currency conversion"],
        "recipe": ["recipe for", "how to cook", "ingredients for", "meal plan"],
        "career": ["resume tips", "interview questions", "job market", "career roadmap"],
        "legal": ["legal advice", "court case", "file a case", "legal process"],
        "weather": ["weather forecast", "temperature today", "weather in"],
        "news": ["latest news", "news headlines", "summarize this article"],
        "language_learning": ["learn french", "learn spanish", "vocabulary practice",
                               "word definition", "translate this"],
    }

    MOVIE_SIGNAL_WORDS = [
        "movie", "movies", "film", "films", "cinema", "watch", "stream",
        "actor", "actress", "director", "genre", "netflix", "tmdb",
        "bollywood", "tollywood", "hollywood", "trailer", "show", "series",
    ]

    def detect_intent(self, user_message: str) -> str:
        """
        Classify the request as:
          - 'off_topic'  : belongs to a different domain (coding, exams, etc.)
          - 'watch_info' : asking where/how to watch a previously recommended movie
          - 'recommend'  : the default — wants movie recommendations
        """
        message_lower = user_message.lower()

        has_movie_signal = any(w in message_lower for w in self.MOVIE_SIGNAL_WORDS)
        has_genre_signal = any(k in message_lower for k in self.GENRE_TMDB_IDS)

        if not has_movie_signal and not has_genre_signal:
            for keywords in self.OFF_TOPIC_KEYWORDS.values():
                if any(k in message_lower for k in keywords):
                    return "off_topic"

        if any(re.search(p, message_lower) for p in self.WATCH_PATTERNS):
            return "watch_info"

        return "recommend"

    def plan(self, user_message: str, intent: str = None) -> list:
        """Generate a list of visible planning steps based on user message + intent."""
        message_lower = user_message.lower()
        intent = intent or self.detect_intent(user_message)
        steps = ["🧠 Planning your request..."]

        if intent == "off_topic":
            steps.append("🔍 Checking if this is a movie-related request...")
            steps.append("🚫 Outside my movie-recommendation domain")
            steps.append("✅ Responding with scope explanation")
            return steps

        if intent == "watch_info":
            steps.append("🔍 Identifying which movie you mean...")
            steps.append("📺 Looking up streaming availability...")
            steps.append("✅ Watch info ready!")
            return steps

        # Default: recommendation flow
        if any(k in message_lower for k in ["recommend", "suggest", "find", "show", "give"]):
            steps.append("🔍 Identifying your movie preferences...")
        else:
            steps.append("🔍 Analyzing your request...")

        detected = [g for k, g in self.GENRE_KEYWORDS.items() if k in message_lower]
        if detected:
            steps.append(f"🎭 Detected genre/language: {', '.join(set(detected))}")
        elif any(k in message_lower for k in ["tonight", "today", "now", "something to watch"]):
            steps.append("💭 No genre specified — using your remembered preferences...")

        steps.append("🎬 Searching TMDB movie database...")
        steps.append("🤖 Generating personalized recommendations with AI...")

        if any(k in message_lower for k in ["i like", "i love", "my favorite", "i prefer", "i enjoy"]):
            steps.append("💾 Updating your preference memory...")

        steps.append("✅ Recommendations ready!")
        return steps

    def extract_genre_ids(self, user_message: str) -> list:
        """Return TMDB genre IDs detected directly in the message (no duplicates, order preserved)."""
        message_lower = user_message.lower()
        ids = []
        for keyword, genre_id in self.GENRE_TMDB_IDS.items():
            if keyword in message_lower and genre_id not in ids:
                ids.append(genre_id)
        return ids

    def extract_language_code(self, user_message: str) -> str:
        """Return an ISO 639-1 language code if a language/region was mentioned."""
        message_lower = user_message.lower()
        for keyword, code in self.LANGUAGE_KEYWORDS.items():
            if keyword in message_lower:
                return code
        return None

    def extract_search_query(self, user_message: str) -> str:
        """Extract a free-text TMDB search query — used only when no genre is detected
        (e.g. 'movies like Inception')."""
        message_lower = user_message.lower()

        title_patterns = [
            r"movies? like (.+)",
            r"similar to (.+)",
            r"recommend (.+) movies?",
            r"find (.+) movies?",
            r"show me (.+) movies?",
            r"suggest (.+) movies?",
        ]
        for pattern in title_patterns:
            match = re.search(pattern, message_lower)
            if match:
                candidate = match.group(1).strip()
                candidate = re.sub(r"\b(some|me|good|great|best|top|please|a few|more)\b", "", candidate).strip()
                if candidate:
                    return candidate

        return ""
