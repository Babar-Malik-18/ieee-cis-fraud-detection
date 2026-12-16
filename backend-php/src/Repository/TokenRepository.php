<?php

declare(strict_types=1);

namespace FraudApi\Repository;

use PDO;

/**
 * Opaque bearer tokens. Only the SHA-256 hash of a token is stored.
 */
final class TokenRepository
{
    public function __construct(private readonly PDO $pdo)
    {
    }

    /**
     * @return array{token: string, expires_at: string}
     */
    public function issue(int $userId, int $ttlHours): array
    {
        $token = bin2hex(random_bytes(32));
        $expiresAt = gmdate('c', time() + $ttlHours * 3600);
        $stmt = $this->pdo->prepare(
            'INSERT INTO api_tokens (user_id, token_hash, expires_at, created_at) VALUES (?, ?, ?, ?)'
        );
        $stmt->execute([$userId, hash('sha256', $token), $expiresAt, gmdate('c')]);

        return ['token' => $token, 'expires_at' => $expiresAt];
    }

    public function userIdForToken(string $token): ?int
    {
        $stmt = $this->pdo->prepare('SELECT user_id, expires_at FROM api_tokens WHERE token_hash = ?');
        $stmt->execute([hash('sha256', $token)]);
        $row = $stmt->fetch();
        if (!is_array($row) || strtotime((string) $row['expires_at']) < time()) {
            return null;
        }

        return (int) $row['user_id'];
    }

    public function revoke(string $token): void
    {
        $this->pdo->prepare('DELETE FROM api_tokens WHERE token_hash = ?')->execute([hash('sha256', $token)]);
    }

    public function purgeExpired(): void
    {
        $this->pdo->prepare('DELETE FROM api_tokens WHERE expires_at < ?')->execute([gmdate('c')]);
    }
}
