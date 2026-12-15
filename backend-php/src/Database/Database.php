<?php

declare(strict_types=1);

namespace FraudApi\Database;

use PDO;

/**
 * SQLite connection factory, schema migration and catalog seeding.
 */
final class Database
{
    private const CATEGORICAL = ['product_cd', 'card4', 'card6', 'purchaser_email_domain', 'recipient_email_domain', 'device_type'];

    public static function connect(string $path): PDO
    {
        if ($path !== ':memory:') {
            $dir = dirname($path);
            if (!is_dir($dir) && !mkdir($dir, 0775, true) && !is_dir($dir)) {
                throw new \RuntimeException("Cannot create database directory {$dir}");
            }
        }
        $pdo = new PDO('sqlite:' . $path, null, null, [
            PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
            PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
        ]);
        $pdo->exec('PRAGMA foreign_keys = ON');
        $pdo->exec('PRAGMA busy_timeout = 5000');
        if ($path !== ':memory:') {
            $pdo->exec('PRAGMA journal_mode = WAL');
        }

        return $pdo;
    }

    public static function migrate(PDO $pdo): void
    {
        $pdo->exec(<<<'SQL'
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'analyst',
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS api_tokens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                token_hash TEXT NOT NULL UNIQUE,
                expires_at TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_id INTEGER NOT NULL UNIQUE,
                is_fraud INTEGER NOT NULL,
                amount REAL NOT NULL,
                product_cd TEXT,
                card4 TEXT,
                card6 TEXT,
                purchaser_email_domain TEXT,
                device_type TEXT,
                hour_of_day INTEGER,
                features_json TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                transaction_ref INTEGER REFERENCES transactions(id) ON DELETE SET NULL,
                prediction TEXT NOT NULL,
                fraud_probability REAL NOT NULL,
                risk_level TEXT NOT NULL,
                input_json TEXT NOT NULL,
                result_json TEXT NOT NULL,
                decision TEXT,
                decision_note TEXT,
                created_at TEXT NOT NULL,
                decided_at TEXT
            );
            CREATE TABLE IF NOT EXISTS login_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL,
                ip TEXT NOT NULL,
                attempted_at INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_login_attempts_pair ON login_attempts(email, ip, attempted_at);
            CREATE INDEX IF NOT EXISTS idx_login_attempts_ip ON login_attempts(ip, attempted_at);
            CREATE INDEX IF NOT EXISTS idx_predictions_user ON predictions(user_id, id DESC);
            CREATE INDEX IF NOT EXISTS idx_transactions_label ON transactions(is_fraud);
            SQL);
    }

    /**
     * Imports the transaction catalog CSV once (no-op when rows already exist).
     *
     * @return int number of rows imported
     */
    public static function seedCatalog(PDO $pdo, string $csvPath): int
    {
        $count = (int) $pdo->query('SELECT COUNT(*) FROM transactions')->fetchColumn();
        if ($count > 0 || !is_file($csvPath)) {
            return 0;
        }
        $handle = fopen($csvPath, 'rb');
        if ($handle === false) {
            return 0;
        }
        $header = fgetcsv($handle, null, ',', '"', '');
        if (!is_array($header)) {
            fclose($handle);

            return 0;
        }
        /** @var list<string> $header */
        $header = array_map(static fn ($h): string => (string) $h, $header);

        $insert = $pdo->prepare(
            'INSERT INTO transactions (transaction_id, is_fraud, amount, product_cd, card4, card6,
                purchaser_email_domain, device_type, hour_of_day, features_json)
             VALUES (:tid, :fraud, :amount, :product, :card4, :card6, :email, :device, :hour, :features)'
        );

        $imported = 0;
        $pdo->beginTransaction();
        while (($row = fgetcsv($handle, null, ',', '"', '')) !== false) {
            if (count($row) !== count($header)) {
                continue;
            }
            $record = array_combine($header, array_map(static fn ($v): string => (string) $v, $row));
            $features = [];
            foreach ($record as $column => $value) {
                if ($column === 'transaction_id' || $column === 'is_fraud') {
                    continue;
                }
                if ($value === '') {
                    $features[$column] = null;
                } elseif (in_array($column, self::CATEGORICAL, true)) {
                    $features[$column] = $value;
                } else {
                    $features[$column] = is_numeric($value) ? (float) $value : null;
                }
            }
            $insert->execute([
                ':tid' => (int) (float) $record['transaction_id'],
                ':fraud' => (int) (float) $record['is_fraud'],
                ':amount' => (float) $record['transaction_amt'],
                ':product' => $record['product_cd'] ?: null,
                ':card4' => $record['card4'] ?: null,
                ':card6' => $record['card6'] ?: null,
                ':email' => $record['purchaser_email_domain'] ?: null,
                ':device' => $record['device_type'] ?: null,
                ':hour' => (int) (float) $record['hour_of_day'],
                ':features' => json_encode($features, JSON_THROW_ON_ERROR | JSON_PRESERVE_ZERO_FRACTION),
            ]);
            $imported++;
        }
        $pdo->commit();
        fclose($handle);

        return $imported;
    }
}
