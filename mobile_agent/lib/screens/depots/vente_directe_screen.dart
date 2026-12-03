import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import '../../core/api_exception.dart';
import '../../core/idempotence.dart';
import '../../models/boisson.dart';
import '../../models/depot.dart';
import '../../models/point_depot.dart';
import '../../services/catalogue_service.dart';
import '../../services/depot_service.dart';
import '../../utils/format.dart';
import '../../widgets/error_view.dart';
import '../missions/paiement_screen.dart';

class VenteDirecteScreen extends StatefulWidget {
  const VenteDirecteScreen({super.key});

  @override
  State<VenteDirecteScreen> createState() => _VenteDirecteScreenState();
}

class _VenteDirecteScreenState extends State<VenteDirecteScreen> {
  final _rechercheController = TextEditingController();
  final Map<int, TextEditingController> _controllers = {};

  List<PointDepot> _points = [];
  List<Boisson> _boissons = [];
  int? _pointId;
  String _recherche = '';
  String _cleIdempotence = nouvelleCleIdempotence();
  String? _erreur;
  bool _chargement = true;
  bool _envoi = false;

  @override
  void initState() {
    super.initState();
    _rechercheController.addListener(_surRecherche);
    _charger();
  }

  @override
  void dispose() {
    _rechercheController
      ..removeListener(_surRecherche)
      ..dispose();
    for (final controller in _controllers.values) {
      controller
        ..removeListener(_surSaisie)
        ..dispose();
    }
    super.dispose();
  }

  void _surRecherche() {
    setState(() => _recherche = _rechercheController.text.trim().toLowerCase());
  }

  void _surSaisie() {
    _cleIdempotence = nouvelleCleIdempotence();
    setState(() {});
  }

  Future<void> _charger() async {
    setState(() {
      _chargement = true;
      _erreur = null;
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

      for (final controller in _controllers.values) {
        controller
          ..removeListener(_surSaisie)
          ..dispose();
      }
      _controllers.clear();
      for (final boisson in boissons) {
        final controller = TextEditingController(text: '0');
        controller.addListener(_surSaisie);
        _controllers[boisson.id] = controller;
      }

      setState(() {
        _points = points;
        _boissons = boissons;
        _pointId = points.isEmpty ? null : points.first.id;
        _cleIdempotence = nouvelleCleIdempotence();
        _chargement = false;
      });
    } on ApiException catch (error) {
      if (!mounted) {
        return;
      }
      setState(() {
        _erreur = error.message;
        _chargement = false;
      });
    } on Object {
      if (!mounted) {
        return;
      }
      setState(() {
        _erreur = 'Impossible de charger le catalogue.';
        _chargement = false;
      });
    }
  }

  List<Boisson> get _boissonsFiltrees {
    if (_recherche.isEmpty) {
      return _boissons;
    }
    return _boissons
        .where(
          (boisson) =>
              boisson.nom.toLowerCase().contains(_recherche) ||
              boisson.code.toLowerCase().contains(_recherche),
        )
        .toList();
  }

  int _quantite(Boisson boisson) {
    return int.tryParse(_controllers[boisson.id]?.text.trim() ?? '') ?? 0;
  }

  int get _total {
    return _boissons.fold(
      0,
      (sum, boisson) => sum + _quantite(boisson) * boisson.prixUnitaire,
    );
  }

  Future<void> _enregistrer() async {
    final pointId = _pointId;
    if (pointId == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Sélectionnez un point de dépôt.')),
      );
      return;
    }

    final lignes = <NouvelleLigneVenteDirecte>[];
    for (final boisson in _boissons) {
      final quantite = _quantite(boisson);
      if (quantite <= 0) {
        continue;
      }
      lignes.add(
        NouvelleLigneVenteDirecte(boissonId: boisson.id, quantite: quantite),
      );
    }

    if (lignes.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Saisissez au moins une quantité.')),
      );
      return;
    }

