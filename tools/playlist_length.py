from smolagents import tool


@tool
def calculate_playlist_length(party_type: str) -> int:
    """
    Calculate the ideal playlist length for a given type of party.
    Args:
        party_type (str): The type of party. Allowed values are:
                        - "dinner": An elegant dinner party.
                        - "cocktail": A cocktail party.
                        - "birthday": A birthday party.
    """
    songs_per_party = {"dinner": 10, "cocktail": 5, "birthday": 20}
    return songs_per_party.get(party_type.lower(), 15)  # 15 for any other party
