import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/api_exception.dart';
import '../../models/depot.dart';
import '../../services/depot_service.dart';
import '../../utils/format.dart';
import '../../widgets/empty_state.dart';
import '../../widgets/error_view.dart';
import 'depot_detail_screen.dart';
import 'vente_directe_screen.dart';

class DepotsScreen extends StatefulWidget {
  const DepotsScreen({super.key});

  @override
  State<DepotsScreen> createState() => _DepotsScreenState();
}

class _DepotsScreenState extends State<DepotsScreen> {
  final _scrollController = ScrollController();

  final List<Depot> _depots = [];
  String? _error;
  bool _loading = true;
  bool _loadingMore = false;
  bool _hasNext = false;
  int _page = 1;
  int _requestId = 0;

  @override
  void initState() {
    super.initState();
    _scrollController.addListener(_onScroll);
    _charger(reset: true);
  }

  @override
  void dispose() {
    _scrollController
      ..removeListener(_onScroll)
      ..dispose();
    super.dispose();
  }

  void _onScroll() {
    if (!_scrollController.hasClients) {
      return;
    }
    final position = _scrollController.position;
    if (position.pixels >= position.maxScrollExtent - 240) {
      _chargerPlus();
    }
  }

  Future<void> _charger({required bool reset}) async {
    final requestId = ++_requestId;
    if (reset) {
      setState(() {
        _loading = true;
        _error = null;
        _page = 1;
      });
    }

    try {
      final page = await context.read<DepotService>().fetchDepots(page: 1);
      if (!mounted || requestId != _requestId) {
        return;
      }
      setState(() {
        _depots
          ..clear()
          ..addAll(page.results);
        _page = 1;
        _hasNext = page.next != null;
        _loading = false;
        _loadingMore = false;
      });
    } on ApiException catch (error) {
      if (!mounted || requestId != _requestId) {
        return;
      }
      setState(() {
        _error = error.message;
        _loading = false;
        _loadingMore = false;
      });
    } on Object {
      if (!mounted || requestId != _requestId) {
        return;
      }
      setState(() {
        _error = 'Impossible de charger vos dépôts.';
        _loading = false;
        _loadingMore = false;
      });
    }
  }

  Future<void> _chargerPlus() async {
    if (_loadingMore || !_hasNext || _loading) {
      return;
    }

    final requestId = _requestId;
    setState(() => _loadingMore = true);

    try {
      final page = await context.read<DepotService>().fetchDepots(
        page: _page + 1,
      );
      if (!mounted || requestId != _requestId) {
        return;
      }
      setState(() {
        _page += 1;
        _depots.addAll(page.results);
        _hasNext = page.next != null;
        _loadingMore = false;
      });
    } on Object {
      if (!mounted || requestId != _requestId) {
        return;
      }
      setState(() => _loadingMore = false);
    }
  }

  Future<void> _ouvrirDepot(Depot depot) async {
    await Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => DepotDetailScreen(depot: depot),
      ),
    );
    if (!mounted) {
      return;
    }
    _charger(reset: true);
  }

  Future<void> _ouvrirVenteDirecte() async {
    final enregistree = await Navigator.of(context).push<bool>(
      MaterialPageRoute<bool>(builder: (_) => const VenteDirecteScreen()),
    );
    if (!mounted || enregistree != true) {
      return;
    }
    _charger(reset: true);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.transparent,
      body: _contenu(),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: _ouvrirVenteDirecte,
        icon: const Icon(Icons.point_of_sale_rounded),
        label: const Text('Vente directe'),
      ),
    );
  }

  Widget _contenu() {
    if (_loading && _depots.isEmpty) {
      return const Center(child: CircularProgressIndicator());
    }

    if (_error != null && _depots.isEmpty) {
      return ErrorView(message: _error!, onRetry: () => _charger(reset: true));
    }

    if (_depots.isEmpty) {
      return RefreshIndicator(
        onRefresh: () => _charger(reset: true),
        child: ListView(
          physics: const AlwaysScrollableScrollPhysics(),
          children: const [
            SizedBox(height: 120),
            EmptyState(
              icon: Icons.inventory_2_outlined,
              title: 'Aucun dépôt',
              message:
                  'Les dépôts que vous enregistrez apparaîtront ici avec leurs encaissements.',
            ),
          ],
        ),
      );
    }

    return RefreshIndicator(
      onRefresh: () => _charger(reset: true),
      child: ListView.builder(
        controller: _scrollController,
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.fromLTRB(16, 16, 16, 96),
        itemCount: _depots.length + (_loadingMore ? 1 : 0),
        itemBuilder: (context, index) {
          if (index >= _depots.length) {
            return const Padding(
              padding: EdgeInsets.all(16),
              child: Center(child: CircularProgressIndicator()),
            );
          }
          final depot = _depots[index];
          return Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: _DepotCard(
              depot: depot,
              onTap: () => _ouvrirDepot(depot),
            ),
          );
        },
      ),
    );
  }
}

class _DepotCard extends StatelessWidget {
  const _DepotCard({required this.depot, required this.onTap});

  final Depot depot;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Card(
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Expanded(
                    child: Text(
                      'Dépôt #${depot.id}',
                      style: theme.textTheme.titleMedium?.copyWith(
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ),
                  _EtatPaiement(depot: depot),
                ],
              ),
              const SizedBox(height: 8),
              Row(
                children: [
                  Icon(
                    Icons.storefront_outlined,
                    size: 18,
                    color: theme.colorScheme.onSurfaceVariant,
                  ),
                  const SizedBox(width: 6),
                  Expanded(
                    child: Text(
                      depot.pointDepot.nom,
                      style: theme.textTheme.bodyMedium,
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 4),
              Row(
                children: [
                  Icon(
                    Icons.schedule_rounded,
                    size: 18,
                    color: theme.colorScheme.onSurfaceVariant,
                  ),
                  const SizedBox(width: 6),
                  Expanded(
                    child: Text(
                      formatDateHeure(depot.dateDepot),
                      style: theme.textTheme.bodySmall?.copyWith(
                        color: theme.colorScheme.onSurfaceVariant,
                      ),
                    ),
                  ),
                  Text(
                    formatFcfa(depot.montant),
                    style: theme.textTheme.titleSmall?.copyWith(
                      fontWeight: FontWeight.w700,
                      color: theme.colorScheme.primary,
                    ),
                  ),
                ],
              ),
              if (depot.demandeReference != null) ...[
                const SizedBox(height: 8),
                Text(
                  'Demande ${depot.demandeReference}',
                  style: theme.textTheme.bodySmall?.copyWith(
                    color: theme.colorScheme.onSurfaceVariant,
                  ),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}

class _EtatPaiement extends StatelessWidget {
  const _EtatPaiement({required this.depot});

  final Depot depot;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final solde = depot.estSolde;
    final color = solde ? const Color(0xFF2E7D32) : const Color(0xFFEF6C00);
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(20),
      ),
      child: Text(
        solde ? 'Soldé' : 'Reste ${formatFcfa(depot.resteAPayer)}',
        style: theme.textTheme.bodySmall?.copyWith(
          color: color,
          fontWeight: FontWeight.w600,
        ),
      ),
    );
  }
}
