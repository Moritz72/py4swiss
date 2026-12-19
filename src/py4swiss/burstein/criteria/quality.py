from py4swiss.burstein.player import Player, PlayerRole
from py4swiss.burstein.state import State
from py4swiss.dynamicuint import DynamicUint


class C5:
    """
    Implementation of the quality criterion C.5.

    FIDE handbook: "2 Pairing Criteria | 2.3 Quality Criteria | 2.3.1 [C5]"
    Maximise the number of pairs (equivalent to: minimise the number of outgoing floaters).
    """

    def __init__(self, state: State) -> None:
        """Initialize the instance."""
        # Since the weight for each pair will be at most 1, the number of residents in the bracket will always be
        # greater than the sum of all weights.
        self.shift = state.bracket_bits

    def get_weight(self, player_1: Player, player_2: Player, zero: DynamicUint) -> DynamicUint:
        """Return a weight of 1, if the given players are both residents, else 0."""
        weight = DynamicUint(zero)

        # Only pairings between residents count as pairs.
        if player_1.role != PlayerRole.RESIDENT or player_2.role != PlayerRole.RESIDENT:
            return weight

        weight |= 1

        return weight


class C6:
    """
    Implementation of the quality criterion C.6.

    FIDE handbook: "2. Pairing Criteria | 2.3 Quality Criteria | 2.3.2 [C6]"
    Minimise the scores (taken in descending order) of the outgoing floaters.
    """

    def __init__(self, state: State) -> None:
        """Initialize the instance."""
        # Since each occurrence of a score will be contained in at most one weight, the number of bits needed to
        # represent all such occurrences will always be greater than the sum of all weights in a round pairing.
        self.shift = state.resident_score_total_bits
        self._resident_score_bit_dict = state.resident_score_bit_dict

    def get_weight(self, player_1: Player, player_2: Player, zero: DynamicUint) -> DynamicUint:
        """
        Return a weight based on the scores of the given players.

        However, if one of them is not a resident, then a weight of 0 will be returned.
        """
        weight = DynamicUint(zero)

        # Only pairings of residents are considered.
        if player_1.role != PlayerRole.RESIDENT or player_2.role != PlayerRole.RESIDENT:
            return weight

        # The weight contains all 0s except for two 1s accounting for the scores of the player involved in thus pair.
        # Thus, in sum this choice of weights will maximize the score of players paired in the current bracket which
        # means the scores of outgoing floaters are minimized.
        weight += (zero | 1) << self._resident_score_bit_dict[player_1.points_with_acceleration]
        weight += (zero | 1) << self._resident_score_bit_dict[player_2.points_with_acceleration]

        return weight


class C7:
    """
    Implementation of the quality criterion C.7.

    FIDE handbook: "2. Pairing Criteria | 2.3 Quality Criteria | 2.3.3 [C.7]"
    Choose the outgoing floaters so that in the following bracket every criterion from [C1] to [C6] (see Articles 2.1 to
    2.3.2) is complied with.
    """

    def __init__(self, state: State) -> None:
        """Initialize the instance."""
        # See C.5 and C.6 for comparison.
        self.shift = state.lower_bits + state.resident_score_total_bits
        self._resident_score_total_bits = state.resident_score_total_bits
        self._resident_score_bit_dict = state.resident_score_bit_dict

    def get_weight(self, player_1: Player, player_2: Player, zero: DynamicUint) -> DynamicUint:
        """Return a weight based on the roles and scores of the given players."""
        weight = DynamicUint(zero)

        # Only pairings of a residents of the current or lower bracket are considered.
        if PlayerRole.NONE in (player_1.role, player_2.role):
            return weight

        # See C.5 for comparison.
        # This choice maxmimizes the number of pairs in the lower bracket in sum.
        weight |= int(player_1.role >= PlayerRole.LOWER and player_2.role == PlayerRole.LOWER)
        weight <<= self._resident_score_total_bits

        # See C.6 for comparison.
        # The weight contains all 0s except for a single 1 accounting for the score of the resident involved in thus
        # pair. Thus, in sum this choice of weights will maximize the score of outgoing floaters paired in the lower
        # bracket which means the scores of outgoing floaters in the lower bracket is minimized.
        if player_1.role == PlayerRole.RESIDENT and player_2.role == PlayerRole.LOWER:
            weight += (zero | 1) << self._resident_score_bit_dict[player_1.points_with_acceleration]
        elif player_2.role == PlayerRole.RESIDENT and player_1.role == PlayerRole.LOWER:
            weight += (zero | 1) << self._resident_score_bit_dict[player_2.points_with_acceleration]

        return weight


class C8:
    """
    Implementation of the quality criterion C.8.

    FIDE handbook: "2. Pairing Criteria | 2.3 Quality Criteria | 2.3.4 [C.8]"
    Minimise the number of players who do not get their colour preference.
    """

    def __init__(self, state: State) -> None:
        """Initialize the instance."""
        # See C.5.
        self.shift = state.bracket_bits

    def get_weight(self, player_1: Player, player_2: Player, zero: DynamicUint) -> DynamicUint:
        """
        Return a weight of 1 except for some special cases.

        Case 1: None of the given players are residents
        Case 2: Both players have the same color preference side
        """
        weight = DynamicUint(zero)

        # Only pairings between residents count as pairs.
        if player_1.role != PlayerRole.RESIDENT or player_2.role != PlayerRole.RESIDENT:
            return weight

        # There will be a player in a pair who does not get their color preference, if and only if both players in the
        # pair have the same color preference side. Furthermore, at least one player in each pair will get their color
        # preference. Thus, with this choice of weight, the maximum round pairing weight sum will minimize the number of
        # paired players that do not get their color preference.
        conflict = player_1.color_preference.side.conflicts(player_2.color_preference.side)
        weight |= int(not conflict)

        return weight
