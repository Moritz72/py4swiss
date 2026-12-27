from collections import defaultdict
from collections.abc import Iterator

from trfparse import Color, Player, Result, RoundResult
from trfparse.reader import DEFAULT_POINTS

from py4swiss.common.color_preference import ColorPreference, ColorPreferenceSide, ColorPreferenceStrength
from py4swiss.common.tournament import Tournament

_CODE_DICT = {
    Result.FORFEIT_WIN: "FW",
    Result.FORFEIT_LOSS: "FL",
    Result.HALF_POINT_BYE: "HPB",
    Result.FULL_POINT_BYE: "FPB",
    Result.PAIRING_ALLOCATED_BYE: "PAB",
    Result.ZERO_POINT_BYE: "ZPB",
}
PLAYED_RESULTS = {
    Result.UNRATED_WIN,
    Result.UNRATED_DRAW,
    Result.UNRATED_LOSS,
    Result.WIN,
    Result.DRAW,
    Result.LOSS,
}


def _scoring_code(round_result: RoundResult) -> str:
    """Return the XXS scoring code for a round result."""
    result = round_result.result

    if result is None:
        error_message = "Cannot determine scoring code for an empty result"
        raise ValueError(error_message)

    if result in (Result.WIN, Result.UNRATED_WIN):
        suffix = "W"
    elif result in (Result.DRAW, Result.UNRATED_DRAW):
        suffix = "D"
    elif result in (Result.LOSS, Result.UNRATED_LOSS):
        suffix = "L"
    else:
        return _CODE_DICT[result]

    if round_result.color is Color.WHITE:
        prefix = "W"
    elif round_result.color is Color.BLACK:
        prefix = "B"
    else:
        error_message = f"Missing colour for result {result.value!r}"
        raise ValueError(error_message)

    return prefix + suffix


def get_pairable_players(trf: Tournament, round_number: int) -> list[Player]:
    """Return all players to be paired in the given round."""
    round_byes = {bye.number for bye in trf.byes if bye.round_number == round_number}
    return [
        player for player in trf.players if len(player.rounds) == round_number - 1 and player.number not in round_byes
    ]


def get_round_points(trf: Tournament, round_result: RoundResult) -> int:
    """Return the points (x10) received by the given result."""
    code = _scoring_code(round_result)
    points = trf.scoring[code] if code in trf.scoring else DEFAULT_POINTS[code]
    return round(points * 10)


def get_color_preference(player: Player) -> tuple[ColorPreference, int, bool]:
    """Return the color preference and color difference of the given player."""
    # Dutch and Burstein use the exact same rules whilst Dubov deviates slightly.
    colors = [round_result.color for round_result in player.rounds if round_result.result in PLAYED_RESULTS]

    # FIDE handbook: "1.7 Colour Preference"
    # The colour preference is the colour that a player should ideally receive for the next game. It can be determined
    # for each player who has played at least one game.
    # 1.7.1 An absolute colour preference occurs when a player's colour difference is greater than +1 or less than -1,
    #       or when a player had the same colour in the two latest rounds they played. The preference is for White when
    #       the colour difference is less than -1 or when the last two games were played with Black. The preference is
    #       for Black when the colour difference is greater than +1, or when the last two games were played with White.
    # 1.7.2 A strong colour preference occurs when a player's colour difference is +1 (preference for Black) or -1
    #       (preference for White).
    # 1.7.3 A mild colour preference occurs when a player's colour difference is zero, the preference being to alternate
    #       the colour with respect to the previous game they played.
    # 1.7.4 Players who did not play any games have no colour preference (the preference of their opponents is granted).

    whites = colors.count(Color.WHITE)
    blacks = colors.count(Color.BLACK)
    difference = whites - blacks
    double = len(colors) > 1 and len(set(colors[-2:])) == 1

    if difference > 0:
        side = ColorPreferenceSide.BLACK
    elif difference < 0:
        side = ColorPreferenceSide.WHITE
    elif bool(colors):
        side = ColorPreferenceSide.WHITE if colors[-1] == Color.BLACK else ColorPreferenceSide.BLACK
    else:
        side = ColorPreferenceSide.NONE

    if abs(difference) > 1 or double:
        return ColorPreference(side=side, strength=ColorPreferenceStrength.ABSOLUTE), difference, double
    if abs(difference) == 1:
        return ColorPreference(side=side, strength=ColorPreferenceStrength.STRONG), difference, double
    if side != ColorPreferenceSide.NONE:
        return ColorPreference(side=side, strength=ColorPreferenceStrength.MILD), difference, double
    return ColorPreference(side=side, strength=ColorPreferenceStrength.NONE), difference, double


def iter_player_points(trf: Tournament, player: Player) -> Iterator[int]:
    """Yield the cumulative points (x10) of the given player after each round, including acceleration."""
    acceleration_by_round = defaultdict(int)

    for acceleration in trf.accelerations:
        if acceleration.number == player.number:
            round_number = acceleration.round_number
            acceleration_by_round[round_number] += round(acceleration.points * 10)

    points = 0

    for round_number, round_result in enumerate(player.rounds, start=1):
        yield points + acceleration_by_round[round_number]

        if round_result.result is not None:
            points += get_round_points(trf, round_result)

    yield points + acceleration_by_round[len(player.rounds) + 1]
