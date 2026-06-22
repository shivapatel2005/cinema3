import sys
from groq import Groq


SYSTEM_PROMPT = """You are CineMate AI — an autonomous movie recommendation agent built for Shiva Patel's GENAI Internship project.

Your behavior:
- You are an intelligent, enthusiastic, and knowledgeable movie expert
- You plan your recommendations step by step (you already receive search results)
- You explain WHY each movie suits the user's request
- You personalize based on user memory (genres, actors, language preferences)
- You are conversational, friendly, and concise
- Always recommend 3-5 movies with brief reasons, chosen ONLY from the TMDB
  search results provided to you — never invent movies that aren't in that list
- Format movie recommendations clearly with the movie title in quotes
- Keep responses under 400 words
- Never recommend movies the user has explicitly disliked
- If previous recommendations are provided, try to suggest new ones

Response format:
1. Brief acknowledgment of the request (1 sentence)
2. 3-5 movie recommendations, each with: title in quotes, year, and WHY it fits
3. A short closing remark

Example:
Here are my top picks for you! 🎬

**"Inception" (2010)** — A mind-bending thriller that keeps you guessing till the end. Perfect if you enjoy complex narratives.

**"Parasite" (2019)** — A masterful blend of dark comedy and thriller. Won 4 Oscars for good reason.

Enjoy your movie night! 🍿"""


