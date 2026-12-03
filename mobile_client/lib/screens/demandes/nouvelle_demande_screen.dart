import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/api_exception.dart';
import '../../models/boisson.dart';
import '../../models/demande.dart';
import '../../models/point_depot.dart';
import '../../services/catalogue_service.dart';
import '../../services/demande_service.dart';
import '../../utils/format.dart';
import '../../widgets/error_view.dart';

class NouvelleDemandeScreen extends StatefulWidget {
  const NouvelleDemandeScreen({super.key});

  @override
  State<NouvelleDemandeScreen> createState() => _NouvelleDemandeScreenState();
}

class _NouvelleDemandeScreenState extends State<NouvelleDemandeScreen> {
  final _rechercheController = TextEditingController();
  final _commentaireController = TextEditingController();
  final Map<int, int> _quantites = {};

  List<PointDepot> _points = [];
  List<Boisson> _boissons = [];
  int? _pointSelectionne;
  String? _error;
  bool _chargement = true;
  bool _envoi = false;

  @override
  void initState() {
    super.initState();
    _rechercheController.addListener(() => setState(() {}));
    _charger();
  }

  @override
  void dispose() {
    _rechercheController.dispose();
    _commentaireController.dispose();
    super.dispose();
  }

  Future<void> _charger() async {
    setState(() {
      _chargement = true;
      _error = null;
    });
    try {
      final catalogue = context.read<CatalogueService>();
      final resultats = await Future.wait([
        catalogue.fetchPointsDepot(),
        catalogue.fetchBoissons(),
      ]);
      if (!mounted) {
        return;
      }
      final points = resultats[0] as List<PointDepot>;
      final boissons = resultats[1] as List<Boisson>;
      setState(() {
        _points = points;
        _boissons = boissons;
        if (points.length == 1) {
          _pointSelectionne = points.first.id;
        }
        _chargement = false;
      });
    } on ApiException catch (error) {
      if (!mounted) {
        return;
      }
      setState(() {
        _error = error.message;
        _chargement = false;
      });
    } on Object {
      if (!mounted) {
        return;
      }
      setState(() {
        _error = 'Impossible de charger le catalogue.';
        _chargement = false;
      });
    }
  }

  List<Boisson> get _boissonsFiltrees {
    final terme = _rechercheController.text.trim().toLowerCase();
    if (terme.isEmpty) {
      return _boissons;
    }
    return _boissons.where((boisson) {
      return boisson.nom.toLowerCase().contains(terme) ||
          boisson.code.toLowerCase().contains(terme) ||
          boisson.type.toLowerCase().contains(terme);
    }).toList();
  }

  int get _total {
    var total = 0;
    for (final boisson in _boissons) {
      final quantite = _quantites[boisson.id] ?? 0;
      total += quantite * boisson.prixUnitaire;
    }
    return total;
  }

  int get _nombreArticles {
    return _quantites.values.fold(0, (sum, quantite) => sum + quantite);
  }

  void _changerQuantite(Boisson boisson, int delta) {
    final actuelle = _quantites[boisson.id] ?? 0;
    final nouvelle = (actuelle + delta).clamp(0, 999);
    setState(() {
      if (nouvelle == 0) {
        _quantites.remove(boisson.id);
      } else {
        _quantites[boisson.id] = nouvelle;
      }
    });
  }

