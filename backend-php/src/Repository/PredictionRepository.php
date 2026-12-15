<?php

declare(strict_types=1);

namespace FraudApi\Repository;

use PDO;

/**
 * Stores every inference result an analyst submits, plus the analyst's decision on it.
 */
final class PredictionRepository
{
    public const DECISIONS = ['APPROVED', 'BLOCKED', 'ESCALATED'];

    public function __construct(private readonly PDO $pdo)
    {
    }

    /**
     * @param array<string, mixed> $input
     * @param array<string, mixed> $result
     *
     * @return array<string, mixed>
     */
    public function create(int $userId, ?int $transactionRef, array $input, array $result): array
    {
        $stmt = $this->pdo->prepare(
            'INSERT INTO predictions (user_id, transaction_ref, prediction, fraud_probability, risk_level, input_json, result_json, created_at)
             VALUES (?, ?, ?, ?, ?, ?, ?, ?)'
        );
        $stmt->execute([
            $userId,
            $transactionRef,
            (string) ($result['prediction'] ?? 'UNKNOWN'),
            is_numeric($result['fraud_probability'] ?? null) ? (float) $result['fraud_probability'] : 0.0,
            (string) ($result['risk_level'] ?? 'UNKNOWN'),
            json_encode($input, JSON_THROW_ON_ERROR | JSON_PRESERVE_ZERO_FRACTION),
            json_encode($result, JSON_THROW_ON_ERROR | JSON_PRESERVE_ZERO_FRACTION),
            gmdate('c'),
        ]);

        $created = $this->findForUser((int) $this->pdo->lastInsertId(), $userId);
        if ($created === null) {
            throw new \RuntimeException('Prediction insert failed.');
        }

        return $created;
    }

    /**
     * @return list<array<string, mixed>>
     */
    public function listForUser(int $userId, int $limit = 50): array
    {
        $stmt = $this->pdo->prepare(
            'SELECT p.id, p.transaction_ref, p.prediction, p.fraud_probability, p.risk_level, p.decision, p.decision_note,
                    p.created_at, p.decided_at, t.transaction_id, t.is_fraud, t.amount
             FROM predictions p LEFT JOIN transactions t ON t.id = p.transaction_ref
             WHERE p.user_id = :uid ORDER BY p.id DESC LIMIT :limit'
        );
        $stmt->bindValue(':uid', $userId, PDO::PARAM_INT);
        $stmt->bindValue(':limit', $limit, PDO::PARAM_INT);
        $stmt->execute();

        $rows = [];
        foreach ($stmt->fetchAll() as $row) {
            if (is_array($row)) {
                $rows[] = self::summary($row);
            }
        }

        return $rows;
    }

    /**
     * @return array<string, mixed>|null
     */
    public function findForUser(int $id, int $userId): ?array
    {
        $stmt = $this->pdo->prepare(
            'SELECT p.*, t.transaction_id, t.is_fraud, t.amount
             FROM predictions p LEFT JOIN transactions t ON t.id = p.transaction_ref
             WHERE p.id = ? AND p.user_id = ?'
        );
        $stmt->execute([$id, $userId]);
        $row = $stmt->fetch();
        if (!is_array($row)) {
            return null;
        }
        $detail = self::summary($row);
        $detail['input'] = json_decode((string) $row['input_json'], true);
        $detail['result'] = json_decode((string) $row['result_json'], true);

        return $detail;
    }

    public function decide(int $id, int $userId, string $decision, ?string $note): bool
    {
        $stmt = $this->pdo->prepare(
            'UPDATE predictions SET decision = ?, decision_note = ?, decided_at = ? WHERE id = ? AND user_id = ?'
        );
        $stmt->execute([$decision, $note, gmdate('c'), $id, $userId]);

        return $stmt->rowCount() === 1;
    }

    /**
     * @return array{total: int, fraud_predicted: int, decided: int}
     */
    public function statsForUser(int $userId): array
    {
        $stmt = $this->pdo->prepare(
            "SELECT COUNT(*) AS total,
                    COALESCE(SUM(CASE WHEN prediction = 'FRAUD' THEN 1 ELSE 0 END), 0) AS fraud,
                    COALESCE(SUM(CASE WHEN decision IS NOT NULL THEN 1 ELSE 0 END), 0) AS decided
             FROM predictions WHERE user_id = ?"
        );
        $stmt->execute([$userId]);
        $row = $stmt->fetch();

        return [
            'total' => is_array($row) ? (int) $row['total'] : 0,
            'fraud_predicted' => is_array($row) ? (int) $row['fraud'] : 0,
            'decided' => is_array($row) ? (int) $row['decided'] : 0,
        ];
    }

    /**
     * @param array<string, mixed> $row
     *
     * @return array<string, mixed>
     */
    private static function summary(array $row): array
    {
        $groundTruth = null;
        if (isset($row['is_fraud'])) {
            $groundTruth = ((int) $row['is_fraud']) === 1 ? 'FRAUD' : 'AUTHENTIC';
        }

        return [
            'id' => (int) $row['id'],
            'transaction_ref' => $row['transaction_ref'] === null ? null : (int) $row['transaction_ref'],
            'transaction_id' => isset($row['transaction_id']) ? (int) $row['transaction_id'] : null,
            'ground_truth' => $groundTruth,
            'amount' => isset($row['amount']) ? (float) $row['amount'] : null,
            'prediction' => (string) $row['prediction'],
            'fraud_probability' => (float) $row['fraud_probability'],
            'risk_level' => (string) $row['risk_level'],
            'decision' => $row['decision'],
            'decision_note' => $row['decision_note'],
            'created_at' => (string) $row['created_at'],
            'decided_at' => $row['decided_at'],
        ];
    }
}
