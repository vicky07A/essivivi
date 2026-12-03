class LivraisonServiceError(Exception):
    """Erreur métier lors d'une livraison ou d'un encaissement."""


class AgentInvalide(LivraisonServiceError):
    pass


class AccesRefuse(LivraisonServiceError):
    pass


class AffectationInvalide(LivraisonServiceError):
    pass


class DepotInvalide(LivraisonServiceError):
    pass


class LignesInvalides(LivraisonServiceError):
    pass


class QuantiteDepassee(LivraisonServiceError):
    pass


class StatutInvalide(LivraisonServiceError):
    pass


class PaiementInvalide(LivraisonServiceError):
    pass


class MontantDepasse(LivraisonServiceError):
    pass


class IdempotenceInvalide(LivraisonServiceError):
    pass


class IdempotenceConflit(LivraisonServiceError):
    pass
