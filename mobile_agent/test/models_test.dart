import 'package:flutter_test/flutter_test.dart';

import 'package:essivivi_agent/core/idempotence.dart';
import 'package:essivivi_agent/models/demande.dart';
import 'package:essivivi_agent/models/depot.dart';
import 'package:essivivi_agent/models/paiement.dart';

void main() {
  group('Demande.fromJson', () {
    final json = {
      'id': 12,
      'reference': 'DEM-ABCDEF1234',
      'statut': 'PARTIELLE',
      'date_soumission': '2026-12-03T09:30:00Z',
      'commentaire': 'Livraison du matin',
      'point_depot': {
        'id': 3,
        'client': 7,
        'nom': 'Bar Le Palmier',
        'type': 'BAR',
        'adresse': 'Lomé',
        'latitude': '6.131944',
        'longitude': '1.222778',
        'actif': true,
      },
      'lignes': [
        {
          'id': 1,
          'boisson': {
            'id': 5,
            'code': 'COCA-33',
            'nom': 'Coca-Cola 33 cl',
            'type': 'Sucrée',
            'unite_vente': 'Casier',
            'prix_unitaire': 4500,
            'actif': true,
          },
          'quantite': 4,
          'prix_unitaire': 4500,
          'montant': 18000,
          'quantite_livree': 3,
          'quantite_restante': 1,
        },
        {
          'id': 2,
          'boisson': {
            'id': 6,
            'code': 'FANTA-33',
            'nom': 'Fanta Orange 33 cl',
            'type': 'Sucrée',
            'unite_vente': 'Casier',
            'prix_unitaire': 4200,
            'actif': true,
          },
          'quantite': 2,
          'prix_unitaire': 4200,
          'montant': 8400,
          'quantite_livree': 2,
          'quantite_restante': 0,
        },
      ],
      'affectation_active': {
        'id': 9,
        'agent_id': 4,
        'matricule': 'AG-001',
        'date_debut': '2026-12-03T10:00:00Z',
      },
    };

    test('lit les quantités livrées et restantes', () {
      final demande = Demande.fromJson(json);

      expect(demande.reference, 'DEM-ABCDEF1234');
      expect(demande.statutLabel, 'Partiellement livrée');
      expect(demande.quantiteTotale, 6);
      expect(demande.quantiteLivree, 5);
      expect(demande.quantiteRestante, 1);
      expect(demande.total, 26400);
      expect(demande.affectationActive?.matricule, 'AG-001');
      expect(demande.peutLivrer, isTrue);
      expect(demande.peutDemarrer, isFalse);
      expect(demande.progression, closeTo(5 / 6, 0.0001));
    });
  });

  group('Depot.fromJson', () {
    test('lit les lignes, totaux et paiements', () {
      final depot = Depot.fromJson({
        'id': 8,
        'point_depot': {
          'id': 3,
          'client': 7,
          'nom': 'Bar Le Palmier',
          'type': 'BAR',
          'adresse': 'Lomé',
          'latitude': '6.131944',
          'longitude': '1.222778',
          'actif': true,
        },
        'agent_id': 4,
        'agent_matricule': 'AG-001',
        'affectation': 9,
        'demande': 12,
        'demande_reference': 'DEM-ABCDEF1234',
        'date_depot': '2026-12-03T11:00:00Z',
        'date_saisie': '2026-12-03T11:01:00Z',
        'lignes': [
          {
            'id': 1,
            'boisson': {
              'id': 5,
              'code': 'COCA-33',
              'nom': 'Coca-Cola 33 cl',
              'type': 'Sucrée',
              'unite_vente': 'Casier',
              'prix_unitaire': 4500,
              'actif': true,
            },
            'ligne_demande': 1,
            'quantite': 3,
            'prix_unitaire': 4500,
            'montant': 13500,
          },
        ],
        'montant': 13500,
        'montant_paye': 5000,
        'reste_a_payer': 8500,
        'paiements': [
          {
            'id': 2,
            'depot': 8,
            'agent_id': 4,
            'agent_matricule': 'AG-001',
            'montant': 5000,
            'mode': 'ESPECES',
            'mode_label': 'Espèces',
            'reference': '',
            'date_encaissement': '2026-12-03T11:30:00Z',
            'date_saisie': '2026-12-03T11:31:00Z',
          },
        ],
      });

      expect(depot.estLie, isTrue);
      expect(depot.estSolde, isFalse);
      expect(depot.quantiteTotale, 3);
      expect(depot.lignes.single.ligneDemande, 1);
      expect(depot.paiements.single.modeLabel, 'Espèces');
      expect(depot.resteAPayer, 8500);
    });
  });

  group('Paiement', () {
    test('retombe sur le libellé du mode', () {
      final paiement = Paiement.fromJson({
        'id': 2,
        'depot': 8,
        'agent_id': 4,
        'agent_matricule': 'AG-001',
        'montant': 5000,
        'mode': 'MOBILE_MONEY',
        'reference': 'MM-1',
        'date_encaissement': '2026-12-03T11:30:00Z',
        'date_saisie': '2026-12-03T11:31:00Z',
      });

      expect(paiement.modeLabel, 'Mobile Money');
      expect(paiement.reference, 'MM-1');
    });
  });

  group('clé d’idempotence', () {
    test('génère des clés distinctes et bornées', () {
      final premiere = nouvelleCleIdempotence();
      final seconde = nouvelleCleIdempotence();

      expect(premiere, isNot(seconde));
      expect(premiere.length, lessThanOrEqualTo(128));
      expect(premiere.length, greaterThan(16));
    });
  });
}
