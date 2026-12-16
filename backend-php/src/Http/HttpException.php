<?php

declare(strict_types=1);

namespace FraudApi\Http;

/**
 * Exception that maps directly onto an HTTP error response.
 */
final class HttpException extends \RuntimeException
{
    /**
     * @param array<string, mixed> $details
     */
    public function __construct(
        public readonly int $status,
        string $message,
        public readonly array $details = [],
    ) {
        parent::__construct($message, $status);
    }

    public function toResponse(): JsonResponse
    {
        return JsonResponse::error($this->status, $this->getMessage(), $this->details);
    }
}
