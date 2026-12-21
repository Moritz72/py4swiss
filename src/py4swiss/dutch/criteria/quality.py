from py4swiss.common import Float
from py4swiss.common.color_preference import ColorPreferenceStrength
from py4swiss.dutch.player import Player, PlayerRole
from py4swiss.dutch.state import State
from py4swiss.dynamicuint import DynamicUint


class C5:
    """
    Implementation of the quality criterion C.5.

    FIDE handbook: "2.3 PAB Criterion | 2.3.1"
    Minimise the score of the assignee of the pairing-allocated-bye.
    """

    def __init__(self, state: State) -> None:
        """Initialize the instance."""
        self.shift = state.total_bits
        self._bye_score = state.bye_score

    def get_weight(self, player_1: Player, player_2: Player, zero: DynamicUint) -> DynamicUint:
        """Return a weight of 1 plus the number of given players which can not receive the pairing-allocated bye."""
        weight = DynamicUint(zero)

        # Any pair counts towards completing the round pairing. Additionally, pairing players who must not receive the
        # pairing-allocated bye is preferred, so that the unpaired player is a valid bye assignee.
        weight |= 1
        for player in (player_1, player_2):
            too_high = self._bye_score is not None and player.points_with_acceleration > self._bye_score
            weight += zero | int(player.bye_received or too_high)

        return weight


class C6:
    """
    Implementation of the quality criterion C.6.

    FIDE handbook: "2.4 Quality Criteria | 2.4.1"
    Minimise the number of downfloaters (equivalent to: maximise the number of pairs).
    """

    def __init__(self, state: State) -> None:
        """Initialize the instance."""
        self.shift = state.bracket_bits

    def get_weight(self, player_1: Player, player_2: Player, zero: DynamicUint) -> DynamicUint:  # noqa: ARG002
        """Return a weight of 1, if both players are either MDPs or residents, else 0."""
        weight = DynamicUint(zero)

        # Only pairings between MDPs or residents count.
        if player_2.role <= PlayerRole.LOWER:
            return weight

        weight |= 1

        return weight


class C7:
    """
    Implementation of the quality criterion C.7.

    FIDE handbook: "2.4 Quality Criteria | 2.4.2"
    Minimise the scores (taken in descending order) of the downfloaters.
    """

    def __init__(self, state: State) -> None:
        """Initialize the instance."""
        self.shift = state.score_total_bits
        self._score_bit_dict = state.score_bit_dict

    def get_weight(self, player_1: Player, player_2: Player, zero: DynamicUint) -> DynamicUint:
        """Return a weight counting the score of the higher ranked player as paired."""
        weight = DynamicUint(zero)

        # Only pairings between MDPs or residents count.
        if player_2.role <= PlayerRole.LOWER:
            return weight

        weight += (zero | 1) << self._score_bit_dict[player_1.points_with_acceleration]

        return weight


class C8:
    """
    Implementation of the quality criterion C.8.

    FIDE handbook: "2.4 Quality Criteria | 2.4.3"
    Choose the set of downfloaters so that in the following bracket every criterion from [C1] to [C7] (see Articles 2.1
    to 2.4.2) is complied with.
    """

    def __init__(self, state: State) -> None:
        """Initialize the instance."""
        self.shift = state.bracket_bits + state.score_total_bits
        self._score_total_bits = state.score_total_bits
        self._score_bit_dict = state.score_bit_dict

    def get_weight(self, player_1: Player, player_2: Player, zero: DynamicUint) -> DynamicUint:
        """Return a weight for pairs within the next bracket, containing both their number and their scores."""
        weight = DynamicUint(zero)

        # Only pairings whose lower ranked player is in the next bracket count.
        if player_2.role != PlayerRole.LOWER:
            return weight

        weight |= 1
        weight <<= self._score_total_bits
        weight += (zero | 1) << self._score_bit_dict[player_1.points_with_acceleration]

        return weight


class C9:
    """
    Implementation of the quality criterion C.9.

    FIDE handbook: "2.4 Quality Criteria | 2.4.4"
    Minimise the number of unplayed games of the assignee of the pairing-allocated-bye.

    Note: Apply to brackets that downfloat exactly one player, who will end up receiving the pairing-allocated bye.
    """

    def __init__(self, state: State) -> None:
        """Initialize the instance."""
        self.shift = state.unplayed_games_total_bits
        self._unplayed_games_bit_dict = state.unplayed_games_bit_dict
        self._bye_score = state.bye_score
        # Retain a reference to detect when the only downfloat will be the bye assignee.
        self._state = state

    def get_weight(self, player_1: Player, player_2: Player, zero: DynamicUint) -> DynamicUint:
        """Return the sum of the ranks of the given players who could receive the pairing-allocated bye."""
        weight = DynamicUint(zero)

        # Only if the only downfloat is the bye assignee.
        if not self._state.is_bye_only_downfloat:
            return weight

        for player in (player_1, player_2):
            if player.points_with_acceleration == self._bye_score:
                weight += (zero | 1) << self._unplayed_games_bit_dict[len(player.opponents)]

        return weight


