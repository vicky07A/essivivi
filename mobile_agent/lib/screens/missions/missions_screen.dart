import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/api_exception.dart';
import '../../models/demande.dart';
import '../../services/demande_service.dart';
import '../../utils/format.dart';
import '../../widgets/empty_state.dart';
import '../../widgets/error_view.dart';
import '../../widgets/statut_badge.dart';
import 'mission_detail_screen.dart';

class MissionsScreen extends StatefulWidget {
  const MissionsScreen({super.key});

  @override
  State<MissionsScreen> createState() => _MissionsScreenState();
}

class _MissionsScreenState extends State<MissionsScreen> {
  final _scrollController = ScrollController();

  final List<Demande> _missions = [];
  String? _statut;
  String? _error;
  bool _loading = true;
  bool _loadingMore = false;
  bool _hasNext = false;
  int _page = 1;
  int _requestId = 0;

  static const _filtres = [
    _Filtre(null, 'Toutes'),
    _Filtre(DemandeStatut.affectee, 'À démarrer'),
    _Filtre(DemandeStatut.enLivraison, 'En livraison'),
    _Filtre(DemandeStatut.partielle, 'Partielles'),
    _Filtre(DemandeStatut.livree, 'Livrées'),
    _Filtre(DemandeStatut.clotureePartielle, 'Clôturées'),
  ];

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
        _missions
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
        _error = 'Impossible de charger vos missions.';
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
        _missions.addAll(page.results);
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
        builder: (_) => MissionDetailScreen(demande: demande),
      ),
    );
    if (!mounted) {
      return;
    }
    _charger(reset: true);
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
                for (final filtre in _filtres)
                  Padding(
                    padding: const EdgeInsets.only(right: 8),
                    child: FilterChip(
                      label: Text(filtre.label),
                      selected: _statut == filtre.statut,
                      onSelected: (_) => _changerFiltre(filtre.statut),
                    ),
                  ),
              ],
            ),
          ),
          Expanded(child: _contenu()),
        ],
      ),
    );
  }

  Widget _contenu() {
    if (_loading && _missions.isEmpty) {
      return const Center(child: CircularProgressIndicator());
    }

    if (_error != null && _missions.isEmpty) {
      return ErrorView(message: _error!, onRetry: () => _charger(reset: true));
    }

    if (_missions.isEmpty) {
      return RefreshIndicator(
        onRefresh: () => _charger(reset: true),
        child: ListView(
          physics: const AlwaysScrollableScrollPhysics(),
          children: const [
            SizedBox(height: 120),
            EmptyState(
              icon: Icons.assignment_outlined,
              title: 'Aucune mission',
              message:
                  'Les demandes qui vous sont affectées apparaîtront ici.',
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
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
        itemCount: _missions.length + (_loadingMore ? 1 : 0),
        itemBuilder: (context, index) {
          if (index >= _missions.length) {
            return const Padding(
              padding: EdgeInsets.all(16),
              child: Center(child: CircularProgressIndicator()),
            );
          }
          final mission = _missions[index];
          return Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: _MissionCard(
              demande: mission,
              onTap: () => _ouvrirDetail(mission),
            ),
          );
        },
      ),
    );
  }
}

class _Filtre {
  const _Filtre(this.statut, this.label);

  final String? statut;
  final String label;
}

class _MissionCard extends StatelessWidget {
  const _MissionCard({required this.demande, required this.onTap});

  final Demande demande;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final progression = demande.progression;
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
                      style: theme.textTheme.bodyMedium?.copyWith(
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 4),
              Row(
                children: [
                  Icon(
                    Icons.place_outlined,
                    size: 18,
                    color: theme.colorScheme.onSurfaceVariant,
                  ),
                  const SizedBox(width: 6),
                  Expanded(
                    child: Text(
                      demande.pointDepot.adresse,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: theme.textTheme.bodySmall?.copyWith(
                        color: theme.colorScheme.onSurfaceVariant,
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              ClipRRect(
                borderRadius: BorderRadius.circular(8),
                child: LinearProgressIndicator(
                  value: progression,
                  minHeight: 6,
                  backgroundColor: theme.colorScheme.surfaceContainerHighest,
                ),
              ),
              const SizedBox(height: 8),
              Row(
                children: [
                  Text(
                    'Livré ${demande.quantiteLivree} / ${demande.quantiteTotale}',
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: theme.colorScheme.onSurfaceVariant,
                    ),
                  ),
                  const Spacer(),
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
