import '../core/api_client.dart';
import '../core/token_storage.dart';
import '../models/user.dart';

class LoginChallenge {
  const LoginChallenge({required this.challenge, required this.expiresIn});

  final String challenge;
  final int expiresIn;
}

class AuthSession {
  const AuthSession({
    required this.access,
    required this.refresh,
    required this.user,
  });

  final String access;
  final String refresh;
  final User user;
}

class AuthService {
  AuthService({required this.apiClient, required this.tokenStorage});

  final ApiClient apiClient;
  final TokenStorage tokenStorage;

  Future<LoginChallenge> login(String username, String password) async {
    final data =
        await apiClient.post(
              '/auth/login/',
              body: {'username': username, 'password': password},
              authenticated: false,
            )
            as Map<String, dynamic>;

    return LoginChallenge(
      challenge: data['challenge'] as String,
      expiresIn: (data['expires_in'] as num?)?.toInt() ?? 300,
    );
  }

  Future<AuthSession> verifyOtp(String challenge, String otp) async {
    final data =
        await apiClient.post(
              '/auth/verify-otp/',
              body: {'challenge': challenge, 'otp': otp},
              authenticated: false,
            )
            as Map<String, dynamic>;

    final access = data['access'] as String;
    final refresh = data['refresh'] as String;
    await tokenStorage.write(access, refresh);

    return AuthSession(
      access: access,
      refresh: refresh,
      user: User.fromJson(data['user'] as Map<String, dynamic>),
    );
  }

  Future<User> me() async {
    final data = await apiClient.get('/auth/me/') as Map<String, dynamic>;
    return User.fromJson(data);
  }

  Future<void> logout() async {
    final tokens = await tokenStorage.read();
    if (tokens != null) {
      try {
        await apiClient.post(
          '/auth/logout/',
          body: {'refresh': tokens.refresh},
        );
      } on Object {
        // La session locale est effacée même si le serveur est injoignable.
      }
    }
    await tokenStorage.clear();
  }

  Future<void> clearLocalSession() => tokenStorage.clear();
}