    FocusScope.of(context).unfocus();
    setState(() => _envoi = true);
    try {
      final depot = await context.read<DepotService>().enregistrerVenteDirecte(
        pointDepotId: pointId,
        lignes: lignes,
        cleIdempotence: _cleIdempotence,
      );
      if (!mounted) {
        return;
      }
      setState(() => _envoi = false);
      final encaisser = await showDialog<bool>(
        context: context,
        builder: (dialogContext) => AlertDialog(
          title: const Text('Vente directe enregistrée'),
          content: Text(
            'Dépôt #${depot.id} enregistré pour ${formatFcfa(depot.montant)}. '
            'Souhaitez-vous encaisser un paiement maintenant ?',
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(dialogContext).pop(false),
              child: const Text('Plus tard'),
            ),
            FilledButton(
              onPressed: () => Navigator.of(dialogContext).pop(true),
              child: const Text('Encaisser'),
            ),
          ],
        ),
      );
      if (!mounted) {
        return;
      }
      if (encaisser == true) {
        await Navigator.of(context).push<bool>(
          MaterialPageRoute<bool>(
            builder: (_) => PaiementScreen(depot: depot, peutPlusTard: false),
          ),
        );
      }
      if (!mounted) {
        return;
      }
      Navigator.of(context).pop(true);
    } on ApiException catch (error) {
      if (!mounted) {
        return;
      }
      setState(() => _envoi = false);
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text(error.message)));
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final boissons = _boissonsFiltrees;

    return Scaffold(
      appBar: AppBar(title: const Text('Vente directe')),
      body: _chargement
          ? const Center(child: CircularProgressIndicator())
          : _erreur != null
          ? ErrorView(message: _erreur!, onRetry: _charger)
          : ListView(
              padding: const EdgeInsets.all(16),
              children: [
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Point de dépôt',
                          style: theme.textTheme.titleSmall?.copyWith(
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                        const SizedBox(height: 12),
                        if (_points.isEmpty)
                          Text(
                            'Aucun point de dépôt disponible.',
                            style: theme.textTheme.bodyMedium?.copyWith(
                              color: theme.colorScheme.onSurfaceVariant,
                            ),
                          )
                        else
                          DropdownButtonFormField<int>(
                            initialValue: _pointId,
                            isExpanded: true,
                            decoration: const InputDecoration(
                              prefixIcon: Icon(Icons.storefront_outlined),
                            ),
                            items: [
                              for (final point in _points)
                                DropdownMenuItem(
                                  value: point.id,
                                  child: Text(
                                    '${point.nom} · ${point.adresse}',
                                    overflow: TextOverflow.ellipsis,
                                  ),
                                ),
                            ],
                            onChanged: (value) {
                              if (value == null) {
                                return;
                              }
                              setState(() {
                                _pointId = value;
                                _cleIdempotence = nouvelleCleIdempotence();
                              });
                            },
                          ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 12),
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Boissons',
                          style: theme.textTheme.titleSmall?.copyWith(
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                        const SizedBox(height: 8),
                        TextField(
                          controller: _rechercheController,
                          decoration: const InputDecoration(
                            isDense: true,
                            hintText: 'Rechercher une boisson',
                            prefixIcon: Icon(Icons.search_rounded),
                          ),
                        ),
                        const SizedBox(height: 8),
                        if (boissons.isEmpty)
                          Padding(
                            padding: const EdgeInsets.symmetric(vertical: 12),
                            child: Text(
                              'Aucune boisson ne correspond à la recherche.',
                              style: theme.textTheme.bodyMedium?.copyWith(
                                color: theme.colorScheme.onSurfaceVariant,
                              ),
                            ),
                          )
                        else
                          for (var index = 0;
                              index < boissons.length;
                              index++)
                            _BoissonTile(
                              boisson: boissons[index],
                              controller: _controllers[boissons[index].id]!,
                              dernier: index == boissons.length - 1,
                              onChanged: _surSaisie,
                            ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 12),
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Row(
                      children: [
                        Text(
                          'Montant de la vente',
                          style: theme.textTheme.titleSmall?.copyWith(
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                        const Spacer(),
                        Text(
                          formatFcfa(_total),
                          style: theme.textTheme.titleMedium?.copyWith(
                            fontWeight: FontWeight.w800,
                            color: theme.colorScheme.primary,
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 20),
                FilledButton.icon(
                  onPressed:
                      _envoi || _points.isEmpty || _boissons.isEmpty
                      ? null
                      : _enregistrer,
                  icon: _envoi
                      ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.point_of_sale_rounded),
                  label: const Text('Enregistrer la vente'),
                ),
                const SizedBox(height: 24),
              ],
            ),
    );
  }
}

class _BoissonTile extends StatelessWidget {
  const _BoissonTile({
    required this.boisson,
    required this.controller,
    required this.dernier,
    required this.onChanged,
  });

  final Boisson boisson;
  final TextEditingController controller;
  final bool dernier;
  final VoidCallback onChanged;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.symmetric(vertical: 8),
          child: Row(
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      boisson.nom,
                      style: theme.textTheme.bodyMedium?.copyWith(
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
              const SizedBox(width: 12),
              SizedBox(
                width: 88,
                child: TextField(
                  controller: controller,
                  keyboardType: TextInputType.number,
                  textAlign: TextAlign.center,
                  inputFormatters: [FilteringTextInputFormatter.digitsOnly],
                  decoration: const InputDecoration(
                    isDense: true,
                    labelText: 'Qté',
                  ),
                  onChanged: (_) => onChanged(),
                ),
              ),
            ],
          ),
        ),
        if (!dernier) const Divider(height: 1),
      ],
    );
  }
}
