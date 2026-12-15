<?php

declare(strict_types=1);

namespace FraudApi\Repository;

use PDO;

/**
 * Read-only catalog of real IEEE-CIS transactions seeded from the research dataset.
 */
final class TransactionRepository
{
    private const SUMMARY_COLUMNS = 'id, transaction_id, is_fraud, amount, product_cd, card4, card6, purchaser_email_domain, device_type, hour_of_day';

    public function __construct(private readonly PDO $pdo)
    {
    }

    /**
     * @param 'all'|'fraud'|'authentic' $label
     *
     * @return array{data: list<array<string, mixed>>, meta: array{page: int, per_page: int, total: int, pages: int}}
     */
    public function paginate(int $page, int $perPage, string $label = 'all', ?int $transactionId = null): array
    {
        $where = [];
        $params = [];
        if ($label === 'fraud') {
            $where[] = 'is_fraud = 1';
        } elseif ($label === 'authentic') {
            $where[] = 'is_fraud = 0';
        }
        if ($transactionId !== null) {
            $where[] = 'CAST(transaction_id AS TEXT) LIKE :tid';
            $params[':tid'] = $transactionId . '%';
        }
        $whereSql = $where === [] ? '' : ' WHERE ' . implode(' AND ', $where);

        $countStmt = $this->pdo->prepare('SELECT COUNT(*) FROM transactions' . $whereSql);
        $countStmt->execute($params);
        $total = (int) $countStmt->fetchColumn();

        $stmt = $this->pdo->prepare(
            'SELECT ' . self::SUMMARY_COLUMNS . ' FROM transactions' . $whereSql . ' ORDER BY transaction_id LIMIT :limit OFFSET :offset'
        );
        foreach ($params as $key => $value) {
            $stmt->bindValue($key, $value);
        }
        $stmt->bindValue(':limit', $perPage, PDO::PARAM_INT);
        $stmt->bindValue(':offset', ($page - 1) * $perPage, PDO::PARAM_INT);
        $stmt->execute();

        $rows = [];
        foreach ($stmt->fetchAll() as $row) {
            if (is_array($row)) {
                $rows[] = self::summary($row);
            }
        }

        return [
            'data' => $rows,
            'meta' => [
                'page' => $page,
                'per_page' => $perPage,
                'total' => $total,
                'pages' => (int) max(1, ceil($total / $perPage)),
            ],
        ];
    }

    /**
     * @return array<string, mixed>|null
     */
    public function find(int $id): ?array
    {
        $stmt = $this->pdo->prepare('SELECT ' . self::SUMMARY_COLUMNS . ', features_json FROM transactions WHERE id = ?');
        $stmt->execute([$id]);
        $row = $stmt->fetch();
        if (!is_array($row)) {
            return null;
        }
        $detail = self::summary($row);
        $detail['features'] = json_decode((string) $row['features_json'], true);

        return $detail;
    }

    /**
     * @return array{total: int, fraud: int, authentic: int}
     */
    public function stats(): array
    {
        $row = $this->pdo->query('SELECT COUNT(*) AS total, COALESCE(SUM(is_fraud), 0) AS fraud FROM transactions')->fetch();
        $total = is_array($row) ? (int) $row['total'] : 0;
        $fraud = is_array($row) ? (int) $row['fraud'] : 0;

        return ['total' => $total, 'fraud' => $fraud, 'authentic' => $total - $fraud];
    }

    /**
     * @param array<string, mixed> $row
     *
     * @return array<string, mixed>
     */
    private static function summary(array $row): array
    {
        return [
            'id' => (int) $row['id'],
            'transaction_id' => (int) $row['transaction_id'],
            'label' => ((int) $row['is_fraud']) === 1 ? 'FRAUD' : 'AUTHENTIC',
            'amount' => (float) $row['amount'],
            'product_cd' => $row['product_cd'],
            'card4' => $row['card4'],
            'card6' => $row['card6'],
            'purchaser_email_domain' => $row['purchaser_email_domain'],
            'device_type' => $row['device_type'],
            'hour_of_day' => $row['hour_of_day'] === null ? null : (int) $row['hour_of_day'],
        ];
    }
}
