<?php

declare(strict_types=1);

namespace FraudApi\Service;

/**
 * Raised when the ML microservice is unreachable or answers with an error.
 */
final class MlServiceException extends \RuntimeException
{
    public function __construct(string $message, public readonly int $upstreamStatus = 0)
    {
        parent::__construct($message);
    }
}
