<?php

declare(strict_types=1);

namespace FraudApi\Repository;

use PDO;

/**
 * @phpstan-type UserRow array{id: int, name: string, email: string, role: string, created_at: string}
 */
final class UserRepository
{
    public function __construct(private readonly PDO $pdo)
    {
    }

    /**
     * @return UserRow
     */
    public function create(string $name, string $email, string $passwordHash): array
    {
        $stmt = $this->pdo->prepare(
            'INSERT INTO users (name, email, password_hash, role, created_at) VALUES (?, ?, ?, ?, ?)'
        );
        $stmt->execute([$name, $email, $passwordHash, 'analyst', gmdate('c')]);

        $user = $this->findById((int) $this->pdo->lastInsertId());
        if ($user === null) {
            throw new \RuntimeException('User insert failed.');
        }

        return $user;
    }

    /**
     * @return array{id: int, name: string, email: string, role: string, created_at: string, password_hash: string}|null
     */
    public function findByEmailWithHash(string $email): ?array
    {
        $stmt = $this->pdo->prepare('SELECT id, name, email, role, created_at, password_hash FROM users WHERE email = ?');
        $stmt->execute([$email]);
        $row = $stmt->fetch();
        if (!is_array($row)) {
            return null;
        }

        return [
            'id' => (int) $row['id'],
            'name' => (string) $row['name'],
            'email' => (string) $row['email'],
            'role' => (string) $row['role'],
            'created_at' => (string) $row['created_at'],
            'password_hash' => (string) $row['password_hash'],
        ];
    }

    /**
     * @return UserRow|null
     */
    public function findById(int $id): ?array
    {
        $stmt = $this->pdo->prepare('SELECT id, name, email, role, created_at FROM users WHERE id = ?');
        $stmt->execute([$id]);
        $row = $stmt->fetch();
        if (!is_array($row)) {
            return null;
        }

        return [
            'id' => (int) $row['id'],
            'name' => (string) $row['name'],
            'email' => (string) $row['email'],
            'role' => (string) $row['role'],
            'created_at' => (string) $row['created_at'],
        ];
    }

    public function updatePasswordHash(int $id, string $hash): void
    {
        $this->pdo->prepare('UPDATE users SET password_hash = ? WHERE id = ?')->execute([$hash, $id]);
    }

    public function emailExists(string $email): bool
    {
        $stmt = $this->pdo->prepare('SELECT 1 FROM users WHERE email = ?');
        $stmt->execute([$email]);

        return $stmt->fetchColumn() !== false;
    }
}