class C10:
    """
    Implementation of the quality criterion C.10.

    FIDE handbook: "2.4 Quality Criteria | 2.4.5"
    Minimise the number of topscorers or topscorers' opponents who get a colour difference higher than +2 or lower than
    -2.
    """

    def __init__(self, state: State) -> None:
        """Initialize the instance."""
        self.shift = state.bracket_bits

    def get_weight(self, player_1: Player, player_2: Player, zero: DynamicUint) -> DynamicUint:
        """Return a weight of 1, unless a player would end up with a colour difference of more than 2."""
        weight = DynamicUint(zero)

        # Only pairings between MDPs or residents count.
        if player_2.role <= PlayerRole.LOWER:
            return weight

        # Since a color difference of +2 or -2 implies a color preference side of that color, a difference higher than
        # +2 or lower than -2 can be prevented, if and only if the color preference sides do not match. Thus, with this
        # choice of weight, the maximum round pairing weight sum will minimize the number of pairs for which this
        # occurs.
        topscorer = player_1.top_scorer or player_2.top_scorer
        at_least_2 = abs(player_1.color_difference) > 1 and abs(player_2.color_difference) > 1
        conflict = player_1.color_preference.side == player_2.color_preference.side
        weight |= int(not (topscorer and at_least_2 and conflict))

        return weight


class C11:
    """
    Implementation of the quality criterion C.11.

    FIDE handbook: "2.4 Quality Criteria | 2.4.6"
    Minimise the number of topscorers or topscorers' opponents who get the same colour three times in a row.
    """

    def __init__(self, state: State) -> None:
        """Initialize the instance."""
        self.shift = state.bracket_bits

    @classmethod
    def get_weight(cls, player_1: Player, player_2: Player, zero: DynamicUint) -> DynamicUint:
        """Return a weight of 1, unless a player would get the same colour three times in a row."""
        weight = DynamicUint(zero)

        # Only pairings between MDPs or residents count.
        if player_2.role <= PlayerRole.LOWER:
            return weight

        same_preference = player_1.color_preference.side == player_2.color_preference.side
        both_absolute = (
            player_1.color_preference.strength == ColorPreferenceStrength.ABSOLUTE
            and player_2.color_preference.strength == ColorPreferenceStrength.ABSOLUTE
        )
        difference_1 = abs(player_1.color_difference)
        difference_2 = abs(player_2.color_difference)

        # A player with the smaller colour difference is denied their preference.
        # If both players have a colour double, a third consecutive colour is unavoidable, even when their colour
        # differences are equal.
        third_color = (
            same_preference
            and both_absolute
            and (
                (player_1.color_double and player_2.color_double)
                or (player_1.color_double and difference_1 < difference_2)
                or (player_2.color_double and difference_2 < difference_1)
            )
        )
        weight |= int(not third_color)

        return weight


class C12:
    """
    Implementation of the quality criterion C.12.

    FIDE handbook: "2.4 Quality Criteria | 2.4.7"
    Minimise the number of players who do not get their colour preference.
    """

    def __init__(self, state: State) -> None:
        """Initialize the instance."""
        self.shift = state.bracket_bits

    @classmethod
    def get_weight(cls, player_1: Player, player_2: Player, zero: DynamicUint) -> DynamicUint:
        """Return a weight of 1, if the colour preferences of the given players are compatible."""
        weight = DynamicUint(zero)

        # Only pairings between MDPs or residents count.
        if player_2.role <= PlayerRole.LOWER:
            return weight

        weight |= int(not player_1.color_preference.side.conflicts(player_2.color_preference.side))

        return weight


