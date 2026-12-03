import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/api_exception.dart';
import '../../models/demande.dart';
import '../../services/demande_service.dart';
import '../../utils/format.dart';
import '../../widgets/empty_state.dart';
import '../../widgets/error_view.dart';
import '../../widgets/statut_badge.dart';
import 'demande_detail_screen.dart';
import 'nouvelle_demande_screen.dart';

class DemandesScreen extends StatefulWidget {
  const DemandesScreen({super.key});

  @override
  State<DemandesScreen> createState() => _DemandesScreenState();
}

class _DemandesScreenState extends State<DemandesScreen> {
  final _scrollController = ScrollController();

  final List<Demande> _demandes = [];
  String? _statut;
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
      final page = await context.read<DemandeService>().fetchDemandes(
        statut: _statut,
        page: 1,
      );
      if (!mounted || requestId != _requestId) {
        return;
      }
      setState(() {
        _demandes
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
        _error = 'Impossible de charger vos demandes.';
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
      final page = await context.read<DemandeService>().fetchDemandes(
        statut: _statut,
        page: _page + 1,
      );
      if (!mounted || requestId != _requestId) {
        return;
      }
      setState(() {
        _page += 1;
        _demandes.addAll(page.results);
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

  void _changerFiltre(String? statut) {
    if (_statut == statut) {
      return;
    }
    setState(() => _statut = statut);
    _charger(reset: true);
  }

  Future<void> _ouvrirDetail(Demande demande) async {
    await Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => DemandeDetailScreen(demande: demande),
      ),
    );
    if (!mounted) {
      return;
    }
    _charger(reset: true);
  }

  Future<void> _ouvrirNouvelleDemande() async {
    final creee = await Navigator.of(context).push<bool>(
      MaterialPageRoute<bool>(builder: (_) => const NouvelleDemandeScreen()),
    );
    if (!mounted) {
      return;
    }
    if (creee == true) {
      _charger(reset: true);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.transparent,
      body: Column(
        children: [
          SizedBox(
            height: 56,
            child: ListView(
              scrollDirection: Axis.horizontal,
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
              children: [
                _filtreChip(null, 'Toutes'),
                for (final statut in DemandeStatut.valeurs)
                  _filtreChip(statut, DemandeStatut.label(statut)),
              ],
            ),
          ),
          Expanded(child: _contenu()),
        ],
      ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: _ouvrirNouvelleDemande,
        icon: const Icon(Icons.add_rounded),
        label: const Text('Nouvelle demande'),
      ),
    );
  }

  Widget _filtreChip(String? statut, String label) {
    return Padding(
      padding: const EdgeInsets.only(right: 8),
      child: FilterChip(
        label: Text(label),
        selected: _statut == statut,
        onSelected: (_) => _changerFiltre(statut),
      ),
    );
  }

  Widget _contenu() {
    if (_loading && _demandes.isEmpty) {
      return const Center(child: CircularProgressIndicator());
    }

    if (_error != null && _demandes.isEmpty) {
      return ErrorView(message: _error!, onRetry: () => _charger(reset: true));
    }

    if (_demandes.isEmpty) {
      return RefreshIndicator(
        onRefresh: () => _charger(reset: true),
        child: ListView(
          physics: const AlwaysScrollableScrollPhysics(),
          children: const [
            SizedBox(height: 120),
            EmptyState(
              icon: Icons.receipt_long_outlined,
              title: 'Aucune demande',
              message:
                  'Vos demandes de livraison apparaîtront ici dès leur soumission.',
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
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 96),
        itemCount: _demandes.length + (_loadingMore ? 1 : 0),
        itemBuilder: (context, index) {
          if (index >= _demandes.length) {
            return const Padding(
              padding: EdgeInsets.all(16),
              child: Center(child: CircularProgressIndicator()),
            );
          }
          final demande = _demandes[index];
          return Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: _DemandeCard(
              demande: demande,
              onTap: () => _ouvrirDetail(demande),
            ),
          );
        },
      ),
    );
  }
}

class _DemandeCard extends StatelessWidget {
  const _DemandeCard({required this.demande, required this.onTap});

  final Demande demande;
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
                      demande.reference,
                      style: theme.textTheme.titleMedium?.copyWith(
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ),
                  StatutBadge(statut: demande.statut),
                ],
              ),
              const SizedBox(height: 10),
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
                      demande.pointDepot.nom,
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
                      formatDateHeure(demande.dateSoumission),
                      style: theme.textTheme.bodySmall?.copyWith(
                        color: theme.colorScheme.onSurfaceVariant,
                      ),
                    ),
                  ),
                  Text(
                    formatFcfa(demande.total),
                    style: theme.textTheme.titleSmall?.copyWith(
                      fontWeight: FontWeight.w700,
                      color: theme.colorScheme.primary,
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}
