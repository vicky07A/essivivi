import hashlib
import json

from django.db import IntegrityError, transaction

from .exceptions import IdempotenceConflit, IdempotenceInvalide
from .models import CleIdempotence


def empreinte_payload(payload) -> str:
    encoded = json.dumps(
        payload,
        sort_keys=True,
        default=str,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


class IdempotenceService:
    """Rejoue le résultat d'une écriture déjà traitée avec la même clé."""

    @staticmethod
    def executer(*, utilisateur, action, cle, payload, fonction):
        cle = (cle or "").strip()
        if not cle:
            reponse, code_http = fonction()
            return reponse, code_http, False

        if len(cle) > 128:
            raise IdempotenceInvalide(
                "La clé d'idempotence ne peut pas dépasser 128 caractères."
            )

        empreinte = empreinte_payload(payload)

        created = False
        try:
            with transaction.atomic():
                enregistrement, created = CleIdempotence.objects.get_or_create(
                    utilisateur=utilisateur,
                    action=action,
                    cle=cle,
                    defaults={
                        "empreinte": empreinte,
                        "code_http": 0,
                        "reponse": {},
                    },
                )
        except IntegrityError:
            created = False

        if not created:
            with transaction.atomic():
                enregistrement = CleIdempotence.objects.select_for_update().get(
                    utilisateur=utilisateur,
                    action=action,
                    cle=cle,
                )
                if enregistrement.empreinte != empreinte:
                    raise IdempotenceConflit(
                        "Cette clé d'idempotence a déjà servi pour un autre contenu."
                    )
                if enregistrement.code_http == 0:
                    raise IdempotenceConflit(
                        "Une requête identique est encore en cours de traitement."
                    )
                return enregistrement.reponse, enregistrement.code_http, True

        try:
            with transaction.atomic():
                reponse, code_http = fonction()
        except Exception:
            CleIdempotence.objects.filter(pk=enregistrement.pk).delete()
            raise

        enregistrement.empreinte = empreinte
        enregistrement.code_http = code_http
        enregistrement.reponse = reponse
        enregistrement.save(
            update_fields=["empreinte", "code_http", "reponse"]
        )
        return reponse, code_http, False
