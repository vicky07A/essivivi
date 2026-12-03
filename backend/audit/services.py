import ipaddress

from .models import JournalAudit

_SENSITIVE_KEYS = ("password", "token", "secret", "otp")


def _adresse_ip(request):
    if request is None:
        return None
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    candidate = forwarded.split(",")[0].strip() if forwarded else ""
    candidate = candidate or request.META.get("REMOTE_ADDR", "")
    if not candidate:
        return None
    try:
        return str(ipaddress.ip_address(candidate))
    except ValueError:
        return None


def _nettoyer(value):
    if isinstance(value, dict):
        return {
            str(cle): _nettoyer(valeur)
            for cle, valeur in value.items()
            if not any(mot in str(cle).lower() for mot in _SENSITIVE_KEYS)
        }
    if isinstance(value, (list, tuple)):
        return [_nettoyer(item) for item in value]
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    return str(value)


def enregistrer(
    *,
    action,
    auteur=None,
    objet=None,
    objet_type="",
    objet_id="",
    metadonnees=None,
    request=None,
):
    """Crée une entrée d'audit en retirant tout secret des métadonnées."""

    if auteur is not None and not getattr(auteur, "is_authenticated", False):
        auteur = None

    if objet is not None:
        if not objet_type:
            objet_type = objet._meta.model_name
        if not objet_id and objet.pk is not None:
            objet_id = str(objet.pk)

    return JournalAudit.objects.create(
        auteur=auteur,
        action=action,
        objet_type=objet_type,
        objet_id=str(objet_id),
        adresse_ip=_adresse_ip(request),
        metadonnees=_nettoyer(metadonnees or {}),
    )
