import 'package:shared_preferences/shared_preferences.dart';

class StoredTokens {
  const StoredTokens({required this.access, required this.refresh});

  final String access;
  final String refresh;
}

class TokenStorage {
  static const _accessKey = 'auth.access';
  static const _refreshKey = 'auth.refresh';

  Future<StoredTokens?> read() async {
    final prefs = await SharedPreferences.getInstance();
    final access = prefs.getString(_accessKey);
    final refresh = prefs.getString(_refreshKey);
    if (access == null || refresh == null) {
      return null;
    }
    return StoredTokens(access: access, refresh: refresh);
  }

  Future<void> write(String access, String refresh) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_accessKey, access);
    await prefs.setString(_refreshKey, refresh);
  }

  Future<void> clear() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_accessKey);
    await prefs.remove(_refreshKey);
  }
}
