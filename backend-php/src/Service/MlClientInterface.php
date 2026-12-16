<?php

declare(strict_types=1);

namespace FraudApi\Service;

/**
 * Contract for the Python ML inference microservice.
 */
interface MlClientInterface
{
    /**
     * @return array<string, mixed> decoded /health response
     *
     * @throws MlServiceException
     */
    public function health(): array;

    /**
     * @param array<string, scalar|null> $features
     *
     * @return array<string, mixed> decoded /predict response
     *
     * @throws MlServiceException
     */
    public function predict(array $features): array;
}
