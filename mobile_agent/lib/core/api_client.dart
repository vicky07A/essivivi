import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

import 'api_exception.dart';
import 'config.dart';
import 'token_storage.dart';

class ApiClient {
  ApiClient({
    http.Client? httpClient,
    TokenStorage? tokenStorage,
    String? baseUrl,
  }) : _http = httpClient ?? http.Client(),
       _tokens = tokenStorage ?? TokenStorage(),
       _baseUrl = baseUrl ?? AppConfig.apiBaseUrl;

  final http.Client _http;
  final TokenStorage _tokens;
  final String _baseUrl;

  void Function()? onUnauthorized;

  Future<bool>? _refreshFuture;

  Future<dynamic> get(
    String path, {
    Map<String, String>? query,
    bool authenticated = true,
  }) {
    return _sendUri(
      'GET',
      _buildUri(path, query),
      authenticated: authenticated,
    );
  }

  Future<dynamic> getUrl(String url, {bool authenticated = true}) {
    return _sendUri('GET', Uri.parse(url), authenticated: authenticated);
  }

  Future<dynamic> post(
    String path, {
    Object? body,
    bool authenticated = true,
    Map<String, String>? headers,
  }) {
    return _sendUri(
      'POST',
      _buildUri(path, null),
      body: body,
      authenticated: authenticated,
      extraHeaders: headers,
    );
  }

  Uri _buildUri(String path, Map<String, String>? query) {
    final normalizedPath = path.startsWith('/') ? path : '/$path';
    return Uri.parse(
      '$_baseUrl$normalizedPath',
    ).replace(queryParameters: query == null || query.isEmpty ? null : query);
  }

  Future<dynamic> _sendUri(
    String method,
    Uri uri, {
    Object? body,
    bool authenticated = true,
    Map<String, String>? extraHeaders,
    bool retry = true,
  }) async {
    final headers = <String, String>{'Accept': 'application/json'};
    if (body != null) {
      headers['Content-Type'] = 'application/json';
    }
    if (extraHeaders != null) {
      headers.addAll(extraHeaders);
    }

    if (authenticated) {
      final tokens = await _tokens.read();
      if (tokens != null) {
        headers['Authorization'] = 'Bearer ${tokens.access}';
      }
    }

    late http.Response response;
    try {
      response = await _execute(
        method,
        uri,
        headers,
        body,
      ).timeout(const Duration(seconds: 20));
    } on TimeoutException {
      throw const ApiException(
        'Le serveur met trop de temps à répondre. Réessayez.',
      );
    } on http.ClientException {
      throw const ApiException(
        'Impossible de joindre le serveur ESSIVIVI. Vérifiez votre connexion.',
      );
    }

    if (response.statusCode == 401 && authenticated && retry) {
      final refreshed = await _tryRefresh();
      if (refreshed) {
        return _sendUri(
          method,
          uri,
          body: body,
          authenticated: authenticated,
          extraHeaders: extraHeaders,
          retry: false,
        );
      }
      onUnauthorized?.call();
      throw const ApiException(
        'Votre session a expiré. Veuillez vous reconnecter.',
        statusCode: 401,
      );
    }

    return _decode(response);
  }

  Future<http.Response> _execute(
    String method,
    Uri uri,
    Map<String, String> headers,
    Object? body,
  ) {
    switch (method) {
      case 'POST':
        return _http.post(
          uri,
          headers: headers,
          body: body == null ? null : jsonEncode(body),
        );
      case 'GET':
      default:
        return _http.get(uri, headers: headers);
    }
  }

  Future<bool> _tryRefresh() {
    final pending = _refreshFuture;
    if (pending != null) {
      return pending;
    }
    final future = _performRefresh();
    _refreshFuture = future;
    future.whenComplete(() {
      if (identical(_refreshFuture, future)) {
        _refreshFuture = null;
      }
    });
    return future;
  }

  Future<bool> _performRefresh() async {
    final tokens = await _tokens.read();
    if (tokens == null) {
      return false;
    }

    try {
      final response = await _http
          .post(
            _buildUri('/auth/refresh/', null),
            headers: {
              'Accept': 'application/json',
              'Content-Type': 'application/json',
            },
            body: jsonEncode({'refresh': tokens.refresh}),
          )
          .timeout(const Duration(seconds: 20));

      if (response.statusCode != 200) {
        await _tokens.clear();
        return false;
      }

      final data = jsonDecode(response.body) as Map<String, dynamic>;
      final access = data['access'] as String?;
      if (access == null || access.isEmpty) {
        await _tokens.clear();
        return false;
      }
      final refresh = data['refresh'] as String? ?? tokens.refresh;
      await _tokens.write(access, refresh);
      return true;
    } on Object {
      await _tokens.clear();
      return false;
    }
  }

  dynamic _decode(http.Response response) {
    if (response.statusCode == 204 || response.statusCode == 205) {
      return null;
    }

    dynamic data;
    if (response.body.isNotEmpty) {
      try {
        data = jsonDecode(response.body);
      } on FormatException {
        data = null;
      }
    }

    if (response.statusCode >= 200 && response.statusCode < 300) {
      return data;
    }

    throw ApiException(
      _extractMessage(data, response.statusCode),
      statusCode: response.statusCode,
    );
  }

  String _extractMessage(dynamic data, int statusCode) {
    if (data is Map<String, dynamic>) {
      final detail = data['detail'];
      if (detail is String && detail.isNotEmpty) {
        return detail;
      }

      final parts = <String>[];
      data.forEach((key, value) {
        if (key == 'detail') {
          return;
        }
        if (value is List && value.isNotEmpty) {
          parts.add('${_fieldLabel(key)} : ${value.first}');
        } else if (value is String && value.isNotEmpty) {
          parts.add('${_fieldLabel(key)} : $value');
        }
      });
      if (parts.isNotEmpty) {
        return parts.join('\n');
      }
    }

    if (data is List && data.isNotEmpty) {
      return data.first.toString();
    }

    if (statusCode == 401) {
      return 'Votre session a expiré. Veuillez vous reconnecter.';
    }
    if (statusCode == 403) {
      return "Vous n'avez pas accès à cette action.";
    }
    return 'Une erreur est survenue (HTTP $statusCode).';
  }

  String _fieldLabel(String key) {
    const labels = {
      'non_field_errors': 'Erreur',
      'point_depot_id': 'Point de dépôt',
      'boisson_id': 'Boisson',
      'ligne_demande_id': 'Ligne de demande',
      'affectation_id': 'Affectation',
      'quantite': 'Quantité',
      'lignes': 'Lignes',
      'montant': 'Montant',
      'mode': 'Mode de paiement',
      'reference': 'Référence',
      'motif': 'Motif',
      'username': "Nom d'utilisateur",
      'password': 'Mot de passe',
      'otp': 'Code',
      'challenge': 'Session',
    };
    return labels[key] ?? key.replaceAll('_', ' ');
  }
}
