import 'package:flutter/foundation.dart';

import '../core/api_exception.dart';
import '../core/token_storage.dart';
import '../models/user.dart';
import '../services/auth_service.dart';

enum AuthStatus {
  unknown,
  unauthenticated,
  authenticating,
  awaitingOtp,
  authenticated,
}

class AuthState extends ChangeNotifier {
  AuthState({required this.authService, required this.tokenStorage});

  final AuthService authService;
  final TokenStorage tokenStorage;

  AuthStatus _status = AuthStatus.unknown;
  User? _user;
  LoginChallenge? _challenge;
  String? _errorMessage;
  String _pendingUsername = '';
  bool _busy = false;

  AuthStatus get status => _status;
  User? get user => _user;
  String? get errorMessage => _errorMessage;
  String get pendingUsername => _pendingUsername;
  bool get isBusy => _busy;
  int get otpExpiresIn => _challenge?.expiresIn ?? 0;

  Future<void> bootstrap() async {
    final tokens = await tokenStorage.read();
    if (tokens == null) {
      _status = AuthStatus.unauthenticated;
      notifyListeners();
      return;
    }

    try {
      final user = await authService.me();
      if (user.role != 'AGENT') {
        await authService.clearLocalSession();
        _status = AuthStatus.unauthenticated;
        _errorMessage = 'Cet espace est réservé aux agents de livraison.';
      } else {
        _user = user;
        _status = AuthStatus.authenticated;
      }
    } on Object {
      await authService.clearLocalSession();
      _status = AuthStatus.unauthenticated;
    }
    notifyListeners();
  }

  Future<bool> login(String username, String password) async {
    _errorMessage = null;
    _pendingUsername = username.trim();
    _status = AuthStatus.authenticating;
    notifyListeners();

    try {
      final challenge = await authService.login(username.trim(), password);
      _challenge = challenge;
      _status = AuthStatus.awaitingOtp;
      notifyListeners();
      return true;
    } on ApiException catch (error) {
      _errorMessage = error.message;
    } on Object {
      _errorMessage = 'Connexion impossible. Réessayez.';
    }

    _status = AuthStatus.unauthenticated;
    notifyListeners();
    return false;
  }

  Future<bool> verifyOtp(String otp) async {
    final challenge = _challenge;
    if (challenge == null) {
      _status = AuthStatus.unauthenticated;
      _errorMessage = 'La session de connexion a expiré. Recommencez.';
      notifyListeners();
      return false;
    }

    _errorMessage = null;
    _busy = true;
    notifyListeners();

    try {
      final session = await authService.verifyOtp(challenge.challenge, otp);
      if (session.user.role != 'AGENT') {
        await authService.clearLocalSession();
        _challenge = null;
        _busy = false;
        _errorMessage = 'Cet espace est réservé aux agents de livraison.';
        _status = AuthStatus.unauthenticated;
        notifyListeners();
        return false;
      }
      _user = session.user;
      _challenge = null;
      _status = AuthStatus.authenticated;
      _busy = false;
      notifyListeners();
      return true;
    } on ApiException catch (error) {
      _errorMessage = error.message;
    } on Object {
      _errorMessage = 'Vérification impossible. Réessayez.';
    }

    _busy = false;
    notifyListeners();
    return false;
  }

  void resetLogin() {
    _challenge = null;
    _errorMessage = null;
    _pendingUsername = '';
    _busy = false;
    _status = AuthStatus.unauthenticated;
    notifyListeners();
  }

  Future<void> logout() async {
    await authService.logout();
    _user = null;
    _challenge = null;
    _errorMessage = null;
    _pendingUsername = '';
    _busy = false;
    _status = AuthStatus.unauthenticated;
    notifyListeners();
  }

  void handleSessionExpired() {
    _user = null;
    _challenge = null;
    _busy = false;
    _errorMessage = 'Votre session a expiré. Veuillez vous reconnecter.';
    _status = AuthStatus.unauthenticated;
    notifyListeners();
  }
}
