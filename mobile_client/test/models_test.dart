import 'package:flutter_test/flutter_test.dart';

import 'package:essivivi_client/models/demande.dart';
import 'package:essivivi_client/models/user.dart';

void main() {
  group('Demande.fromJson', () {
    final json = {
      'id': 12,
      'reference': 'DEM-ABCDEF1234',
      'statut': 'SOUMISE',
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
          'quantite': 2,
          'prix_unitaire': 4500,
          'montant': 9000,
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
          'quantite': 1,
          'prix_unitaire': 4200,
          'montant': 4200,
        },
      ],
      'affectation_active': {
        'id': 9,
        'agent_id': 4,
        'matricule': 'AG-001',
        'date_debut': '2026-12-03T10:00:00Z',
      },
    };

    test('lit les champs et calcule le total', () {
      final demande = Demande.fromJson(json);

      expect(demande.id, 12);
      expect(demande.reference, 'DEM-ABCDEF1234');
      expect(demande.statutLabel, 'Soumise');
      expect(demande.pointDepot.nom, 'Bar Le Palmier');
      expect(demande.pointDepot.typeLabel, 'Bar');
      expect(demande.lignes, hasLength(2));
      expect(demande.quantiteTotale, 3);
      expect(demande.total, 13200);
      expect(demande.affectationActive?.matricule, 'AG-001');
      expect(demande.estAnnulable, isTrue);
    });

    test('une demande affectée n\'est pas annulable par le client', () {
      final copie = Map<String, dynamic>.from(json)..['statut'] = 'AFFECTEE';
      final demande = Demande.fromJson(copie);

      expect(demande.statutLabel, 'Affectée');
      expect(demande.estAnnulable, isFalse);
    });
  });

  group('User.fromJson', () {
    test('construit le nom affiché et les initiales', () {
      final user = User.fromJson({
        'id': 1,
        'username': 'client01',
        'first_name': 'Kossi',
        'last_name': 'Adjevi',
        'email': 'kossi@example.com',
        'role': 'CLIENT',
        'is_active': true,
      });

      expect(user.displayName, 'Kossi Adjevi');
      expect(user.initials, 'KA');
      expect(user.roleLabel, 'Client');
    });

    test('retombe sur le nom d\'utilisateur sans nom complet', () {
      final user = User.fromJson({
        'id': 2,
        'username': 'agent01',
        'first_name': '',
        'last_name': '',
        'email': '',
        'role': 'AGENT',
        'is_active': true,
      });

      expect(user.displayName, 'agent01');
      expect(user.initials, 'A');
    });
  });
}
