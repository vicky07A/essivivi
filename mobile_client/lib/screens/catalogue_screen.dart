import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/api_exception.dart';
import '../models/boisson.dart';
import '../models/point_depot.dart';
import '../services/catalogue_service.dart';
import '../utils/format.dart';
import '../widgets/empty_state.dart';
import '../widgets/error_view.dart';

class CatalogueScreen extends StatefulWidget {
  const CatalogueScreen({super.key});

  @override
  State<CatalogueScreen> createState() => _CatalogueScreenState();
}

class _CatalogueScreenState extends State<CatalogueScreen> {
  final _rechercheController = TextEditingController();

  List<Boisson> _boissons = [];
  List<PointDepot> _points = [];
  String? _error;
  bool _chargement = true;

  @override
  void initState() {
    super.initState();
    _rechercheController.addListener(() => setState(() {}));
    _charger();
  }

  @override
  void dispose() {
    _rechercheController.dispose();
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
        catalogue.fetchBoissons(),
        catalogue.fetchPointsDepot(),
      ]);
      if (!mounted) {
        return;
      }
      setState(() {
        _boissons = resultats[0] as List<Boisson>;
        _points = resultats[1] as List<PointDepot>;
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

  @override
  Widget build(BuildContext context) {
    if (_chargement) {
      return const Center(child: CircularProgressIndicator());
    }
    if (_error != null) {
      return ErrorView(message: _error!, onRetry: _charger);
    }

    return DefaultTabController(
      length: 2,
      child: Column(
        children: [
          const TabBar(
            tabs: [
              Tab(text: 'Boissons'),
              Tab(text: 'Points de dépôt'),
            ],
          ),
          Expanded(
            child: TabBarView(children: [_listeBoissons(), _listePoints()]),
          ),
        ],
      ),
    );
  }

  Widget _listeBoissons() {
    final boissons = _boissonsFiltrees;
    return RefreshIndicator(
      onRefresh: _charger,
      child: ListView(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.fromLTRB(16, 12, 16, 24),
        children: [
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
            const EmptyState(
              icon: Icons.local_bar_outlined,
              title: 'Aucune boisson',
              message: 'Le catalogue ne contient aucune boisson active.',
            ),
          for (final boisson in boissons) ...[
            _BoissonCard(boisson: boisson),
            const SizedBox(height: 8),
          ],
        ],
      ),
    );
  }

  Widget _listePoints() {
    return RefreshIndicator(
      onRefresh: _charger,
      child: ListView(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.fromLTRB(16, 12, 16, 24),
        children: [
          if (_points.isEmpty)
            const EmptyState(
              icon: Icons.storefront_outlined,
              title: 'Aucun point de dépôt',
              message:
                  'Aucun point de dépôt actif n\'est rattaché à votre compte.',
            ),
          for (final point in _points) ...[
            _PointCard(point: point),
            const SizedBox(height: 8),
          ],
        ],
      ),
    );
  }
}

class _BoissonCard extends StatelessWidget {
  const _BoissonCard({required this.boisson});

  final Boisson boisson;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Row(
          children: [
            Container(
              width: 44,
              height: 44,
              decoration: BoxDecoration(
                color: theme.colorScheme.primaryContainer,
                borderRadius: BorderRadius.circular(12),
              ),
              child: Icon(
                Icons.local_drink_outlined,
                color: theme.colorScheme.onPrimaryContainer,
              ),
            ),
            const SizedBox(width: 12),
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
                  const SizedBox(height: 2),
                  Text(
                    [
                      boisson.code,
                      if (boisson.type.isNotEmpty) boisson.type,
                      boisson.uniteVente,
                    ].join(' · '),
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: theme.colorScheme.onSurfaceVariant,
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(width: 8),
            Text(
              formatFcfa(boisson.prixUnitaire),
              style: theme.textTheme.titleSmall?.copyWith(
                fontWeight: FontWeight.w700,
                color: theme.colorScheme.primary,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _PointCard extends StatelessWidget {
  const _PointCard({required this.point});

  final PointDepot point;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Row(
          children: [
            Container(
              width: 44,
              height: 44,
              decoration: BoxDecoration(
                color: theme.colorScheme.secondaryContainer,
                borderRadius: BorderRadius.circular(12),
              ),
              child: Icon(
                Icons.storefront_outlined,
                color: theme.colorScheme.onSecondaryContainer,
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    point.nom,
                    style: theme.textTheme.bodyLarge?.copyWith(
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  const SizedBox(height: 2),
                  Text(
                    '${point.typeLabel} · ${point.adresse}',
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: theme.colorScheme.onSurfaceVariant,
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