class C13:
    """
    Implementation of the quality criterion C.13.

    FIDE handbook: "2.4 Quality Criteria | 2.4.8"
    Minimise the number of players who do not get their strong colour preference.
    """

    def __init__(self, state: State) -> None:
        """Initialize the instance."""
        self.shift = state.bracket_bits

    def get_weight(self, player_1: Player, player_2: Player, zero: DynamicUint) -> DynamicUint:
        """Return a weight of 1, unless one of the given players is denied a strong colour preference."""
        weight = DynamicUint(zero)

        # Only pairings between MDPs or residents count.
        if player_2.role <= PlayerRole.LOWER:
            return weight

        # A strong colour preference can only be denied if both players have at least a strong preference for the same
        # colour. If both preferences are absolute, this criterion does not apply. Otherwise, at least one player has a
        # strong preference that cannot be granted.
        strength_1 = player_1.color_preference.strength
        strength_2 = player_2.color_preference.strength
        both_strong = min(strength_1, strength_2) >= ColorPreferenceStrength.STRONG
        both_absolute = min(strength_1, strength_2) == ColorPreferenceStrength.ABSOLUTE
        conflict = player_1.color_preference.side == player_2.color_preference.side
        weight |= int(not (both_strong and not both_absolute and conflict))

        return weight


class C14:
    """
    Implementation of the quality criterion C.14.

    FIDE handbook: "2.4 Quality Criteria | 2.4.9"
    Minimise the number of resident downfloaters who received a downfloat the previous round.
    """

    def __init__(self, state: State) -> None:
        """Initialize the instance."""
        self.shift = state.bracket_bits if state.one_round_played else 0
        self._one_round_played = state.one_round_played

    def get_weight(self, player_1: Player, player_2: Player, zero: DynamicUint) -> DynamicUint:
        """
        Return the number of prevented repeated downfloats.

        This counts the given players who downfloated the previous round and are prevented from being a resident
        downfloater by this pair.
        """
        weight = DynamicUint(zero)

        # Only pairings between MDPs or residents count.
        if player_2.role <= PlayerRole.LOWER or not self._one_round_played:
            return weight

        # The higher ranked player only counts if they are a resident as well, i.e. if the scores are equal.
        both_residents = player_1.points_with_acceleration <= player_2.points_with_acceleration
        weight |= int(player_1.float_1 == Float.DOWN and both_residents) + int(player_2.float_1 == Float.DOWN)

        return weight


class C15:
    """
    Implementation of the quality criterion C.15.

    FIDE handbook: "2.4 Quality Criteria | 2.4.10"
    Minimise the number of MDP opponents who received an upfloat the previous round.
    """

    def __init__(self, state: State) -> None:
        """Initialize the instance."""
        self.shift = state.bracket_bits if state.one_round_played else 0
        self._one_round_played = state.one_round_played

    def get_weight(self, player_1: Player, player_2: Player, zero: DynamicUint) -> DynamicUint:
        """Return a weight of 0, if the pair makes an MDP opponent upfloat again after the previous round, else 1."""
        weight = DynamicUint(zero)

        # Only pairings between MDPs or residents count.
        if player_2.role <= PlayerRole.LOWER or not self._one_round_played:
            return weight

        upfloat = player_1.points_with_acceleration > player_2.points_with_acceleration
        weight |= int(not (upfloat and player_2.float_1 == Float.UP))

        return weight


class C16:
    """
    Implementation of the quality criterion C.16.

    FIDE handbook: "2.4 Quality Criteria | 2.4.11"
    Minimise the number of resident downfloaters who received a downfloat two rounds before.
    """

    def __init__(self, state: State) -> None:
        """Initialize the instance."""
        self.shift = state.bracket_bits if state.two_rounds_played else 0
        self._two_rounds_played = state.two_rounds_played

    def get_weight(self, player_1: Player, player_2: Player, zero: DynamicUint) -> DynamicUint:
        """
        Return the number of prevented repeated downfloats.

        This counts the given players who downfloated two rounds before and are prevented from being a resident
        downfloater by this pair.
        """
        weight = DynamicUint(zero)

        # Only pairings between MDPs or residents count.
        if player_2.role <= PlayerRole.LOWER or not self._two_rounds_played:
            return weight

        # The higher ranked player only counts if they are a resident as well, i.e. if the scores are equal.
        both_residents = player_1.points_with_acceleration <= player_2.points_with_acceleration
        weight |= int(player_1.float_2 == Float.DOWN and both_residents) + int(player_2.float_2 == Float.DOWN)

        return weight


class C17:
    """
    Implementation of the quality criterion C.17.

    FIDE handbook: "2.4 Quality Criteria | 2.4.12"
    Minimise the number of MDP opponents who received an upfloat two rounds before.
    """

    def __init__(self, state: State) -> None:
        """Initialize the instance."""
        self.shift = state.bracket_bits if state.two_rounds_played else 0
        self._two_rounds_played = state.two_rounds_played

    def get_weight(self, player_1: Player, player_2: Player, zero: DynamicUint) -> DynamicUint:
        """Return a weight of 0, if the pair makes an MDP opponent upfloat again after two rounds before, else 1."""
        weight = DynamicUint(zero)

        # Only pairings between MDPs or residents count.
        if player_2.role <= PlayerRole.LOWER or not self._two_rounds_played:
            return weight

        upfloat = player_1.points_with_acceleration > player_2.points_with_acceleration
        weight |= int(not (upfloat and player_2.float_2 == Float.UP))

        return weight


