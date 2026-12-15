<?php

declare(strict_types=1);

namespace FraudApi\Repository;

use PDO;

/**
 * Brute-force protection for sign-in.
 *
 * Every attempt is *reserved* atomically (BEGIN IMMEDIATE) before the password is
 * checked, so parallel requests cannot slip past the limit. Limits are keyed on
 * (email, client IP) and on client IP alone - an attacker on another IP cannot lock
 * a legitimate user out of their account. Successful sign-in clears the pair's rows.
 */
final class LoginThrottle
{
    public const MAX_PER_ACCOUNT_AND_IP = 5;
    public const MAX_PER_IP = 20;
    public const WINDOW_SECONDS = 900;

    public function __construct(private readonly PDO $pdo)
    {
    }

    /**
     * @return int 0 when the attempt was reserved, otherwise seconds until a retry is allowed
     */
    public function reserveAttempt(string $email, string $ip): int
    {
        $since = time() - self::WINDOW_SECONDS;
        $this->pdo->exec('BEGIN IMMEDIATE');
        try {
            $pair = $this->window('SELECT COUNT(*) AS n, MIN(attempted_at) AS oldest FROM login_attempts WHERE email = ? AND ip = ? AND attempted_at > ?', [$email, $ip, $since]);
            $perIp = $this->window('SELECT COUNT(*) AS n, MIN(attempted_at) AS oldest FROM login_attempts WHERE ip = ? AND attempted_at > ?', [$ip, $since]);

            $retry = 0;
            if ($pair['n'] >= self::MAX_PER_ACCOUNT_AND_IP) {
                $retry = max($retry, $pair['oldest'] + self::WINDOW_SECONDS - time());
            }
            if ($perIp['n'] >= self::MAX_PER_IP) {
                $retry = max($retry, $perIp['oldest'] + self::WINDOW_SECONDS - time());
            }
            if ($retry > 0) {
                $this->pdo->exec('ROLLBACK');

                return max(1, $retry);
            }

            $this->pdo->prepare('INSERT INTO login_attempts (email, ip, attempted_at) VALUES (?, ?, ?)')->execute([$email, $ip, time()]);
            $this->pdo->prepare('DELETE FROM login_attempts WHERE attempted_at <= ?')->execute([$since]);
            $this->pdo->exec('COMMIT');

            return 0;
        } catch (\Throwable $e) {
            $this->pdo->exec('ROLLBACK');
            throw $e;
        }
    }

    public function clear(string $email, string $ip): void
    {
        $this->pdo->prepare('DELETE FROM login_attempts WHERE email = ? AND ip = ?')->execute([$email, $ip]);
    }

    /**
     * @param list<string|int> $params
     *
     * @return array{n: int, oldest: int}
     */
    private function window(string $sql, array $params): array
    {
        $stmt = $this->pdo->prepare($sql);
        $stmt->execute($params);
        $row = $stmt->fetch();

        return [
            'n' => is_array($row) ? (int) $row['n'] : 0,
            'oldest' => is_array($row) ? (int) $row['oldest'] : 0,
        ];
    }
}
