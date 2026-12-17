from py4swiss.engines.dutch.player import Player


class C2:
    """
    Implementation of the absolute criterion C.2.

    FIDE handbook: "2 Pairing Criteria | Absolute Criteria | 2.1.2"
    See the Basic Rules for Swiss, Article 4 (A participant who has already received a pairing-allocated bye, or has
    already scored in one single round, without playing, as many points as rewarded for a win, shall not receive the
    pairing-allocated bye).
    """

    @classmethod
    def evaluate(cls, player_1: Player, player_2: Player) -> bool:  # noqa: ARG003
        """Check whether the given player as received a bye or forfeit win. The second argument is unused."""
        return not player_1.bye_received
