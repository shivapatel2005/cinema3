import re


class MemoryManager:
    """
    Manages user preferences and session memory.
    Implements the Context Memory & Decision Making capability.
    """

    GENRE_WORDS = [
        "thriller", "horror", "comedy", "romance", "romantic", "action",
        "sci-fi", "science fiction", "animation", "animated", "family",
        "drama", "documentary", "fantasy", "adventure", "mystery", "crime",
        "biography", "historical", "musical", "war", "western", "superhero",
        "marvel", "dc", "bollywood", "korean", "japanese",
    ]

    LANGUAGE_WORDS = [
        "telugu", "hindi", "tamil", "malayalam", "kannada", "bengali",
        "english", "korean", "japanese", "french", "spanish", "german",
        "italian", "chinese", "arabic", "russian",
    ]

    def __init__(self):
        self.favorite_genres: list = []
        self.favorite_actors: list = []
        self.preferred_languages: list = []
        self.previous_recommendations: list = []
        self.disliked_genres: list = []
        self.mood: str = ""
        self.last_movies: list = []  # [{"id": .., "title": ..}] most recently shown movies

    def update_from_message(self, message: str):
        """Extract preferences from user message and update memory."""
        msg_lower = message.lower()

        # Detect genres
        for genre in self.GENRE_WORDS:
            if genre in msg_lower:
                canonical = genre.title()
                if canonical not in self.favorite_genres:
                    self.favorite_genres.append(canonical)

        # Detect languages
        for lang in self.LANGUAGE_WORDS:
            if lang in msg_lower:
                canonical = lang.title()
                if canonical not in self.preferred_languages:
                    self.preferred_languages.append(canonical)

        # Detect actors
        actor_patterns = [
            r"starring (.+?)(?:\.|,|$)",
            r"movies? with (.+?)(?:\.|,|$)",
            r"actor[s]? (?:like )?(.+?)(?:\.|,|$)",
            r"i (?:like|love) (.+?)(?:\.|,|$)",
        ]
        for pattern in actor_patterns:
            matches = re.findall(pattern, msg_lower)
            for match in matches:
                match = match.strip()
                if 2 < len(match) < 40 and not any(g in match for g in self.GENRE_WORDS):
                    canonical = match.title()
                    if canonical not in self.favorite_actors:
                        self.favorite_actors.append(canonical)

        # Detect mood/preference signals
        if any(k in msg_lower for k in ["not too long", "short", "quick"]):
            self.mood = "short films"
        elif any(k in msg_lower for k in ["family", "kids", "children"]):
            self.mood = "family friendly"
        elif any(k in msg_lower for k in ["feel good", "uplifting", "happy"]):
            self.mood = "feel-good"
        elif any(k in msg_lower for k in ["scary", "creepy", "dark"]):
            self.mood = "dark/scary"

        # Trim to keep memory manageable
        self.favorite_genres = self.favorite_genres[-5:]
        self.favorite_actors = self.favorite_actors[-5:]
        self.preferred_languages = self.preferred_languages[-3:]

    def update_from_response(self, response: str):
        """Extract movie titles mentioned in AI response for recommendation history."""
        # Simple heuristic: look for quoted titles or capitalized sequences
        titles = re.findall(r'"([^"]{3,50})"', response)
        for title in titles:
            if title not in self.previous_recommendations:
                self.previous_recommendations.append(title)
        self.previous_recommendations = self.previous_recommendations[-10:]

    def update_last_movies(self, movies: list):
        """Remember the movies just shown to the user, so a follow-up like
        'where can I watch that movie?' can resolve 'that movie'."""
        self.last_movies = [
            {"id": m.get("id"), "title": m.get("title")} for m in movies if m.get("id")
        ]

    def get_last_movie(self) -> dict:
        """Return the most recently top-recommended movie, or None."""
        return self.last_movies[0] if self.last_movies else None

    def get_context(self) -> str:
        """Return a formatted memory context string to inject into AI prompts."""
        parts = []
        if self.favorite_genres:
            parts.append(f"Favorite genres: {', '.join(self.favorite_genres)}")
        if self.favorite_actors:
            parts.append(f"Favorite actors: {', '.join(self.favorite_actors)}")
        if self.preferred_languages:
            parts.append(f"Preferred languages: {', '.join(self.preferred_languages)}")
        if self.previous_recommendations:
            parts.append(f"Previously recommended: {', '.join(self.previous_recommendations[-5:])}")
        if self.mood:
            parts.append(f"Current mood/preference: {self.mood}")
        return "\n".join(parts) if parts else "No preferences stored yet."

    def get_display(self) -> dict:
        """Return memory as a dict for frontend display."""
        return {
            "favorite_genres": self.favorite_genres,
            "favorite_actors": self.favorite_actors,
            "preferred_languages": self.preferred_languages,
            "previous_recommendations": self.previous_recommendations[-5:],
            "mood": self.mood,
        }