class C18:
    """
    Implementation of the quality criterion C.18.

    FIDE handbook: "2.4 Quality Criteria | 2.4.13"
    Minimise the score differences (taken in descending order) of MDPs who received a downfloat the previous round.
    """

    def __init__(self, state: State) -> None:
        """Initialize the instance."""
        self.shift = state.score_total_bits if state.one_round_played else 0
        self._one_round_played = state.one_round_played
        self._score_bit_dict = state.score_bit_dict

    def get_weight(self, player_1: Player, player_2: Player, zero: DynamicUint) -> DynamicUint:
        """Return a weight counting the scores of the given players who downfloated the previous round as paired."""
        weight = DynamicUint(zero)

        # Only pairings between MDPs or residents count.
        if player_2.role <= PlayerRole.LOWER or not self._one_round_played:
            return weight

        for player in (player_1, player_2):
            if player.float_1 == Float.DOWN:
                weight += (zero | 1) << self._score_bit_dict[player.points_with_acceleration]

        return weight


class C19:
    """
    Implementation of the quality criterion C.19.

    FIDE handbook: "2.4 Quality Criteria | 2.4.14"
    Minimise the score differences (taken in descending order) of MDP opponents who received an upfloat the previous
    round.
    """

    def __init__(self, state: State) -> None:
        """Initialize the instance."""
        self.shift = state.score_total_bits if state.one_round_played else 0
        self._one_round_played = state.one_round_played
        self._score_bit_dict = state.score_bit_dict

    def get_weight(self, player_1: Player, player_2: Player, zero: DynamicUint) -> DynamicUint:
        """
        Return a weight counting the score of the higher ranked player as paired.

        The weight is 0, if the pair makes an MDP opponent upfloat again after the previous round.
        """
        weight = DynamicUint(zero)

        # Only pairings between MDPs or residents count.
        if player_2.role <= PlayerRole.LOWER or not self._one_round_played:
            return weight

        upfloat = player_1.points_with_acceleration > player_2.points_with_acceleration
        if not (upfloat and player_2.float_1 == Float.UP):
            weight += (zero | 1) << self._score_bit_dict[player_1.points_with_acceleration]

        return weight


class C20:
    """
    Implementation of the quality criterion C.20.

    FIDE handbook: "2.4 Quality Criteria | 2.4.15"
    Minimise the score differences (taken in descending order) of MDPs who received a downfloat two rounds before.
    """

    def __init__(self, state: State) -> None:
        """Initialize the instance."""
        self.shift = state.score_total_bits if state.two_rounds_played else 0
        self._two_rounds_played = state.two_rounds_played
        self._score_bit_dict = state.score_bit_dict

    def get_weight(self, player_1: Player, player_2: Player, zero: DynamicUint) -> DynamicUint:
        """Return a weight counting the scores of the given players who downfloated two rounds before as paired."""
        weight = DynamicUint(zero)

        # Only pairings between MDPs or residents count.
        if player_2.role <= PlayerRole.LOWER or not self._two_rounds_played:
            return weight

        for player in (player_1, player_2):
            if player.float_2 == Float.DOWN:
                weight += (zero | 1) << self._score_bit_dict[player.points_with_acceleration]

        return weight


class C21:
    """
    Implementation of the quality criterion C.21.

    FIDE handbook: "2.4 Quality Criteria | 2.4.16"
    Minimise the score differences (taken in descending order) of MDP opponents who received an upfloat two rounds
    before.
    """

    def __init__(self, state: State) -> None:
        """Initialize the instance."""
        self.shift = state.score_total_bits if state.two_rounds_played else 0
        self._two_rounds_played = state.two_rounds_played
        self._score_bit_dict = state.score_bit_dict

    def get_weight(self, player_1: Player, player_2: Player, zero: DynamicUint) -> DynamicUint:
        """
        Return a weight counting the score of the higher ranked player as paired.

        The weight is 0, if the pair makes an MDP opponent upfloat again after two rounds before.
        """
        weight = DynamicUint(zero)

        # Only pairings between MDPs or residents count.
        if player_2.role <= PlayerRole.LOWER or not self._two_rounds_played:
            return weight

        upfloat = player_1.points_with_acceleration > player_2.points_with_acceleration
        if not (upfloat and player_2.float_2 == Float.UP):
            weight += (zero | 1) << self._score_bit_dict[player_1.points_with_acceleration]

        return weight
