<?php

declare(strict_types=1);

namespace FraudApi\Tests\Support;

use FraudApi\Service\MlClientInterface;
use FraudApi\Service\MlServiceException;

/**
 * In-memory stand-in for the Flask ML service used by unit/integration tests.
 * Scores a transaction as fraud when transaction_amt > 500.
 */
final class FakeMlClient implements MlClientInterface
{
    public bool $online = true;

    /** @var list<array<string, scalar|null>> */
    public array $received = [];

    public function health(): array
    {
        if (!$this->online) {
            throw new MlServiceException('ML inference service is unreachable.');
        }

        return ['status' => 'ok', 'model_loaded' => true, 'model_type' => 'RandomForestClassifier', 'features_count' => 68];
    }

    public function predict(array $features): array
    {
        if (!$this->online) {
            throw new MlServiceException('ML inference service is unreachable.');
        }
        $this->received[] = $features;
        $fraud = (float) ($features['transaction_amt'] ?? 0) > 500;
        $p = $fraud ? 0.91 : 0.07;

        return [
            'prediction' => $fraud ? 'FRAUD' : 'AUTHENTIC',
            'prediction_code' => $fraud ? 1 : 0,
            'fraud_probability' => $p,
            'authentic_probability' => 1 - $p,
            'risk_level' => $fraud ? 'CRITICAL' : 'LOW',
            'risk_summary' => 'fake',
            'explanation' => [],
            'recommendations' => ['fake recommendation'],
            'metadata' => ['model' => 'fake'],
        ];
    }
}
