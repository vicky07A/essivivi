import 'boisson.dart';
import 'point_depot.dart';

class DemandeStatut {
  static const soumise = 'SOUMISE';
  static const affectee = 'AFFECTEE';
  static const enLivraison = 'EN_LIVRAISON';
  static const partielle = 'PARTIELLE';
  static const livree = 'LIVREE';
  static const clotureePartielle = 'CLOTUREE_PARTIELLE';
  static const annulee = 'ANNULEE';

  static const valeurs = [
    soumise,
    affectee,
    enLivraison,
    partielle,
    livree,
    clotureePartielle,
    annulee,
  ];

  static String label(String statut) {
    switch (statut) {
      case soumise:
        return 'Soumise';
      case affectee:
        return 'Affectée';
      case enLivraison:
        return 'En livraison';
      case partielle:
        return 'Partiellement livrée';
      case livree:
        return 'Livrée';
      case clotureePartielle:
        return 'Clôturée partiellement';
      case annulee:
        return 'Annulée';
      default:
        return statut;
    }
  }
}

class LigneDemande {
  const LigneDemande({
    required this.id,
    required this.boisson,
    required this.quantite,
    required this.prixUnitaire,
    required this.montant,
  });

  final int id;
  final Boisson boisson;
  final int quantite;
  final int prixUnitaire;
  final int montant;

  factory LigneDemande.fromJson(Map<String, dynamic> json) {
    final quantite = (json['quantite'] as num?)?.toInt() ?? 0;
    final prixUnitaire = (json['prix_unitaire'] as num?)?.toInt() ?? 0;
    return LigneDemande(
      id: (json['id'] as num).toInt(),
      boisson: Boisson.fromJson(json['boisson'] as Map<String, dynamic>),
      quantite: quantite,
      prixUnitaire: prixUnitaire,
      montant: (json['montant'] as num?)?.toInt() ?? quantite * prixUnitaire,
    );
  }
}

class AffectationActive {
  const AffectationActive({
    required this.id,
    required this.agentId,
    required this.matricule,
    required this.dateDebut,
  });

  final int id;
  final int agentId;
  final String matricule;
  final DateTime? dateDebut;

  factory AffectationActive.fromJson(Map<String, dynamic> json) {
    return AffectationActive(
      id: (json['id'] as num).toInt(),
      agentId: (json['agent_id'] as num?)?.toInt() ?? 0,
      matricule: json['matricule'] as String? ?? '',
      dateDebut: DateTime.tryParse('${json['date_debut']}'),
    );
  }
}

class Demande {
  const Demande({
    required this.id,
    required this.reference,
    required this.pointDepot,
    required this.statut,
    required this.dateSoumission,
    required this.commentaire,
    required this.lignes,
    required this.affectationActive,
  });

  final int id;
  final String reference;
  final PointDepot pointDepot;
  final String statut;
  final DateTime dateSoumission;
  final String commentaire;
  final List<LigneDemande> lignes;
  final AffectationActive? affectationActive;

  factory Demande.fromJson(Map<String, dynamic> json) {
    final affectation = json['affectation_active'];
    return Demande(
      id: (json['id'] as num).toInt(),
      reference: json['reference'] as String? ?? '',
      pointDepot: PointDepot.fromJson(
        json['point_depot'] as Map<String, dynamic>,
      ),
      statut: json['statut'] as String? ?? DemandeStatut.soumise,
      dateSoumission: DateTime.parse(json['date_soumission'] as String),
      commentaire: json['commentaire'] as String? ?? '',
      lignes: (json['lignes'] as List<dynamic>? ?? [])
          .map((item) => LigneDemande.fromJson(item as Map<String, dynamic>))
          .toList(),
      affectationActive: affectation is Map<String, dynamic>
          ? AffectationActive.fromJson(affectation)
          : null,
    );
  }

  int get total => lignes.fold(0, (sum, ligne) => sum + ligne.montant);

  int get quantiteTotale =>
      lignes.fold(0, (sum, ligne) => sum + ligne.quantite);

  String get statutLabel => DemandeStatut.label(statut);

  bool get estAnnulable => statut == DemandeStatut.soumise;
}

class NouvelleLigne {
  const NouvelleLigne({required this.boissonId, required this.quantite});

  final int boissonId;
  final int quantite;

  Map<String, dynamic> toJson() => {
    'boisson_id': boissonId,
    'quantite': quantite,
  };
}
