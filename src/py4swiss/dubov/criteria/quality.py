from py4swiss.dubov.player import Player, PlayerRole
from py4swiss.dubov.state import State
from py4swiss.dynamicuint import DynamicUint


class C5:
    """
    Implementation of the quality criterion C.5.

    FIDE handbook: "2 Pairing Criteria | 2.3 Quality Criteria | 2.3.1 [C5]"
    Minimise the number of upfloaters.
    """

    def __init__(self, state: State) -> None:
        """Initialize the instance."""
        # Since the weight for each pair will be at most 1, the number of residents in the bracket will always be
        # greater than the sum of all weights.
        self.shift = state.bracket_bits

    def get_weight(self, player_1: Player, player_2: Player, zero: DynamicUint) -> DynamicUint:
        """Return a weight of 1, if the given players are both residents, else 0."""
        weight = DynamicUint(zero)

        # Only pairings involving residents count as pairs.
        if player_1.role == PlayerRole.LOWER:
            return weight

        # Pairings between residents require no upfloaters while any other pairings involving residents require exactly
        # one upfloater. Thus, with this choice of weight, the maximum round pairing weight sum will maximize the number
        # of pairs.
        weight |= int(player_2.role == PlayerRole.RESIDENT)

        return weight


class C6:
    """
    Implementation of the quality criterion C.6.

    FIDE handbook: "2. Pairing Criteria | 2.3 Quality Criteria | 2.3.2 [C6]"
    Minimise the score differences (taken in descending order) in the pairs involving upfloaters, i.e. maximise the
    scores (taken in ascending order) of the upfloaters.
    """

    def __init__(self, state: State) -> None:
        """Initialize the instance."""
        # Since each occurrence of a score difference will be contained in at most one weight, the number of bits needed
        # to represent all such occurrences will always be greater than the sum of all weights in a round pairing.
        self.shift = state.score_total_bits
        self._score_bit_dict = state.score_bit_dict

    def get_weight(self, player_1: Player, player_2: Player, zero: DynamicUint) -> DynamicUint:
        """
        Return a weight based on the score difference of the given players.

        However, if they are both residents or both non-residents, then a weight of 0 will be returned.
        """
        weight = DynamicUint(zero)

        # Only pairings involving residents count as pairs.
        if player_1.role == PlayerRole.LOWER:
            return weight

        if player_2.role == PlayerRole.RESIDENT:
            return weight

        # The weight contains all 0s except for possbily one 1 accounting for the introduced score difference by this
        # pair. Since the first player is always a resident, the score difference is determined by the score of the
        # second player. Thus, in sum this choice of weights will minimize the score difference of the full round
        # pairing.
        weight |= 1
        weight <<= self._score_bit_dict[player_2.points_with_acceleration]

        return weight


class C7:
    """
    Implementation of the quality criterion C.7.

    FIDE handbook: "2. Pairing Criteria | 2.3 Quality Criteria | 2.3.3 [C.7]"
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

        # Only pairings involving residents count as pairs.
        if player_1.role == PlayerRole.LOWER:
            return weight

        # There will be a player in a pair who does not get their color preference, if and only if both players in the
        # pair have the same color preference side. Furthermore, at least one player in each pair will get their color
        # preference. Thus, with this choice of weight, the maximum round pairing weight sum will minimize the number of
        # paired players that do not get their color preference.
        conflict = player_1.color_preference.side.conflicts(player_2.color_preference.side)
        weight |= int(not conflict)

        return weight


class C8:
    """
    Implementation of the quality criterion C.8.

    FIDE handbook: "2. Pairing Criteria | 2.3 Quality Criteria | 2.3.4 [C8]"
    Unless it is the last round, minimise the number of upfloaters who are maximum upfloaters (see Article 1.8)..
    """

    def __init__(self, state: State) -> None:
        """Initialize the instance."""
        # See C.5.
        self.shift = 0 if state.is_last_round else state.bracket_bits
        self._is_last_round = state.is_last_round

    def get_weight(self, player_1: Player, player_2: Player, zero: DynamicUint) -> DynamicUint:
        """
        Return a weight of 1 if all the following conditions hold (otherwise return a weight of 0).

        Conditon 1: One of the given players is a resident and the other one is not
        Conditon 2: The non-resident is not a maximum upfloater
        Conditon 3: The current round is not the last one
        """
        weight = DynamicUint(zero)

        if self._is_last_round:
            return weight

        # Only pairings involving residents count as pairs.
        if player_1.role == PlayerRole.LOWER:
            return weight

        # See C.5 for comparison.
        weight |= int(player_2.role != PlayerRole.RESIDENT and not player_2.is_maximum_upfloater)

        return weight


class C9:
    """
    Implementation of the quality criterion C.9.

    FIDE handbook: "2. Pairing Criteria | 2.3 Quality Criteria | 2.3.5 [C9]"
    Unless it is the last round, minimise the number of times a maximum upfloater is upfloated.
    """

    def __init__(self, state: State) -> None:
        """Initialize the instance."""
        self.shift = 0 if state.is_last_round else state.upfloat_total_bits
        self._upfloat_bit_dict = state.upfloat_bit_dict
        self._is_last_round = state.is_last_round

    def get_weight(self, player_1: Player, player_2: Player, zero: DynamicUint) -> DynamicUint:
        """
        Return a weight based on the number of times a maximum upfloater was upfloated.

        Note, however, that if any of the following conditions is not fullfilled, a weight of 0 is returned instead.

        Conditon 1: One of the given players is a resident and the other one is not
        Conditon 2: The non-resident is a maximum upfloater
        Conditon 3: The current round is not the last one
        """
        weight = DynamicUint(zero)

        if self._is_last_round:
            return weight

        # Only pairings involving residents count as pairs.
        if player_1.role == PlayerRole.LOWER:
            return weight

        if player_2.role == PlayerRole.RESIDENT or not player_2.is_maximum_upfloater:
            return weight

        # See C.6 for comparison
        weight |= 1
        weight <<= self._upfloat_bit_dict[player_2.upfloats]

        return weight


class C10:
    """
    Implementation of the quality criterion C.10.

    FIDE handbook: "2. Pairing Criteria | 2.3 Quality Criteria | 2.3.6 [C.10]"
    Unless it is the last round, minimise the number of upfloaters who upfloated in the previous round.
    """

    def __init__(self, state: State) -> None:
        """Initialize the instance."""
        # See C.5.
        self.shift = 0 if state.is_first_round or state.is_last_round else state.bracket_bits
        self._is_first_round = state.is_first_round
        self._is_last_round = state.is_last_round

    def get_weight(self, player_1: Player, player_2: Player, zero: DynamicUint) -> DynamicUint:
        """
        Return a weight based on the number of times a maximum upfloater was upfloated.

        Note, however, that if any of the following conditions is not fullfilled, a weight of 0 is returned instead.

        Condition 1: One of the given players is a resident and the other one is not
        Condition 2: The non-resident was not upfloated in the previous round
        Condition 3: The current round is not the last one
        """
        weight = DynamicUint(zero)

        if self._is_first_round or self._is_last_round:
            return weight

        # Only pairings involving residents count as pairs.
        if player_1.role == PlayerRole.LOWER:
            return weight

        if player_2.role == PlayerRole.RESIDENT:
            return weight

        # See C.5 for comparison.
        weight |= int(not player_2.previous_upfloat)

        return weight
