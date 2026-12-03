import 'boisson.dart';
import 'paiement.dart';
import 'point_depot.dart';

class LigneDepot {
  const LigneDepot({
    required this.id,
    required this.boisson,
    required this.ligneDemande,
    required this.quantite,
    required this.prixUnitaire,
    required this.montant,
  });

  final int id;
  final Boisson boisson;
  final int? ligneDemande;
  final int quantite;
  final int prixUnitaire;
  final int montant;

  factory LigneDepot.fromJson(Map<String, dynamic> json) {
    final quantite = (json['quantite'] as num?)?.toInt() ?? 0;
    final prixUnitaire = (json['prix_unitaire'] as num?)?.toInt() ?? 0;
    return LigneDepot(
      id: (json['id'] as num).toInt(),
      boisson: Boisson.fromJson(json['boisson'] as Map<String, dynamic>),
      ligneDemande: (json['ligne_demande'] as num?)?.toInt(),
      quantite: quantite,
      prixUnitaire: prixUnitaire,
      montant: (json['montant'] as num?)?.toInt() ?? quantite * prixUnitaire,
    );
  }
}

class Depot {
  const Depot({
    required this.id,
    required this.pointDepot,
    required this.agentId,
    required this.agentMatricule,
    required this.affectation,
    required this.demandeId,
    required this.demandeReference,
    required this.dateDepot,
    required this.dateSaisie,
    required this.lignes,
    required this.montant,
    required this.montantPaye,
    required this.resteAPayer,
    required this.paiements,
  });

  final int id;
  final PointDepot pointDepot;
  final int agentId;
  final String agentMatricule;
  final int? affectation;
  final int? demandeId;
  final String? demandeReference;
  final DateTime dateDepot;
  final DateTime dateSaisie;
  final List<LigneDepot> lignes;
  final int montant;
  final int montantPaye;
  final int resteAPayer;
  final List<Paiement> paiements;

  factory Depot.fromJson(Map<String, dynamic> json) {
    return Depot(
      id: (json['id'] as num).toInt(),
      pointDepot: PointDepot.fromJson(
        json['point_depot'] as Map<String, dynamic>,
      ),
      agentId: (json['agent_id'] as num?)?.toInt() ?? 0,
      agentMatricule: json['agent_matricule'] as String? ?? '',
      affectation: (json['affectation'] as num?)?.toInt(),
      demandeId: (json['demande'] as num?)?.toInt(),
      demandeReference: json['demande_reference'] as String?,
      dateDepot: DateTime.parse(json['date_depot'] as String),
      dateSaisie: DateTime.parse(json['date_saisie'] as String),
      lignes: (json['lignes'] as List<dynamic>? ?? [])
          .map((item) => LigneDepot.fromJson(item as Map<String, dynamic>))
          .toList(),
      montant: (json['montant'] as num?)?.toInt() ?? 0,
      montantPaye: (json['montant_paye'] as num?)?.toInt() ?? 0,
      resteAPayer: (json['reste_a_payer'] as num?)?.toInt() ?? 0,
      paiements: (json['paiements'] as List<dynamic>? ?? [])
          .map((item) => Paiement.fromJson(item as Map<String, dynamic>))
          .toList(),
    );
  }

  bool get estLie => affectation != null;

  bool get estSolde => resteAPayer == 0;

  int get quantiteTotale =>
      lignes.fold(0, (sum, ligne) => sum + ligne.quantite);
}

class NouvelleLigneVenteDirecte {
  const NouvelleLigneVenteDirecte({
    required this.boissonId,
    required this.quantite,
  });

  final int boissonId;
  final int quantite;

  Map<String, dynamic> toJson() => {
    'boisson_id': boissonId,
    'quantite': quantite,
  };
}
