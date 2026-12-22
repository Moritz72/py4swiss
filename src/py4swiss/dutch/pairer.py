from py4swiss.dutch.player import Player, PlayerRole
from py4swiss.dutch.state import BracketPlayers, State
from py4swiss.matching import Matcher


class Pairer:
    """
    A class used to perform the pairing process for a bracket.

    This process is as follows:
        - Determine the composition of S1 in the heterogeneous bracket and Limbo
        - Determine the order of S2 in the heterogeneous bracket
        - Determine the number of exchanges between S1 and S2 in the homogeneous bracket
        - Determine the exchanges from S1 to S2 in the homogeneous bracket
        - Determine the exchanges from S2 to S1 in the homogeneous bracket
        - Perform the exchanges between S1 and S2 in the homogeneous bracket
        - Determine the order of S2 in the homogeneous bracket
        - Retrieve the chosen pairings after determining colors
    """

    def __init__(self, matcher: Matcher[Player], state: State, players: BracketPlayers) -> None:
        """Set up the given matcher for the bracket and initialize the heterogeneous and homogeneous brackets."""
        self._state = state
        self._players = players

        match_players = players.mdp_list + players.resident_list + players.lower_list + players.other_list
        self._matcher = matcher
        self._matcher.set_up_bracket(match_players, players.other_list)

        self._num: int = len(players.mdp_list + players.resident_list)
        self._heterogeneous_s1: list[Player] = []
        self._heterogeneous_s2: list[Player] = []
        self._homogeneous_s1: list[Player] = []
        self._homogeneous_s2: list[Player] = []
        self._exchanges: int = 0

    def _get_match_role(self, player: Player) -> PlayerRole:
        """Return the role of the player with which the given player is currently matched."""
        return self._matcher.matching[player].role

    def _has_resident_match(self, player: Player) -> bool:
        """Check whether the given player is currently matched to a resident."""
        return self._get_match_role(player) == PlayerRole.RESIDENT

    def _in_s1(self, player: Player) -> bool:
        """Check whether the given player is currently considered to be in S1."""
        return player > self._matcher.matching[player] and self._get_match_role(player) == PlayerRole.RESIDENT

    def _in_s2(self, player: Player) -> bool:
        """Check whether the given player is currently considered to be in S2."""
        return player <= self._matcher.matching[player] or self._get_match_role(player) <= PlayerRole.LOWER

    def determine_heterogeneous_s1(self) -> None:
        """Determine the composition of S1 in the heterogeneous bracket."""
        # Since the quality criteria are already taken into account by the bracket matcher, only the transpositions need
        # to be accounted for, specifically the exchanges from S1 to Limbo (4.4).

        # FIDE handbook: "4.4 Set of pairable MDPs"
        # 4.4.1 A set of pairable MDP(s) is valid if it leaves a Limbo compliant with [C7] (see Article 2.4.2).
        # 4.4.2 Valid sets of pairable MDP(s) are sorted according to their smallest differing BSN.

        # As mentioned in the rules document, 4.4.1 is already taken care of by C.7, thus only 4.4.2 needs to be
        # considered.
        for mdp in self._players.mdp_list:
            # If the MDP is currently unpaired, incentivize pairing it by adding 1 to each edge weight between it and
            # each resident. This will force the MDP to be paired in the new matching, if this is possible while still
            # satisfying all quality criteria as well as before this modification.
            if not self._has_resident_match(mdp):
                self._matcher.add_to_weights(mdp, self._players.resident_list, 1)
                self._matcher.update_matching()

            # If the MDP is paired after the optional modification, finalize the fact that it is in S1 by further
            # incentivizing its pairings such that later modifications will not overwrite this choice. Since the list of
            # MDPs is ordered by BSN, this ensures that 4.4.2 is adhered to.
            if self._has_resident_match(mdp):
                self._heterogeneous_s1.append(mdp)
                self._matcher.add_to_weights(mdp, self._players.resident_list, self._num)

    def determine_heterogeneous_s2(self) -> None:
        """Determine the order of S2 in the heterogeneous bracket."""
        # Since the quality criteria are already taken into account by the bracket matcher, only the transpositions need
        # to be accounted for, specifically 4.2.

        # FIDE handbook: "4.2 Transpositions in S2"
        # 4.2.1 A transposition is a change in the order of the BSNs (all representing resident players) in S2.
        # 4.2.2 All the possible transpositions are sorted depending on the lexicographic value of their first N1
        #       BSN(s), where N1 is the number of BSN(s) in S1.
        # Note: The remaining BSN(s) of S2 are ignored in this context, because they represent players bound to
        #       constitute the remainder in case of a heterogeneous bracket; or bound to downfloat in case of a
        #       homogeneous bracket. For example, in a 11-player homogeneous bracket, it is 6-7-8-9-10, 6-7-8-9-11,
        #       6-7-8-10-11, ..., 6-11-10-9-8, 7-6-8-9-10, ..., 11-10-9-8-7 (720 transpositions); if the bracket is
        #       heterogeneous with two MDPs, it is: 3-4, 3-5, 3-6, ..., 3-11, 4-3, 4-5, ..., 11-10 (72 transpositions).
        for mdp in self._heterogeneous_s1:
            # Incentivize the MDP being paired with the resident players. Pairing with the highest ranked resident is
            # incentivized the most, while pairing with the lowest is incentivized the least. This ensures that the MDP
            # is paired with the resident that has the lowest BSN out of all possible choices.
            self._matcher.add_to_weights(mdp, self._players.resident_list[::-1], 0, increment=True)
            self._matcher.update_matching()

            match = self._matcher.matching[mdp]
            self._heterogeneous_s2.append(match)

            # Finalize the pairing of the MDP and the chosen resident so that it does not get overwritten in the future.
            # This ensures that MDPs with lower BSN take precedence such that 4.2 is fully adhered to.
            self._matcher.finalize_match(mdp, match)

    def determine_homogeneous_exchanges(self) -> None:
        """Determine the necessary number of exchanges in the homogeneous bracket."""
        # This step is technically not necessary. It is possible to determine the composition of S1 in one step.
        # However, this requires to recompute the optimal pairings per resident, similar to the heterogeneous case. In
        # contrast, determining the number of exchanges can be done at the cost of only one recomputation and improve
        # the efficient of later steps. The number of exchanges is determined by 4.3, specifically 4.3.1.

        # FIDE handbook: "4.3 Exchanges in Homogeneous Brackets or Remainders (original S1 ↔ original S2)"
        # 4.3.1 An exchange in a homogeneous bracket (also called a resident-exchange) is a swap of two equally sized
        #       groups of BSN(s) (all representing resident players) between the original S1 and the original S2.
        #
        # 4.3.2 In order to sort all the possible resident-exchanges, apply the following “comparison rules between two
        #       resident-exchanges” in the specified order (i.e. if a rule does not discriminate between two exchanges,
        #       move to the next one).
        #       The priority goes to the exchange having:
        #           1. the smallest number of exchanged BSN(s) (e.g. exchanging just one BSN is better than exchanging
        #           two of them).
        #           2. the smallest difference between “the sum of the BSN(s) moved from the original S2 to S1 and the
        #           sum of the BSN(s) moved from the original S1 to S2” (e.g. in a bracket containing eleven players,
        #           exchanging 6 with 4 is better than exchanging 8 with 5; similarly exchanging 8+6 with 4+3 is better
        #           than exchanging 9+8 with 5+4; and so on).
        #           3. the largest differing BSN among those moved from the original S1 to S2 (e.g. moving 5 from S1 to
        #           S2 is better than moving 4; similarly, 5-2 is better than 4-3; 5-4-1 is better than 5-3-2; and so
        #           on).
        #           4. the smallest differing BSN among those moved from the original S2 to S1 (e.g. moving 6 from S2 to
        #           S1 is better than moving 7; similarly, 6-9 is better than 7-8; 6-7-10 is better than 6-8-9; and so
        #           on).

        # Determine how many pairs can be formed after excluding the previously paired heterogeneous bracket.
        paired_residents = set(self._heterogeneous_s2)
        remainder = [player for player in self._players.resident_list if player not in paired_residents]
        pairs = sum(self._has_resident_match(resident) for resident in remainder) // 2

        # Compose the original S1 and S2 based on the number of pairs.
        self._homogeneous_s1 = remainder[:pairs]
        self._homogeneous_s2 = remainder[pairs:]

        # Incentivize pairings according to 4.3.2.1 and 4.3.2.2. 4.3.2.2 is not strictly necessary for determining the
        # number of exchanges, but since it would need to be done later on anyway, it is taken care of in this step
        # already.
        for i, resident in enumerate(remainder):
            # Incentivize pairs containing players in S1. This will in sum maximize the number of pairs between S1 and
            # S2 and thus, minimize the number of exchanges taking care of 4.3.2.1. For 4.3.2.2, a pairing is
            # disincentivized by a value equal to the minimum BSN of the pair. Thus, in sum, minimizing the difference
            # between the sum of BSNs moved from S1 to S2 and the sum of BSNs moved from S2 to S1, since, when pairing
            # is completed, a player is in S1, if and only if they are paired with a resident with a higher BSN and the
            # number of exchanges is already fixed by 4.3.2.1. Note that the sum of the additions to the weights needed
            # for 4.3.2.2 is always smaller than the square of the number of residents. Thus, a shift of twice the
            # number of bracket bits is sufficient to avoid interference with the additions for 4.3.2.1.
            value = ((int(i < pairs) << (2 * self._state.bracket_bits)) - i) << 1
            self._matcher.add_to_weights(resident, remainder[i + 1 :], value)

        self._matcher.update_matching()
        self._exchanges = sum(self._in_s2(resident) for resident in self._homogeneous_s1)

    def determine_moves_from_s1_to_s2(self) -> None:
        """Determine the players to move from S1 to S2 in the homogeneous bracket."""
        # Since 4.3.2.1 and 4.3.2.2 are already accounted for, it is only necessary to determine the highest different
        # BSN among those moved from the original S1 to S2 (4.3.2.3). This step is performed in a similar fashion as the
        # choice of S1 in the heterogeneous case.
        exchanges = self._exchanges

        for i in range(len(self._homogeneous_s1) - 1, -1, -1):
            # Stop immediately, if there are no more exchanges to be made.
            if exchanges == 0:
                return

            resident = self._homogeneous_s1[i]
            lower_residents = self._homogeneous_s1[i + 1 :] + self._homogeneous_s2
            was_exchanged = self._in_s2(resident)

            # If the resident is currently in S2, disincentivize pairings that would keep the resident in S2, i.e. ones
            # with lower ranked residents, by subtracting 1 to each edge weight between them. This will force the
            # resident to be in S1, if this is possible while still satisfying all quality criteria as well as before
            # this modification.
            if not was_exchanged:
                self._matcher.add_to_weights(resident, lower_residents, -1)
                self._matcher.update_matching()

            # If the resident remains in S2 even after the optional modification, finalize the fact that it will be
            # exchanged by removing all edge weights with lower ranked residents. Since the current S1 is ordered by
            # BSN, this ensures that 4.3.2.3 is adhered to.
            if self._in_s2(resident):
                exchanges -= 1
                self._matcher.remove_weights(resident, lower_residents)

            # Remove the performed modification, as to not interfere with future iterations.
            if not was_exchanged:
                self._matcher.add_to_weights(resident, lower_residents, 1)

    def determine_moves_from_s2_to_s1(self) -> None:
        """Determine the players to move from S2 to S1 in the homogeneous bracket."""
        # Since 4.3.2.1 and 4.3.2.2 are already accounted for, it is only necessary to determine the lowest different
        # BSN among those moved from the original S2 to S1 (4.3.2.4). This step is performed in the exact same way as
        # the moves from S1 to S2.
        exchanges = self._exchanges

        for i, resident in enumerate(self._homogeneous_s2):
            # Stop immediately, if there are no more exchanges to be made.
            if exchanges == 0:
                return

            higher_residents = self._homogeneous_s1 + self._homogeneous_s2[:i]
            was_exchanged = self._in_s1(resident)

            # If the resident is currently in S1, incentivize pairings that would move the resident into S2, i.e. ones
            # with lower ranked residents, by subtracting 1 to each edge weight between them. This will force the
            # resident to be in S2, if this is possible while still satisfying all quality criteria as well as before
            # this modification.
            if not was_exchanged:
                self._matcher.add_to_weights(resident, higher_residents, -1)
                self._matcher.update_matching()

            # If the resident remains in S1 even after the optional modification, finalize the fact that it will be
            # exchanged by removing all edge weights with higher ranked residents. Since the current S2 is ordered by
            # BSN, this ensures that 4.3.2.4 is adhered to.
            if not self._in_s2(resident):
                exchanges -= 1
                self._matcher.remove_weights(resident, higher_residents + self._players.lower_list)

            # Remove the performed modification, as to not interfere with future iterations.
            if not was_exchanged:
                self._matcher.add_to_weights(resident, higher_residents, 1)

    def perform_homogeneous_exchanges(self) -> None:
        """Move players to S1 and S2 in the homogeneous bracket as previously determined."""
        homogeneous_bracket = self._homogeneous_s1 + self._homogeneous_s2

        self._homogeneous_s1 = [resident for resident in homogeneous_bracket if self._in_s1(resident)]
        self._homogeneous_s2 = [resident for resident in homogeneous_bracket if self._in_s2(resident)]

        # Finalize S1 by removing all edge weights with higher ranked residents.
        for i, resident in enumerate(self._homogeneous_s1):
            self._matcher.remove_weights(resident, self._homogeneous_s1[i + 1 :])

        # Finalize S2 by removing all edge weights with lower ranked residents.
        for i, resident in enumerate(self._homogeneous_s2):
            self._matcher.remove_weights(resident, self._homogeneous_s2[i + 1 :])

    def transpose_homogeneous_s2(self) -> None:
        """Determine the order of S2 in the heterogeneous bracket."""
        for resident in self._homogeneous_s1:
            # Incentivize the player in S1 being paired with the players in S2 in order. Pairing with the highest ranked
            # player in S2 is incentivized the most, while pairing with the lowest is incentivized the least. This
            # ensures that the player in S1 is paired with the player in S2 that has the lowest BSN out of all possible
            # choices.
            self._matcher.add_to_weights(resident, self._homogeneous_s2[::-1], 0, increment=True)
            self._matcher.update_matching()

            match = self._matcher.matching[resident]

            # Finalize the pairing of the player in S1 and the chosen player in S2 so that it does not get overwritten
            # in the future. This ensures that players in S1 with lower BSN take precedence such that 4.3.2 is fully
            # adhered to.
            self._matcher.finalize_match(resident, match)

    def get_player_pairs(self) -> list[tuple[Player, Player]]:
        """
        Return the chosen pairings as a list of tuples.

        For each item the first player in each tuple is to receive the white pieces and the second player the black
        pieces in adherence to the color criteria. A possibly unpaired player is denoted by a tuple of that player with
        themselves.
        """
        player_pairs = []

        for player_1, player_2 in self._matcher.matching.items():
            # Ignore pairings with players from lower brackets.
            if min(player_1.role, player_2.role) <= PlayerRole.LOWER:
                continue
            # Avoid counting each pair twice.
            if player_1 > player_2:
                player_pairs.append(self._matcher.get_player_pair(player_1, player_2))

        return player_pairs

    def update_is_bye_only_downfloat(self) -> None:
        """Update the flag to indicate that the next scoring bracket will downfloat only the bye assignee."""
        # This matters only when there are other players with the same amount of points in the pairing bracket.
        # Thus, this happens only once.
        if self._state.is_bye_only_downfloat:
            self._state.is_bye_only_downfloat = False
            return

        if len(self._players.lower_list) == 0:
            return

        # Check if the score bracket is low enough yet
        next_score = self._players.lower_list[0].points_with_acceleration
        if self._state.bye_score is None or next_score > self._state.bye_score:
            return

        # Check whether the next bracket will downfloat only the bye assignee.
        for player_1, player_2 in self._matcher.matching.items():
            if min(player_1.role, player_2.role) < PlayerRole.LOWER <= max(player_1.role, player_2.role):
                return

        self._state.is_bye_only_downfloat = True
