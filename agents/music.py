from smolagents import Model, ToolCallingAgent

from tools import KeylessWebSearchTool, calculate_playlist_length

# Read by the manager to decide when to call this agent
DESCRIPTION = (
    "Music specialist. Give it a party type (dinner, cocktail, birthday...) and ask "
    "for the ideal number of songs, a list of songs (title and artist), or both. "
    "Write the task as a full sentence, e.g. 'How many songs does a birthday party "
    "need? Suggest that many songs.'"
)

# Extra rules appended to this agent's system prompt
INSTRUCTIONS = (
    "Use calculate_playlist_length for the number of songs. "
    "Only search the web if the task explicitly asks for song suggestions; if it "
    "only asks how many songs, answer right after calculate_playlist_length. "
    "When suggesting songs, call web_search exactly once, then immediately call "
    "final_answer with the songs as 'Title - Artist', without duplicates. Prefer "
    "songs that appear in the results; if search is unavailable or the results "
    "have too few songs, complete the list from your own knowledge and say which "
    "songs come from the web and which from your own knowledge."
)


def build_music_agent(model: Model) -> ToolCallingAgent:
    """Helper agent that sizes and fills party playlists."""
    return ToolCallingAgent(
        # Fewer results keep each request under Groq's tokens-per-minute limit
        tools=[KeylessWebSearchTool(max_results=5), calculate_playlist_length],
        model=model,
        max_steps=3,
        name="music_agent",
        description=DESCRIPTION,
        instructions=INSTRUCTIONS,
    )