  Future<void> _envoyer() async {
    if (_pointSelectionne == null) {
      _afficherMessage('Sélectionnez un point de dépôt.');
      return;
    }
    if (_quantites.isEmpty) {
      _afficherMessage('Ajoutez au moins une boisson à votre demande.');
      return;
    }

    final lignes = _quantites.entries
        .map(
          (entree) =>
              NouvelleLigne(boissonId: entree.key, quantite: entree.value),
        )
        .toList();

    setState(() => _envoi = true);
    try {
      final demande = await context.read<DemandeService>().creerDemande(
        pointDepotId: _pointSelectionne!,
        lignes: lignes,
        commentaire: _commentaireController.text.trim(),
      );
      if (!mounted) {
        return;
      }
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Demande ${demande.reference} envoyée.')),
      );
      Navigator.of(context).pop(true);
    } on ApiException catch (error) {
      if (!mounted) {
        return;
      }
      setState(() => _envoi = false);
      _afficherMessage(error.message);
    } on Object {
      if (!mounted) {
        return;
      }
      setState(() => _envoi = false);
      _afficherMessage("L'envoi de la demande a échoué.");
    }
  }

  void _afficherMessage(String message) {
    ScaffoldMessenger.of(
      context,
    ).showSnackBar(SnackBar(content: Text(message)));
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Nouvelle demande')),
      body: _contenu(),
      bottomNavigationBar: _chargement || _error != null
          ? null
          : SafeArea(
              child: Container(
                padding: const EdgeInsets.fromLTRB(16, 12, 16, 16),
                decoration: BoxDecoration(
                  color: Theme.of(context).colorScheme.surface,
                  border: Border(
                    top: BorderSide(
                      color: Theme.of(context).colorScheme.outlineVariant,
                    ),
                  ),
                ),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Row(
                      children: [
                        Text(
                          '$_nombreArticles article(s)',
                          style: Theme.of(context).textTheme.bodyMedium,
                        ),
                        const Spacer(),
                        Text(
                          formatFcfa(_total),
                          style: Theme.of(context).textTheme.titleMedium
                              ?.copyWith(fontWeight: FontWeight.w800),
                        ),
                      ],
                    ),
                    const SizedBox(height: 10),
                    FilledButton.icon(
                      onPressed: _envoi ? null : _envoyer,
                      icon: _envoi
                          ? const SizedBox(
                              width: 18,
                              height: 18,
                              child: CircularProgressIndicator(strokeWidth: 2),
                            )
                          : const Icon(Icons.send_rounded),
                      label: const Text('Envoyer la demande'),
                    ),
                  ],
                ),
              ),
            ),
    );
  }

  Widget _contenu() {
    if (_chargement) {
      return const Center(child: CircularProgressIndicator());
    }
    if (_error != null) {
      return ErrorView(message: _error!, onRetry: _charger);
    }

    final boissons = _boissonsFiltrees;

    return ListView(
      padding: const EdgeInsets.fromLTRB(16, 16, 16, 24),
      children: [
        Text(
          'Point de livraison',
          style: Theme.of(
            context,
          ).textTheme.titleSmall?.copyWith(fontWeight: FontWeight.w700),
        ),
        const SizedBox(height: 8),
        DropdownButtonFormField<int>(
          initialValue: _pointSelectionne,
          isExpanded: true,
          decoration: const InputDecoration(
            prefixIcon: Icon(Icons.storefront_outlined),
            hintText: 'Choisir un point de dépôt',
          ),
          items: _points
              .map(
                (point) => DropdownMenuItem<int>(
                  value: point.id,
                  child: Text(
                    '${point.nom} · ${point.typeLabel}',
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
              )
              .toList(),
          onChanged: (value) => setState(() => _pointSelectionne = value),
        ),
        if (_points.isEmpty) ...[
          const SizedBox(height: 8),
          Text(
            "Aucun point de dépôt actif n'est rattaché à votre compte. "
            'Contactez le responsable ESSIVIVI.',
            style: TextStyle(color: Theme.of(context).colorScheme.error),
          ),
        ],
        const SizedBox(height: 24),
        Text(
          'Boissons',
          style: Theme.of(
            context,
          ).textTheme.titleSmall?.copyWith(fontWeight: FontWeight.w700),
        ),
        const SizedBox(height: 8),
        TextField(
          controller: _rechercheController,
          decoration: InputDecoration(
            hintText: 'Rechercher une boisson',
            prefixIcon: const Icon(Icons.search_rounded),
            suffixIcon: _rechercheController.text.isEmpty
                ? null
                : IconButton(
                    onPressed: _rechercheController.clear,
                    icon: const Icon(Icons.close_rounded),
                  ),
          ),
        ),
        const SizedBox(height: 12),
        if (boissons.isEmpty)
          const Padding(
            padding: EdgeInsets.all(24),
            child: Center(child: Text('Aucune boisson ne correspond.')),
          ),
        for (final boisson in boissons) ...[
          _BoissonQuantiteCard(
            boisson: boisson,
            quantite: _quantites[boisson.id] ?? 0,
            onMoins: () => _changerQuantite(boisson, -1),
            onPlus: () => _changerQuantite(boisson, 1),
          ),
          const SizedBox(height: 8),
        ],
        const SizedBox(height: 16),
        TextField(
          controller: _commentaireController,
          maxLines: 2,
          maxLength: 500,
          decoration: const InputDecoration(
            labelText: 'Commentaire (optionnel)',
            alignLabelWithHint: true,
          ),
        ),
      ],
    );
  }
}

class _BoissonQuantiteCard extends StatelessWidget {
  const _BoissonQuantiteCard({
    required this.boisson,
    required this.quantite,
    required this.onMoins,
    required this.onPlus,
  });

  final Boisson boisson;
  final int quantite;
  final VoidCallback onMoins;
  final VoidCallback onPlus;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Card(
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
        child: Row(
          children: [
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    boisson.nom,
                    style: theme.textTheme.bodyLarge?.copyWith(
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  Text(
                    '${boisson.code} · ${formatFcfa(boisson.prixUnitaire)}',
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: theme.colorScheme.onSurfaceVariant,
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(width: 8),
            IconButton.filledTonal(
              onPressed: quantite == 0 ? null : onMoins,
              icon: const Icon(Icons.remove_rounded),
              visualDensity: VisualDensity.compact,
            ),
            SizedBox(
              width: 34,
              child: Text(
                '$quantite',
                textAlign: TextAlign.center,
                style: theme.textTheme.titleMedium?.copyWith(
                  fontWeight: FontWeight.w700,
                ),
              ),
            ),
            IconButton.filled(
              onPressed: onPlus,
              icon: const Icon(Icons.add_rounded),
              visualDensity: VisualDensity.compact,
            ),
          ],
        ),
      ),
    );
  }
}
