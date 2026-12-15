<?php

declare(strict_types=1);

namespace FraudApi\Repository;

use PDO;

/**
 * Per-account brute-force protection: after MAX_FAILURES failed logins inside
 * WINDOW_SECONDS the account is temporarily locked (HTTP 429).
 */
final class LoginThrottle
{
    public const MAX_FAILURES = 5;
    public const WINDOW_SECONDS = 900;

    public function __construct(private readonly PDO $pdo)
    {
    }

    /**
     * @return int seconds until the account unlocks (0 when not locked)
     */
    public function lockedForSeconds(string $email): int
    {
        $stmt = $this->pdo->prepare(
            'SELECT COUNT(*) AS failures, MIN(attempted_at) AS oldest FROM login_failures WHERE email = ? AND attempted_at > ?'
        );
        $stmt->execute([$email, time() - self::WINDOW_SECONDS]);
        $row = $stmt->fetch();
        if (!is_array($row) || (int) $row['failures'] < self::MAX_FAILURES) {
            return 0;
        }

        return max(1, ((int) $row['oldest'] + self::WINDOW_SECONDS) - time());
    }

    public function recordFailure(string $email): void
    {
        $this->pdo->prepare('INSERT INTO login_failures (email, attempted_at) VALUES (?, ?)')->execute([$email, time()]);
        $this->pdo->prepare('DELETE FROM login_failures WHERE attempted_at < ?')->execute([time() - self::WINDOW_SECONDS]);
    }

    public function clear(string $email): void
    {
        $this->pdo->prepare('DELETE FROM login_failures WHERE email = ?')->execute([$email]);
    }
}
