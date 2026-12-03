"""Domain errors raised by the demande services."""


class DemandeServiceError(Exception):
    """Base class for all demande business-rule failures."""


class PointInvalide(DemandeServiceError):
    pass


class LignesInvalides(DemandeServiceError):
    pass


class TransitionInvalide(DemandeServiceError):
    pass


class AgentInvalide(DemandeServiceError):
    pass


class AccesRefuse(DemandeServiceError):
    pass


class MotifRequis(DemandeServiceError):
    pass
