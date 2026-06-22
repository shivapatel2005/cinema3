import requests


TMDB_BASE = "https://api.themoviedb.org/3"
POSTER_BASE = "https://image.tmdb.org/t/p/w500"


class TMDBClient:
    """
    Wraps The Movie Database (TMDB) API for movie search, genre discovery,
    and watch-provider lookup. Implements the Tool/API Integration capability.
    """

    # TMDB's official genre IDs (movie list)
    GENRE_IDS = {
        "action": 28, "adventure": 12, "animation": 16, "comedy": 35,
        "crime": 80, "documentary": 99, "drama": 18, "family": 10751,
        "fantasy": 14, "history": 36, "horror": 27, "music": 10402,
        "musical": 10402, "mystery": 9648, "romance": 10749,
        "science fiction": 878, "sci-fi": 878, "thriller": 53, "war": 10752,
        "western": 37, "superhero": 28, "marvel": 28, "dc comics": 28,
    }

    # Common language name -> ISO 639-1 code, for with_original_language filter
    LANGUAGE_CODES = {
        "telugu": "te", "hindi": "hi", "tamil": "ta", "malayalam": "ml",
        "kannada": "kn", "bengali": "bn", "english": "en", "korean": "ko",
        "japanese": "ja", "french": "fr", "spanish": "es", "german": "de",
        "italian": "it", "chinese": "zh", "bollywood": "hi",
    }

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.timeout = 8

    def _get(self, endpoint: str, params: dict) -> dict:
        params["api_key"] = self.api_key
        try:
            resp = requests.get(
                f"{TMDB_BASE}{endpoint}",
                params=params,
                timeout=self.timeout
            )
            resp.raise_for_status()
            return resp.json()
        except requests.exceptions.RequestException:
            return {}

    def search_movies(self, query: str = "", genre_ids: list = None, language_code: str = None, page: int = 1) -> list:
        """
        Find movies relevant to the request.

        - If genre_ids are supplied (e.g. detected from "thriller", "action sci-fi"),
          use /discover/movie sorted by popularity — this is what actually returns
          genre-matching results, unlike a plain title text search.
        - Otherwise fall back to a free-text title search (e.g. "movies like Inception").
        - If everything comes back empty, fall back to globally popular movies so the
          agent always has *something* to recommend, never a crash.
        """
        if not self.api_key:
            return self._fallback_movies()

        results = []

        if genre_ids:
            discover_params = {
                "with_genres": ",".join(str(g) for g in genre_ids),
                "sort_by": "popularity.desc",
                "page": page,
                "include_adult": False,
            }
            if language_code:
                discover_params["with_original_language"] = language_code
            data = self._get("/discover/movie", discover_params)
            results = data.get("results", [])

        if not results and query:
            data = self._get("/search/movie", {"query": query, "page": page, "include_adult": False})
            results = data.get("results", [])

        # Fallback to popular if nothing matched
        if not results:
            data = self._get("/movie/popular", {"page": 1})
            results = data.get("results", [])

        formatted = [self._format_movie(m) for m in results if m.get("poster_path")][:8]

        # Final safety net: API key invalid/expired or network unreachable
        if not formatted:
            return self._fallback_movies()

        return formatted

    def find_movie_by_title(self, title: str) -> dict:
        """Look up a single specific movie by name (used for 'where can I watch X' lookups)."""
        if not self.api_key or not title:
            return {}
        data = self._get("/search/movie", {"query": title, "page": 1, "include_adult": False})
        results = data.get("results", [])
        if not results:
            return {}
        return self._format_movie(results[0])

    def get_watch_providers(self, movie_id, regions: list = None) -> dict:
        """
        Fetch streaming/rental/purchase availability for a movie.
        Tries each region in order (default: India then US) since TMDB's
        watch-provider data is region-specific, and returns the first match.
        """
        if not self.api_key or not movie_id:
            return {}
        data = self._get(f"/movie/{movie_id}/watch/providers", {})
        by_region = data.get("results", {})
        if not by_region:
            return {}

        for region in (regions or ["IN", "US"]):
            region_data = by_region.get(region)
            if region_data:
                return {
                    "region": region,
                    "link": region_data.get("link", ""),
                    "flatrate": [p["provider_name"] for p in region_data.get("flatrate", [])],
                    "rent": [p["provider_name"] for p in region_data.get("rent", [])],
                    "buy": [p["provider_name"] for p in region_data.get("buy", [])],
                    "free": [p["provider_name"] for p in region_data.get("free", [])],
                }
        return {}

    def get_popular(self, page: int = 1) -> list:
        """Fetch popular movies."""
        if not self.api_key:
            return self._fallback_movies()
        data = self._get("/movie/popular", {"page": page})
        results = data.get("results", [])
        return [self._format_movie(m) for m in results if m.get("poster_path")][:8]

    def get_by_genre(self, genre_id: int, page: int = 1) -> list:
        """Fetch movies by TMDB genre ID."""
        if not self.api_key:
            return self._fallback_movies()
        data = self._get("/discover/movie", {
            "with_genres": genre_id,
            "sort_by": "popularity.desc",
            "page": page,
            "include_adult": False,
        })
        results = data.get("results", [])
        return [self._format_movie(m) for m in results if m.get("poster_path")][:8]

    def _format_movie(self, m: dict) -> dict:
        poster = m.get("poster_path")
        return {
            "id": m.get("id"),
            "title": m.get("title", "Unknown Title"),
            "poster": f"{POSTER_BASE}{poster}" if poster else "",
            "rating": round(m.get("vote_average", 0), 1),
            "release_date": m.get("release_date", "N/A")[:4] if m.get("release_date") else "N/A",
            "overview": m.get("overview", "No overview available.")[:300],
            "popularity": m.get("popularity", 0),
            "vote_count": m.get("vote_count", 0),
        }

    def _fallback_movies(self) -> list:
        """Return hardcoded fallback when API key is missing."""
        return [
            {
                "id": 1,
                "title": "Inception",
                "poster": "",
                "rating": 8.8,
                "release_date": "2010",
                "overview": "A thief who steals corporate secrets through the use of dream-sharing technology.",
                "popularity": 100,
                "vote_count": 30000,
            },
            {
                "id": 2,
                "title": "The Dark Knight",
                "poster": "",
                "rating": 9.0,
                "release_date": "2008",
                "overview": "Batman raises the stakes in his war on crime with the help of Lt. Jim Gordon and DA Harvey Dent.",
                "popularity": 99,
                "vote_count": 28000,
            },
            {
                "id": 3,
                "title": "Interstellar",
                "poster": "",
                "rating": 8.6,
                "release_date": "2014",
                "overview": "A team of explorers travel through a wormhole in space in an attempt to ensure humanity's survival.",
                "popularity": 98,
                "vote_count": 25000,
            },
        ]