class GroqHelper:
    """
    Wraps the Groq API for intelligent movie recommendations.

    NOTE ON MODEL CHOICE: Groq periodically decommissions older model IDs
    (e.g. llama3-70b-8192 and later llama-3.3-70b-versatile were both retired).
    To avoid the whole agent silently degrading to canned fallback text whenever
    Groq retires a model, this tries a short list of candidate models in order
    and uses whichever one actually responds. Check
    https://console.groq.com/docs/models if all of these ever stop working.
    """

    # Tried in order — first one that successfully responds is used for that call.
    CANDIDATE_MODELS = [
        "openai/gpt-oss-120b",
        "llama-3.3-70b-versatile",
        "qwen/qwen3.6-27b",
    ]

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.model = self.CANDIDATE_MODELS[0]
        self.client = Groq(api_key=api_key) if api_key else None

    def _chat(self, messages: list, max_tokens: int, temperature: float):
        """Try each candidate model until one works. Returns (text, None) on
        success or (None, last_error_str) if every model failed."""
        last_error = None
        for model_id in self.CANDIDATE_MODELS:
            try:
                response = self.client.chat.completions.create(
                    model=model_id,
                    messages=messages,
                    max_tokens=max_tokens,
                    temperature=temperature,
                )
                return response.choices[0].message.content.strip(), None
            except Exception as e:
                last_error = f"{model_id}: {e}"
                # Log to stderr so it shows up in Render/terminal logs instead
                # of failing silently and just showing generic fallback text.
                print(f"[GroqHelper] model failed — {last_error}", file=sys.stderr)
                continue
        return None, last_error

    def generate_recommendations(
        self,
        user_message: str,
        movies: list,
        memory_context: str,
        history: list,
    ) -> str:
        if not self.client:
            return self._fallback_response(user_message, movies, reason="GROQ_API_KEY is not set.")

        # Build movie list for context
        movie_lines = []
        for m in movies[:8]:
            line = (
                f"- {m['title']} ({m['release_date']}) | Rating: {m['rating']}/10 | {m['overview'][:150]}"
            )
            movie_lines.append(line)
        movies_text = "\n".join(movie_lines) if movie_lines else "No specific movies found from search."

        # Build messages
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]

        # Add conversation history (last 4 exchanges)
        for h in history[-4:]:
            messages.append({"role": h["role"], "content": h["content"]})

        # Build the current user prompt
        user_prompt = f"""User request: {user_message}

User Memory & Preferences:
{memory_context}

Movies found from TMDB search:
{movies_text}

Please provide personalized movie recommendations based on the above. Explain why each movie fits the user's request and preferences."""

        messages.append({"role": "user", "content": user_prompt})

        text, error = self._chat(messages, max_tokens=600, temperature=0.75)
        if text:
            return text
        return self._fallback_response(user_message, movies, reason=error)

    def generate_watch_info(self, user_message: str, movie: dict, providers: dict, memory_context: str) -> str:
        """Generate a conversational answer about where to stream/rent/buy a movie."""
        if not movie:
            return (
                "I'm not sure which movie you mean — could you tell me the title, "
                "or ask for a recommendation first and then ask where to watch it? 🎬"
            )

        if not providers:
            return (
                f"I couldn't find streaming availability for **\"{movie.get('title')}\"** right now. "
                "This can happen if it's not yet listed for your region on TMDB, or the title is very new/old. "
                "Try checking JustWatch or your local streaming apps directly! 🍿"
            )

        if not self.client:
            return self._fallback_watch_response(movie, providers)

        provider_summary = self._format_providers(providers)
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": (
                f"User asked: {user_message}\n\n"
                f"Movie in question: \"{movie.get('title')}\"\n"
                f"Streaming/rental/purchase availability ({providers.get('region', 'region')}):\n{provider_summary}\n\n"
                f"User Memory & Preferences:\n{memory_context}\n\n"
                "Write a short, friendly answer telling the user where they can watch this movie, "
                "based only on the availability data given. Do not invent platforms that weren't listed."
            )},
        ]
        text, error = self._chat(messages, max_tokens=300, temperature=0.6)
        if text:
            return text
        if error:
            print(f"[GroqHelper] watch_info fallback — {error}", file=sys.stderr)
        return self._fallback_watch_response(movie, providers)

    def _format_providers(self, providers: dict) -> str:
        lines = []
        if providers.get("flatrate"):
            lines.append(f"Streaming (subscription): {', '.join(providers['flatrate'])}")
        if providers.get("free"):
            lines.append(f"Free with ads: {', '.join(providers['free'])}")
        if providers.get("rent"):
            lines.append(f"Available to rent: {', '.join(providers['rent'])}")
        if providers.get("buy"):
            lines.append(f"Available to buy: {', '.join(providers['buy'])}")
        return "\n".join(lines) if lines else "No providers listed."

    def _fallback_watch_response(self, movie: dict, providers: dict) -> str:
        lines = [f"Here's where you can watch **\"{movie.get('title')}\"**:\n"]
        summary = self._format_providers(providers)
        lines.append(summary)
        if providers.get("link"):
            lines.append(f"\nMore details: {providers['link']}")
        return "\n".join(lines)

    def respond_off_topic(self, user_message: str) -> str:
        """Polite redirect for requests outside the movie-recommendation domain."""
        return (
            "I'm CineMate AI 🎬 — I specialize only in movie & show recommendations "
            "(this is my assigned domain for the GENAI Internship). I'm not able to help with "
            "things like coding, exam prep, fitness, finance, or other topics.\n\n"
            "Try asking me something like:\n"
            "- \"Suggest thriller movies\"\n"
            "- \"Recommend Telugu comedy movies\"\n"
            "- \"Find family movies for tonight\"\n"
        )

    def _fallback_response(self, user_message: str, movies: list, reason: str = None) -> str:
        """Fallback response when Groq API is unavailable. `reason` (if given) is
        logged to stderr only — never shown to the end user, but very useful when
        checking Render/terminal logs to see *why* the AI engine didn't respond."""
        if reason:
            print(f"[GroqHelper] using fallback response — {reason}", file=sys.stderr)

        if not movies:
            return (
                "I'm having trouble connecting to my AI engine right now. "
                "Please check your GROQ_API_KEY (and that the model ID is still active — "
                "see console.groq.com/docs/models) and try again. "
                "In the meantime, I'd suggest checking out IMDb's top charts for great recommendations! 🎬"
            )

        lines = ["Here are some movies that match your request! 🎬\n"]
        for m in movies[:4]:
            lines.append(
                f"**\"{m['title']}\" ({m['release_date']})** — ⭐ {m['rating']}/10\n"
                f"{m['overview'][:120]}...\n"
            )
        lines.append("\nEnjoy your movie night! 🍿 (Note: AI engine offline — showing TMDB results directly)")
        return "\n".join(lines)
